from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from droneguard.collection.recorder import Recorder
from droneguard.sim.clock_recorder import ClockRecorder
from droneguard.video.recorder import VideoRecorder


class RecorderSourceStatusTests(unittest.TestCase):
    def finalize_segment(self, *, clock=False, video=False, frame=False , two_intervals=False):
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
            recorder = Recorder(
                cfg=cfg, flight_id="TEST-FLIGHT", session_id="TEST-SESSION",
                flight_dir=root / "flight", secret=None, bus=bus,
                checkpointer=SimpleNamespace(checkpoint=lambda entries, **meta: captured.append(meta)),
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
            recorder._open_segment()
            if frame:
                camera._write({"w": 8, "h": 8, "pf": 3, "step": 24}, bytes([64, 128, 192]) * 64)
            if two_intervals:
                recorder._finalize_current(final=False)
                recorder._open_segment()
            recorder.stop_and_finalize("test complete")
            if two_intervals:
                return captured
            self.assertEqual(len(captured), 1)            
            self.assertTrue(captured[0]["final"])
            return captured[0]["sources"]

    def test_no_recorders_report_unavailable(self):
        sources = self.finalize_segment()
        self.assertEqual((sources["video"], sources["clock"]), ("unavailable", "unavailable"))

    def test_clock_without_camera_does_not_report_missing_video_frames(self):
        sources = self.finalize_segment(clock=True)
        self.assertEqual(sources["clock"], "no samples in this interval")
        self.assertEqual(sources["video"], "unavailable")

    def test_enabled_camera_without_frames_reports_empty_interval(self):
        sources = self.finalize_segment(video=True)
        self.assertEqual(sources["video"], "no frames in this interval")

    def test_camera_with_recorded_frame_reports_present(self):
        sources = self.finalize_segment(clock=True, video=True, frame=True)
        self.assertEqual(sources["video"], "present")

    def test_video_frame_without_clock(self):
        sources = self.finalize_segment(clock=False, video=True, frame=True)
        self.assertEqual(sources["video"], "present")
        self.assertEqual(sources["clock"], "unavailable")

    def test_video_status_between_intervals(self):
        checkpoints = self.finalize_segment(video=True, frame=True, two_intervals=True)
        self.assertEqual(len(checkpoints), 2)
        self.assertEqual(checkpoints[0]["sources"]["video"], "present")
        self.assertEqual(checkpoints[1]["sources"]["video"], "no frames in this interval")
        self.assertFalse(checkpoints[0]["final"])
        self.assertTrue(checkpoints[1]["final"])
