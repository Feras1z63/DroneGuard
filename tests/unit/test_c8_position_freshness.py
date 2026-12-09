from types import SimpleNamespace as NS

import pytest
from droneguard.app import orchestrator as O


@pytest.mark.parametrize("sample,alive,state,expected", [
    (None, True, "READY", "NOT AVAILABLE"),
    ((123456, 99500), True, "IN_FLIGHT", "LIVE"),
    ((123456, 98000), True, "IN_FLIGHT", "LIVE"),
    ((123456, 97000), True, "IN_FLIGHT", "STALE"),
    ((123456, 99500), False, "COMPLETED", "LAST KNOWN"),
])
def test_position_freshness(monkeypatch, sample, alive, state, expected):
    monkeypatch.setattr(O, "time", NS(monotonic=lambda: 100.0))

    recorder = NS(
        is_alive=lambda: alive,
        segments=[],
        live={},
        seconds_to_checkpoint=lambda: 30,
        record_index=1,
        reader=NS(counts={}),
        monitor=NS(cycles=1, last_cycle_ms=0)
    )

    orch = NS(
        recorder=recorder,
        vehicle=None,
        video=None,
        cp=None,
        state=state,
        detail="",
        flight=None,
        _last_position_rx=sample
    )

    result = O.Orchestrator.live_view(orch)["position_freshness"]

    assert result["status"] == expected
    assert result["threshold_ms"] == 2000
    assert result["last_received_utc_ms"] == (
        sample[0] if sample else None
    )
