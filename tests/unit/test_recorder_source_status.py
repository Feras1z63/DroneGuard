from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from droneguard.collection.recorder import Recorder
from droneguard.sim.clock_recorder import ClockRecorder
from droneguard.video.recorder import VideoRecorder


class RecorderSourceStatusTests(unittest.TestCase):
    def capture_segments(self, *, clock=False, video=False, frame_intervals=(False,)):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            cfg = SimpleNamespace(
                state_dir=lambda flight_id: root / "state" / flight_id,
                checkpoint_interval_s=60,
                block_interval_ms=100,
                monitor_interval_ms=100,
                video_bridge_port=0,
                video_jpeg_quality=90,
            )
            bus = SimpleNamespace(emit=lambda kind, data: None)
            captured = []

            def capture_checkpoint(entries, **meta):
                captured.append({
                    **meta,
                    "entry_sources": [entry.source for entry in entries],
                })

            recorder = Recorder(
                cfg=cfg, flight_id="TEST-FLIGHT", session_id="TEST-SESSION",
                flight_dir=root / "flight", secret=None, bus=bus,
                checkpointer=SimpleNamespace(checkpoint=capture_checkpoint),
            )
            common = dict(cfg=cfg, flight_dir=recorder.dir, journal=recorder.journal,
                          monitor=recorder.monitor, bus=bus)
            if clock:
                recorder.companions.append(ClockRecorder(
                    **common, flight_id=recorder.flight_id, session_id=recorder.session_id,
                ))
            if video:
                camera = VideoRecorder(**common, start_bridge=False)
                self.addCleanup(camera.stop)
                recorder.companions.append(camera)
            for index, has_frame in enumerate(frame_intervals, start=1):
                recorder._open_segment()
                if has_frame:
                    camera._write(
                        {"w": 8, "h": 8, "pf": 3, "step": 24},
                        bytes([64, 128, 192]) * 64,
                    )
                if index < len(frame_intervals):
                    recorder._finalize_current(final=False)

            recorder.stop_and_finalize("test complete")
            self.assertEqual(
                [item["final"] for item in captured],
                [False] * (len(frame_intervals) - 1) + [True],
            )
            return captured

    def test_no_recorders_report_unavailable(self):
        sources = self.capture_segments()[0]["sources"]
        self.assertEqual((sources["video"], sources["clock"]), ("unavailable", "unavailable"))

    def test_clock_without_camera_does_not_report_missing_video_frames(self):
        sources = self.capture_segments(clock=True)[0]["sources"]
        self.assertEqual(sources["clock"], "no samples in this interval")
        self.assertEqual(sources["video"], "unavailable")

    def test_enabled_camera_without_frames_reports_empty_interval(self):
        sources = self.capture_segments(video=True)[0]["sources"]
        self.assertEqual(sources["video"], "no frames in this interval")

    def test_camera_with_recorded_frame_reports_present(self):
        checkpoints = self.capture_segments(clock=True, video=True, frame_intervals=(True,))
        sources = checkpoints[0]["sources"]
        self.assertEqual(sources["video"], "present")

    def test_video_presence_does_not_carry_into_the_next_interval(self):
        first, second = self.capture_segments(video=True, frame_intervals=(True, False))

        self.assertEqual(first["sources"]["video"], "present")
        self.assertIn("video", first["entry_sources"])
        self.assertEqual(second["sources"]["video"], "no frames in this interval")
        self.assertNotIn("video", second["entry_sources"])
