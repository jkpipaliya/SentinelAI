from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from sentinelai.models import Alert, Event, Frame, Observation, Telemetry

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)
TELEMETRY = dict(location="garage", altitude_m=15, battery_pct=20)


@pytest.mark.parametrize("battery", [0, 100])
def test_battery_boundaries(battery):
    assert Telemetry(**{**TELEMETRY, "battery_pct": battery}).battery_pct == battery


@pytest.mark.parametrize("changes", [
    {"battery_pct": -1}, {"battery_pct": 101}, {"battery_pct": True},
    {"altitude_m": -1}, {"altitude_m": float("nan")}, {"location": "unknown"},
])
def test_bad_telemetry(changes):
    with pytest.raises(ValidationError):
        Telemetry(**{**TELEMETRY, **changes})


@pytest.mark.parametrize("changes", [
    {"frame_id": " "}, {"timestamp": "2026-12-20T12:00:00"},
    {"description": ""}, {"expected_alert": "smoke"}, {"telemetry": None},
])
def test_bad_frame(changes):
    data = dict(frame_id="F1", timestamp=NOW, description="Clear", telemetry=TELEMETRY)
    with pytest.raises(ValidationError):
        Frame(**{**data, **changes})


def test_observation_and_empty_scene():
    vehicle = dict(kind="vehicle", description="Blue truck", activity="moving",
                   visible_marker="V17")
    obs = Observation(frame_id="F1", source="groq", objects=[vehicle])
    assert obs.objects[0].visible_marker == "V17"
    assert Observation(frame_id="F2", source="replay", objects=[]).objects == []
    with pytest.raises(ValidationError):
        Observation(frame_id="F1", source="groq", objects=[dict(vehicle, activity="arrest")])


def test_event_time_order():
    data = dict(event_id="E1", kind="presence", location="garage", started_at=NOW,
                evidence_frame_ids=["F1"])
    assert Event(**data, last_seen_at=NOW).entity_id is None
    with pytest.raises(ValidationError, match="before"):
        Event(**data, last_seen_at=NOW - timedelta(seconds=1))


@pytest.mark.parametrize("ids", [[], [" "], ["F1", " F1 "]])
def test_alert_evidence(ids):
    data = dict(alert_id="A1", event_id="E1", rule="smoke", severity="high",
                raised_at=NOW, reason="Visible smoke", recommendation="Review footage")
    assert Alert(**data, evidence_frame_ids=["F1"]).status == "open"
    with pytest.raises(ValidationError):
        Alert(**data, evidence_frame_ids=ids)
