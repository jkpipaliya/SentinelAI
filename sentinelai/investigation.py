"""Build compact evidence for questions that require aggregation or several reads."""
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

PROPERTY_ZONE = ZoneInfo("Asia/Kolkata")


def local_time(stamp):
    return datetime.fromisoformat(stamp).astimezone(PROPERTY_ZONE).strftime("%B %d, %Y at %I:%M:%S %p %Z")


def investigate(h, q):
    if q.tool == "visits":
        entries = h.events(kind="entry", entity_id=q.entity_id) if q.entity_id else []
        if not entries and not (q.entity_id and h.entity(q.entity_id)):
            return []
        times = ", ".join(f"{local_time(e['started_at'])} ({e['evidence_frame_ids'][0]})" for e in entries)
        return [f"{q.entity_id} recorded {len(entries)} entries" + (f" at {times}." if times else ".")]
    if q.tool == "latest":
        sightings = h.objects(entity_id=q.entity_id) if q.entity_id else []
        if not sightings:
            return []
        r = sightings[-1]
        return [f"{q.entity_id} was last seen {r['activity']} at the {r['location'].replace('_',' ')} on {local_time(r['timestamp'])} ({r['frame_id']})."]
    if q.tool == "compare":
        marked = h.objects(kind="vehicle",entity_id=q.entity_id) if q.entity_id else []
        candidates = h.objects(kind="vehicle", attributes=q.attributes,frame_id=q.frame_id)
        unmarked = [r for r in candidates if not r["visible_marker"]]
        if not marked or not unmarked:
            return []
        refs = ", ".join(dict.fromkeys(r["frame_id"] for r in unmarked))
        return [f"The identity cannot be confirmed. The pickup in {refs} has no visible marker. "
                f"The marked vehicle is identified as {marked[0]['visible_marker']} in {marked[0]['frame_id']}. "
                "Shared appearance alone cannot establish identity."]
    frames = h.frames()
    if not frames:
        return []
    groups = defaultdict(list)
    for row in h.objects():
        hour = datetime.fromisoformat(row["timestamp"]).astimezone(PROPERTY_ZONE).hour
        groups[("daytime" if 6 <= hour < 18 else "nighttime", row["kind"])].append(row)
    facts = []
    for (period,kind), rows in groups.items():
        activities = ", ".join(dict.fromkeys(r["activity"] for r in rows))
        locations = ", ".join(dict.fromkeys(r["location"].replace("_"," ") for r in rows))
        facts.append(f"{period.capitalize()} {kind} sightings included {activities} around {locations} ({rows[0]['frame_id']}–{rows[-1]['frame_id']}).")
    for a in h.alerts():
        facts.append(f"The {a['rule'].replace('_',' ')} alert arose at {a['location'].replace('_',' ')} ({a['evidence_frame_ids'][-1]}).")
    low = min(frames,key=lambda f:f["battery_pct"])
    facts.append(f"The lowest battery reading was {low['battery_pct']}% ({low['frame_id']}).")
    return facts
