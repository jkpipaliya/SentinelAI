"""Deterministic policies, with trigger evidence frozen at alert time."""
from datetime import datetime, timedelta, timezone

from pydantic import Field

from .history import utc
from .models import Alert, Event, Record, Zone


class Policy(Record):
    start_hour: int = Field(default=22, ge=0, le=23)
    end_hour: int = Field(default=6, ge=0, le=23)
    wait_seconds: int = Field(default=180, gt=0)
    max_gap: int = Field(default=60, gt=0)
    battery_limit: int = Field(default=20, ge=0, le=100)
    gate: Zone = "main_gate"
    restricted: set[Zone] = Field(default_factory=lambda: {"restricted_storage"})
    hazards: set[str] = Field(default_factory=lambda: {"smoke", "fire"})

    def after_hours(self, timestamp):
        hour = timestamp.astimezone(timezone(timedelta(hours=5, minutes=30))).hour
        if self.start_hour < self.end_hour:
            return self.start_hour <= hour < self.end_hour
        return hour >= self.start_hour or hour < self.end_hour


MESSAGES = {
    "loitering": ("medium", "After-hours waiting threshold reached.",
                  "Review gate footage and verify whether a visitor is expected."),
    "restricted_access": ("high", "Person observed in a restricted zone.",
                          "Review footage and verify access authorization."),
    "smoke": ("critical", "Possible smoke or fire visible.",
              "Review the scene promptly and follow the site emergency plan."),
    "low_battery": ("high", "Drone battery at or below the configured threshold.",
                    "Review telemetry and assess a safe return to the dock."),
}


class Rules:
    def __init__(self, db, policy):
        self.db = db
        self.policy = policy

    def _event(self, frame, kind, entity=None):
        eid = f"E{self.db.execute('SELECT count(*) FROM events').fetchone()[0]+1}"
        event = Event(event_id=eid, kind=kind, entity_id=entity, location=frame.telemetry.location,
                      started_at=frame.timestamp, last_seen_at=frame.timestamp,
                      evidence_frame_ids=[frame.frame_id])
        self.db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)",
                        (eid, kind, entity, event.location, utc(event.started_at), utc(event.last_seen_at)))
        self.db.execute("INSERT INTO event_frames VALUES (?,?)", (eid, frame.frame_id))
        return eid

    def _extend(self, eid, frame):
        self.db.execute("UPDATE events SET last_seen_at=? WHERE event_id=?", (utc(frame.timestamp), eid))
        self.db.execute("INSERT INTO event_frames VALUES (?,?)", (eid, frame.frame_id))

    def _alert(self, rule, eid, frame):
        severity, reason, action = MESSAGES[rule]
        evidence = [r[0] for r in self.db.execute(
            "SELECT frame_id FROM event_frames WHERE event_id=? ORDER BY rowid", (eid,))]
        alert = Alert(alert_id="A"+eid[1:], event_id=eid, rule=rule, severity=severity,
                      raised_at=frame.timestamp, location=frame.telemetry.location, reason=reason,
                      recommendation=action, evidence_frame_ids=evidence)
        self.db.execute("INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?,?)",
                        (alert.alert_id, eid, rule, severity, utc(alert.raised_at), alert.location,
                         reason, action, alert.status))
        self.db.executemany("INSERT INTO alert_frames VALUES (?,?)",
                            [(alert.alert_id, fid) for fid in evidence])

    def _condition(self, frame, rule, present, kind):
        zone = frame.telemetry.location
        active = self.db.execute("""SELECT event_id FROM alerts WHERE rule=? AND status='open'
            AND (location=? OR rule='low_battery')""", (rule, zone)).fetchone()
        if active:
            if present:
                self._extend(active[0], frame)
            else:
                self.db.execute("UPDATE alerts SET status='resolved' WHERE event_id=?", (active[0],))
        elif present:
            self._alert(rule, self._event(frame, kind), frame)

    def apply(self, frame, tracked):
        p = self.policy
        zone = frame.telemetry.location
        self._condition(frame, "low_battery", frame.telemetry.battery_pct <= p.battery_limit,
                        "low_battery")
        if tracked is None:
            return  # No visual evidence. Do not resolve open incidents.
        for eid, obj, change in tracked:
            if change:
                self._event(frame, change, eid)
        people = [(eid, obj) for eid, obj, _ in tracked if obj.kind == "person"]
        self._condition(frame, "restricted_access", zone in p.restricted and bool(people),
                        "presence")
        self._condition(frame, "smoke", any(obj.kind in p.hazards for _, obj, _ in tracked), "smoke")
        if zone != p.gate:
            return
        waiting = [eid for eid, obj in people if obj.activity == "waiting"]
        current = self.db.execute("""SELECT entity_id,event_id FROM alerts JOIN events USING(event_id)
            WHERE rule='loitering' AND status='open' AND alerts.location=?""", (zone,)).fetchone()
        if current:
            if current["entity_id"] in waiting:
                self._extend(current["event_id"], frame)
                return
            self.db.execute("UPDATE alerts SET status='resolved' WHERE event_id=?",
                            (current["event_id"],))
        if not p.after_hours(frame.timestamp):
            return
        for eid in waiting:
            # Extend only an uninterrupted wait observed in the immediately preceding frame.
            prior = self.db.execute("""SELECT * FROM events WHERE entity_id=? AND kind='presence'
                AND location=? AND last_seen_at=(SELECT timestamp FROM frames
                ORDER BY timestamp DESC LIMIT 1 OFFSET 1)""", (eid, zone)).fetchone()
            if not prior or (frame.timestamp - datetime.fromisoformat(prior["last_seen_at"])).total_seconds() > p.max_gap:
                self._event(frame, "presence", eid)
                continue
            self._extend(prior["event_id"], frame)
            if (frame.timestamp - datetime.fromisoformat(prior["started_at"])).total_seconds() >= p.wait_seconds:
                self._alert("loitering", prior["event_id"], frame)
                break
