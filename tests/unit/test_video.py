"""Video evidence path without Gazebo: the recorder, commitment, checkpoint entry, C4 and lab cases.

The frames here are small synthetic test images pushed through the bridge's wire format by the
test itself. They exist only inside these tests; the application has no synthetic video source.
"""
import io
import json
import socket
import struct
import time

import pytest
from PIL import Image

from droneguard.collection.commit import EvidenceMonitor
from droneguard.integrity.verify import verify_flight
from droneguard.lab import inject as LAB
from droneguard.video.recorder import VideoRecorder, encode_jpeg, split_frames
from test_integrity import Rig


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def send(sock, seq: int, w=64, h=48, pf=3):
    header = json.dumps({"seq": seq, "w": w, "h": h, "pf": pf, "step": w * 3, "sim_ns": seq * 100_000_000,
                         "topic": "/test/camera/image"}).encode()
    data = bytes([(seq * 20) % 256, 80, 160]) * (w * h)
    sock.sendall(struct.pack(">II", len(header), len(data)) + header + data)


@pytest.fixture
def video(tmp_path):
    rig = Rig(tmp_path)
    rig.cfg.video_bridge_port, rig.cfg.video_max_fps, rig.cfg.block_interval_ms = free_port(), 100_000, 0
    found = []
    mon = EvidenceMonitor(1000, lambda seg, finding: found.append(finding))
    rec = VideoRecorder(cfg=rig.cfg, flight_dir=rig.dir, journal=rig.journal, monitor=mon, bus=rig.bus,
                        start_bridge=False)
    rec.open(1)
    rec.start()
    sock = socket.create_connection(("127.0.0.1", rig.cfg.video_bridge_port))
    yield rig, rec, mon, found, sock
    sock.close()
    rec.stop()


def record(rec, sock, count, first=0):
    for i in range(first, first + count):
        send(sock, i)
    end = time.time() + 5
    while rec.frames < first + count and time.time() < end:
        time.sleep(0.01)
    assert rec.frames == first + count


def test_video_segment_is_playable_committed_checkpointed_and_verified(video):
    rig, rec, mon, found, sock = video
    record(rec, sock, 12)
    assert rec.view()["open_segment"]["committed_blocks"] == 12          # commitments exist before any checkpoint
    tel, w = rig.segment()
    w.finalize()
    vid = rec.close()
    assert vid.segment_id == "video/seg_000001.mjpeg" and vid.records == 12
    rig.cp.open_session()
    cp = rig.cp.checkpoint([tel, vid], start_utc_ms=1, end_utc_ms=2, final=True,
                           sources={"telemetry": "present", "video": "present", "onboard_bin": "post_flight_only"})
    assert [e["source_id"] for e in cp["segments"]] == ["telemetry", "video"]
    rig.wait()
    results = {s["segment_id"]: (s["source"], s["result"]) for s in rig.verify()["segments"]}
    assert results == {tel.segment_id: ("telemetry", "VERIFIED"), vid.segment_id: ("video", "VERIFIED")}
    frames = list(split_frames(vid.path.read_bytes()))                    # a plain Motion-JPEG stream
    assert len(frames) == 12 and b"".join(frames) == vid.path.read_bytes()
    image = Image.open(io.BytesIO(frames[5]))
    meta = json.loads(image.info["comment"])
    assert image.size == (64, 48) and meta["i"] == 5 and meta["sim_ns"] == 500_000_000


def test_video_tampering_is_detected_live_and_after_anchoring(video):
    rig, rec, mon, found, sock = video
    record(rec, sock, 10)
    seg = rec.segments[0]
    mon.check_once()
    assert found == []
    data = bytearray(seg.path.read_bytes())                               # one byte inside a committed frame
    data[len(data) // 2] ^= 0x01
    with open(seg.path, "r+b") as handle:
        handle.write(bytes(data))
    mon.check_once()
    assert (found[0]["alert"], found[0]["source"], found[0]["phase"]) == \
        ("EVIDENCE_MODIFICATION_DETECTED", "video", "before_checkpoint_submission")
    vid = rec.close()
    tel, w = rig.segment()
    w.finalize()
    rig.cp.open_session()
    cp = rig.cp.checkpoint([tel, vid], start_utc_ms=1, end_utc_ms=2, final=True)
    assert cp["segments"][1]["status"] == "failed_before_submission"     # never presented as sound
    rig.wait()
    assert {s["segment_id"]: s["result"] for s in rig.verify()["segments"]}[vid.segment_id] == "FAILED_BEFORE_SUBMISSION"


def test_offline_video_cases_fail_verification_and_leave_the_original_alone(video):
    rig, rec, mon, found, sock = video
    record(rec, sock, 9)
    vid = rec.close()
    tel, w = rig.segment()
    w.finalize()
    rig.cp.open_session()
    rig.cp.checkpoint([tel, vid], start_utc_ms=1, end_utc_ms=2, final=True)
    rig.wait()
    original = vid.path.read_bytes()
    expected = {"video_segment_modified": "HASH_MISMATCH", "video_frame_removed": "HASH_MISMATCH",
                "video_segment_deleted": "MISSING_EVIDENCE"}
    for kind, result in expected.items():
        case, change = LAB.derive_case(rig.cfg, rig.flight, kind, None)
        ver = verify_flight(case, rig.m.verifier_trust, rig.export(), rig.clock(), rig.flight)
        assert {s["segment_id"]: s["result"] for s in ver["segments"]}[vid.segment_id] == result, kind
        if kind == "video_frame_removed":                                 # still a playable stream, one frame short
            assert len(list(split_frames((case / "raw" / "video" / vid.path.name).read_bytes()))) == 8
    assert vid.path.read_bytes() == original


def test_frame_gap_raises_a_video_alert_and_no_frame_means_no_video(video):
    rig, rec, mon, found, sock = video
    assert rec.close() is None                                            # nothing recorded: no segment, no entry
    record(rec, sock, 2)
    time.sleep(2.8)
    alerts = [e["data"] for e in rig.events if e["kind"] == "security_alert"]
    assert alerts and alerts[-1]["alert"] == "VIDEO_STREAM_INTERRUPTED" and alerts[-1]["status"] == "active"
    record(rec, sock, 1, first=2)
    alerts = [e["data"] for e in rig.events if e["kind"] == "security_alert"]
    assert alerts[-1]["status"] == "resolved" and rec.segments[0].gaps


def test_bgr_frames_are_converted_not_colour_swapped():
    jpeg = encode_jpeg({"w": 8, "h": 8, "pf": 8, "step": 24}, bytes([255, 0, 0]) * 64, 95, {"i": 0})   # BGR blue
    r, g, b = Image.open(io.BytesIO(jpeg)).convert("RGB").getpixel((4, 4))
    assert b > 200 and r < 60
