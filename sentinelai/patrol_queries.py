"""Evidence operations for scoped patrol questions."""
from collections import defaultdict
from datetime import datetime, timedelta
import re

from .investigation import PROPERTY_ZONE, local_time


def local_window(text, frames):
    """Resolve two explicit clock readings using patrol year and local calendar dates."""
    iso = re.findall(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",text)
    if len(iso)==2:
        stamps=[datetime.fromisoformat(v) for v in iso]
        stamps=[v if v.tzinfo else v.replace(tzinfo=PROPERTY_ZONE) for v in stamps]
        if stamps[1]<stamps[0]:
            raise ValueError("End precedes start")
        return stamps
    clocks = list(re.finditer(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(am|pm)?", text, re.I))
    if len(clocks) != 2 or not frames:
        return None
    date = datetime.fromisoformat(frames[-1]["timestamp"]).astimezone(PROPERTY_ZONE)
    times = []
    offset = 0
    for clock in clocks:
        prefix = text[offset:clock.start()]
        dates = re.findall(r"(\d{4}-\d\d-\d\d|(?:Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Jun\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*)\s+\d{1,2}(?:,?\s+\d{4})?)",prefix,re.I)
        if dates:
            for fmt in ("%Y-%m-%d","%B %d %Y","%b %d %Y","%B %d","%b %d"):
                try:
                    value = dates[-1].replace(",","")
                    parsed = datetime.strptime(value if "%Y" in fmt else f"{value} {date.year}",fmt if "%Y" in fmt else fmt+" %Y")
                    date = date.replace(year=parsed.year if "%Y" in fmt else date.year,month=parsed.month,day=parsed.day)
                    break
                except ValueError:
                    continue
            else:
                raise ValueError("Invalid calendar date")
        hour,minute,second,ampm = clock.groups()
        hour = int(hour)
        if ampm:
            hour = hour % 12 + 12*(ampm.lower()=="pm")
        value = date.replace(hour=hour,minute=int(minute),second=int(second or 0),microsecond=0)
        if times and not dates and value < times[0]:
            value += timedelta(days=1)
        times.append(value)
        offset=clock.end()
    if times[1]<times[0]:
        raise ValueError("End precedes start")
    return times


def scoped_facts(h,q,policy):
    frames = h.frames(q.start,q.end,q.location,q.frame_id)
    by_id = {f["frame_id"]:f for f in frames}
    if q.tool=="timeline":
        if q.rule == "smoke":
            sightings = h.objects(kind="smoke") + h.objects(kind="fire")
            positive = {row["frame_id"] for row in sightings}
            active_zones=set()
            selected=[]
            for f in frames:
                zone=f["location"]
                if f["frame_id"] in positive:
                    active_zones.add(zone)
                    selected.append(f)
                elif zone in active_zones and re.search(r"\b(clear|cleared|empty)\b",f["description"],re.I):
                    selected.append(f)
                    active_zones.remove(zone)
            frames=selected
        return [f"{f['frame_id']} at {local_time(f['timestamp'])}: {f['description']}" for f in frames]
    objects=[o for o in h.objects(q.kind,q.attributes,q.entity_id) if o["frame_id"] in by_id]
    if q.tool=="attributes":
        if not objects:
            return []
        result=[]
        for key in q.requested:
            values={o["attributes"][key] for o in objects if key in o["attributes"]}
            result.append(f"{key.replace('_',' ')}: "+(", ".join(sorted(values)) if values else "unavailable in the observations"))
        return [f"{objects[0]['entity_id']} was observed ({objects[0]['frame_id']}); "+", ".join(result)+"."]
    groups=defaultdict(list)
    for o in objects:
        groups[o["entity_id"]].append(o)
    result=[]
    for eid,rows in groups.items():
        selected=[o for o in rows if o["activity"]==(q.activity or "waiting")]
        if not selected:
            continue
        seconds=0
        for a,b in zip(rows,rows[1:]):
            delta=(datetime.fromisoformat(b["timestamp"])-datetime.fromisoformat(a["timestamp"])).total_seconds()
            if a["activity"]==b["activity"]==(q.activity or "waiting") and delta<=policy.max_gap:
                seconds+=delta
        result.append(f"{selected[0]['attributes'].get('color','Unmarked')} {selected[0]['kind']} ({eid}) spent {seconds:g} seconds {q.activity or 'waiting'} ({selected[0]['frame_id']}–{selected[-1]['frame_id']}).")
    return result
