"""Fixed read tools for one session. All returned timestamps are UTC."""
import json
from datetime import datetime, timezone


def utc(value: datetime) -> str:
    if value.utcoffset() is None:
        raise ValueError("Timestamp needs a timezone")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


class History:
    def __init__(self, db):
        self._db = db

    def _rows(self, sql, *args):
        return [dict(row) for row in self._db.execute(sql, args)]

    def frames(self, start=None, end=None, location=None, frame_id=None):
        """Inclusive bounds. Return raw inputs even for failed extractions."""
        return self._rows("""SELECT frame_id,timestamp,description,location,altitude_m,
            battery_pct,processing_status,error,source FROM frames
            LEFT JOIN observations USING(frame_id)
            WHERE timestamp BETWEEN ? AND ? AND (? IS NULL OR location=?)
            AND (? IS NULL OR frame_id=?) ORDER BY timestamp""",
            utc(start) if start else "", utc(end) if end else "Z",
            location, location, frame_id, frame_id)

    def objects(self, kind=None, attributes=None, entity_id=None, marker=None, frame_id=None):
        rows = self._rows("""SELECT o.*,f.timestamp,f.location,source FROM objects o
            JOIN frames f USING(frame_id) JOIN observations USING(frame_id)
            WHERE (? IS NULL OR kind=?) AND (? IS NULL OR entity_id=?)
            AND (? IS NULL OR visible_marker=?) AND (? IS NULL OR o.frame_id=?)
            ORDER BY timestamp,ordinal""", kind, kind, entity_id, entity_id,
            marker, marker, frame_id, frame_id)
        for row in rows:
            row["attributes"] = json.loads(row["attributes"])
        return [row for row in rows if (attributes or {}).items() <= row["attributes"].items()]

    def entity(self, entity_id):
        rows = self._rows("SELECT * FROM entities WHERE entity_id=?", entity_id)
        if not rows:
            return None
        return dict(rows[0], history=self.objects(entity_id=entity_id),
                    visits=self.visits(entity_id))

    def visits(self, entity_id):
        return self._db.execute("SELECT count(*) FROM events WHERE entity_id=? AND kind='entry'",
                                (entity_id,)).fetchone()[0]

    def events(self, kind=None, entity_id=None):
        rows = self._rows("""SELECT * FROM events WHERE (? IS NULL OR kind=?)
            AND (? IS NULL OR entity_id=?) ORDER BY started_at,rowid""",
            kind, kind, entity_id, entity_id)
        for row in rows:
            row["evidence_frame_ids"] = [r[0] for r in self._db.execute(
                "SELECT frame_id FROM event_frames WHERE event_id=? ORDER BY rowid",
                (row["event_id"],))]
        return rows

    def evidence(self, alert_id):
        return self._rows("""SELECT f.* FROM alert_frames JOIN frames f USING(frame_id)
            WHERE alert_id=? ORDER BY timestamp""", alert_id)

    def alerts(self, rule=None, status=None, severity=None):
        rows = self._rows("""SELECT * FROM alerts WHERE (? IS NULL OR rule=?)
            AND (? IS NULL OR status=?) AND (? IS NULL OR severity=?)
            ORDER BY raised_at,rowid""", rule, rule, status, status, severity, severity)
        for row in rows:
            row["evidence_frame_ids"] = [f["frame_id"] for f in self.evidence(row["alert_id"])]
        return rows

    def stats(self):
        return self._rows("""SELECT count(*) AS frames,
            count(CASE WHEN processing_status='failed' THEN 1 END) AS failed,
            (SELECT count(*) FROM observations) AS observations,
            (SELECT count(*) FROM objects) AS objects,
            (SELECT count(*) FROM entities) AS entities,
            (SELECT count(*) FROM events) AS events,
            (SELECT count(*) FROM alerts) AS alerts,
            (SELECT count(*) FROM alerts WHERE status='open') AS open_alerts
            FROM frames""")[0]
