"""Session-local tracking. A sighting contributes duration only across adjacent frames."""
import json
from collections import Counter
from datetime import datetime

from .history import utc


def track(db, frame, observation, max_gap):
    previous = db.execute("SELECT * FROM frames ORDER BY timestamp DESC LIMIT 1 OFFSET 1").fetchone()
    elapsed = (frame.timestamp - datetime.fromisoformat(previous["timestamp"])).total_seconds() if previous else 0
    recent = previous and elapsed <= max_gap
    prior = []
    if recent and previous["location"] == frame.telemetry.location:
        prior = db.execute("SELECT * FROM objects WHERE frame_id=?", (previous["frame_id"],)).fetchall()

    counts = Counter(obj.kind for obj in observation.objects)
    now = utc(frame.timestamp)
    tracked = []
    for ordinal, obj in enumerate(observation.objects):
        attributes = json.dumps(obj.attributes, sort_keys=True)
        entity = None
        if obj.visible_marker:
            entity = db.execute("SELECT * FROM entities WHERE kind=? AND marker=?",
                                (obj.kind, obj.visible_marker)).fetchone()
        elif counts[obj.kind] == 1 and obj.kind == "person":
            # Never persist an anonymous vehicle identity based on appearance.
            candidates = [p for p in prior if p["kind"] == obj.kind]
            if len(candidates) == 1:
                p = candidates[0]
                compatible = p["attributes"] == attributes and (
                    obj.attributes or p["description"] == obj.description)
                if compatible and not p["visible_marker"] and p["activity"] != "exiting":
                    entity = db.execute("SELECT * FROM entities WHERE entity_id=?",
                                        (p["entity_id"],)).fetchone()

        if entity is None:
            eid = f"{obj.kind}:{obj.visible_marker}" if obj.visible_marker else f"anon:{frame.frame_id}:{ordinal}"
            db.execute("INSERT INTO entities VALUES (?,?,?,?,?,?,?)",
                       (eid, obj.kind, obj.visible_marker, now, now, 0, None))
            transition = None
        else:
            eid = entity["entity_id"]
            transition = entity["last_transition"]
            duration = elapsed if recent and entity["last_seen"] == previous["timestamp"] else 0
            db.execute("UPDATE entities SET last_seen=?, observed_seconds=observed_seconds+? WHERE entity_id=?",
                       (now, duration, eid))

        db.execute("INSERT INTO objects VALUES (?,?,?,?,?,?,?,?)",
                   (frame.frame_id, ordinal, eid, obj.kind, obj.activity, obj.description,
                    obj.visible_marker, attributes))
        change = {"entering": "entry", "exiting": "exit"}.get(obj.activity)
        if change and change != transition:
            db.execute("UPDATE entities SET last_transition=? WHERE entity_id=?", (change, eid))
        else:
            change = None
        tracked.append((eid, obj, change))
    return tracked
