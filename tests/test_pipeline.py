import json
from datetime import timedelta

import pytest

from sentinelai.pipeline import Pipeline
from sentinelai.rules import Policy
from sentinelai.simulation import DEFAULT_REPLAY, load_frames


@pytest.fixture
def session():
    engine = Pipeline()
    yield engine
    engine.close()


def test_full_replay(session):
    expected = json.loads((DEFAULT_REPLAY.parents[1] / "evaluation" / "expected.json").read_text())
    frames = load_frames()
    session.run(frames)
    h = session.history
    assert h.stats()["frames"] == h.stats()["observations"] == len(frames)
    alerts = h.alerts()
    assert len(alerts) == len(expected["alerts"])
    for alert, label in zip(alerts, expected["alerts"], strict=True):
        assert alert["rule"] == label["rule"]
        assert alert["evidence_frame_ids"] == label["evidence"]
        trigger = h.evidence(alert["alert_id"])[-1]
        assert trigger["frame_id"] == label["first_frame"]
        assert trigger["timestamp"] == alert["raised_at"]
        assert trigger["location"] == alert["location"]
        assert alert["reason"] and alert["recommendation"]
    assert [a["rule"] for a in h.alerts(status="open")] == ["low_battery"]
    assert [e["evidence_frame_ids"][0] for e in h.events("entry", "vehicle:V17")] == expected["entry_frames"]
    assert h.events("exit", "vehicle:V17")[0]["evidence_frame_ids"] == expected["exit_frames"]
    before = h.stats()
    session.run(frames)
    assert h.stats() == before


def test_history_and_isolation(session):
    frames = load_frames()
    session.run(frames[:12])
    h = session.history
    assert Pipeline().history.stats()["frames"] == 0
    assert h.alerts() == []
    assert len(h.frames(frames[1].timestamp, frames[3].timestamp)) == 3
    assert len(h.frames(location="garage")) == 2
    assert h.frames(location="garage' OR 1=1 --") == []
    assert len(h.objects("vehicle", {"color": "blue", "type": "pickup"})) == 10
    assert h.objects(frame_id="F008")[0]["entity_id"] != "vehicle:V17"
    entity = h.entity("vehicle:V17")
    assert entity["visits"] == 2
    assert entity["observed_seconds"] == 210
    assert entity["first_seen"] == entity["history"][0]["timestamp"]
    assert entity["last_seen"] == entity["history"][-1]["timestamp"]
    assert len({o["location"] for o in entity["history"]}) == 4
    assert h.entity("missing") is None


def test_midnight_threshold_and_clearance(session):
    frames = load_frames()
    session.run(frames[:22])
    assert not session.history.alerts()
    session.process(frames[22])
    assert session.history.alerts()[0]["status"] == "open"
    session.process(frames[23])
    assert len(session.history.alerts()) == 1
    session.process(frames[24])
    assert session.history.alerts()[0]["status"] == "resolved"


def test_gap_and_failed_observation_break_continuity(session):
    frames = load_frames()
    session.run(frames[16:19] + frames[21:24])
    assert session.history.alerts() == []
    frames[19].description = "Unrecognized replay observation"
    other = Pipeline()
    other.run(frames[16:24])
    assert other.history.stats()["failed"] == 1
    assert other.history.alerts() == []


def test_unknown_does_not_clear_smoke(session):
    frames = load_frames()
    frames[29].description = "Unknown"
    session.run(frames[28:30])
    assert session.history.alerts(status="open")[0]["rule"] == "smoke"
    session.process(frames[30])
    assert session.history.alerts(status="resolved")[0]["rule"] == "smoke"


def test_conflict_invalid_and_out_of_order(session):
    a, b = load_frames()[:2]
    session.process(b)
    with pytest.raises(ValueError, match="increasing"):
        session.process(a)
    with pytest.raises(ValueError, match="Conflicting"):
        session.process(b.model_copy(update={"description": "changed"}))
    with pytest.raises(ValueError):
        session.process({"description": ""})
    assert session.history.stats()["frames"] == 1


def test_repeated_entry_sighting(session):
    frame = load_frames()[1]
    session.process(frame)
    session.process(frame.model_copy(update={"frame_id": "next",
                    "timestamp": frame.timestamp + timedelta(seconds=5)}))
    assert session.history.visits("vehicle:V17") == 1


def test_custom_policy_and_battery_recovery():
    frames = load_frames()
    engine = Pipeline(policy=Policy(battery_limit=22, wait_seconds=30))
    engine.run(frames[16:18])
    assert engine.history.alerts()[0]["rule"] == "loitering"
    engine.process(frames[29])
    assert engine.history.alerts("low_battery")[0]["status"] == "open"
    frames[30].telemetry.battery_pct = 80
    engine.process(frames[30])
    assert engine.history.alerts("low_battery")[0]["status"] == "resolved"


def test_different_waiter_does_not_extend_old_evidence(session):
    frames = load_frames()
    session.run(frames[16:23])
    frames[23].description = frames[12].description
    session.process(frames[23])
    assert session.history.alerts()[0]["status"] == "resolved"
    first = session.history.events("presence")[0]
    assert first["evidence_frame_ids"][-1] == "F023"
