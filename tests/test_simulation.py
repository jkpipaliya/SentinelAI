import json

import pytest

from sentinelai.simulation import DEFAULT_REPLAY, load_frames


def test_replay_input_contract():
    frames = load_frames()
    assert 25 <= len(frames) <= 40
    assert len({frame.frame_id for frame in frames}) == len(frames)
    assert all(a.timestamp < b.timestamp for a, b in zip(frames, frames[1:]))
    for frame in frames:
        assert set(frame.model_dump()) == {"frame_id", "timestamp", "description", "telemetry"}
        assert set(frame.telemetry.model_dump()) == {"location", "altitude_m", "battery_pct"}


@pytest.mark.parametrize("payload", ["[]", "[", "[{}]"])
def test_invalid_json_or_empty_replay(tmp_path, payload):
    path = tmp_path / "frames.json"
    path.write_text(payload)
    with pytest.raises(ValueError):
        load_frames(path)


@pytest.mark.parametrize("error", ["Duplicate", "increase"])
def test_invalid_sequence(tmp_path, error):
    first, second = json.loads(DEFAULT_REPLAY.read_text())[:2]
    if error == "Duplicate":
        second["frame_id"] = first["frame_id"]
    else:
        first, second = second, first
    path = tmp_path / "frames.json"
    path.write_text(json.dumps([first, second]))
    with pytest.raises(ValueError, match=error):
        load_frames(path)


def test_evaluation_fixture_consistency():
    frames = {f.frame_id: f for f in load_frames()}
    labels = json.loads((DEFAULT_REPLAY.parents[1] / "evaluation" / "expected.json").read_text())
    for key in ("entry_frames", "exit_frames"):
        for fid in labels[key]:
            assert labels["vehicle_marker"] in frames[fid].description
    for fid in labels["unconfirmed_identity"]:
        assert labels["vehicle_marker"] not in frames[fid].description
    brief = [frames[fid] for fid in labels["brief_wait"]]
    assert (brief[-1].timestamp - brief[0].timestamp).total_seconds() < 180

    alerts = {item["rule"]: item for item in labels["alerts"]}
    assert set(alerts) == {"loitering", "restricted_access", "smoke", "low_battery"}
    for alert in alerts.values():
        assert set(alert["evidence"]) <= frames.keys()
        assert alert["first_frame"] == alert["evidence"][-1]
    waiting = [frames[fid] for fid in alerts["loitering"]["evidence"]]
    assert waiting[0].timestamp.date() < waiting[-1].timestamp.date()
    assert (waiting[-1].timestamp - waiting[0].timestamp).total_seconds() == 180
    assert all(f.telemetry.location == "main_gate" for f in waiting)
    assert frames[alerts["restricted_access"]["first_frame"]].telemetry.location == "restricted_storage"
    assert "smoke" in frames[alerts["smoke"]["first_frame"]].description.lower()
    low = next(f for f in frames.values() if f.telemetry.battery_pct <= 20)
    assert low.frame_id == alerts["low_battery"]["first_frame"]
    assert low.telemetry.battery_pct == 20
