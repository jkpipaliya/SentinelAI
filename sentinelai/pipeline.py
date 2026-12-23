"""One synchronous writer and one read interface per monitoring session."""
import sqlite3
from pathlib import Path

from .extraction import ExtractionError, ReplayAgent
from .history import History, utc
from .models import Frame, Observation
from .rules import Policy, Rules
from .tracking import track


class Pipeline:
    def __init__(self, agent=None, policy=None):
        self.agent = agent if agent is not None else ReplayAgent()
        self.policy = policy or Policy()
        self._db = sqlite3.connect(":memory:", check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(Path(__file__).with_name("schema.sql").read_text())
        self.history = History(self._db)
        self.rules = Rules(self._db, self.policy)

    def close(self):
        self._db.close()

    def _extract(self, frame):
        try:
            result = self.agent.extract(frame)
            obs = Observation.model_validate(result.model_dump() if isinstance(result, Observation) else result)
            markers = [(o.kind, o.visible_marker) for o in obs.objects if o.visible_marker]
            if (obs.frame_id != frame.frame_id or obs.location not in (None, frame.telemetry.location)
                    or len(markers) != len(set(markers))):
                raise ValueError("Inconsistent metadata")
            return obs, None
        except ExtractionError as exc:
            return None, str(exc)
        except (ValueError, TimeoutError):
            return None, "Extraction failed validation or timed out."

    def process(self, item):
        frame = Frame.model_validate(item.model_dump() if isinstance(item, Frame) else item)
        fid = frame.frame_id
        existing = self._db.execute("SELECT * FROM frames WHERE frame_id=?", (fid,)).fetchone()
        if existing:
            if Frame.model_validate_json(existing["original_json"]) != frame:
                raise ValueError(f"Conflicting data for {fid}")
            if existing["processing_status"] != "pending":
                return self.history.frames(frame_id=fid)[0]
        latest = self._db.execute("SELECT max(timestamp) FROM frames").fetchone()[0]
        if latest and (utc(frame.timestamp) < latest or (not existing and utc(frame.timestamp) == latest)):
            raise ValueError("Frames must arrive in strictly increasing timestamp order")
        if not existing:
            t = frame.telemetry
            with self._db:
                self._db.execute("INSERT INTO frames VALUES (?,?,?,?,?,?,'pending',NULL,?)",
                                 (fid, utc(frame.timestamp), frame.description, t.location,
                                  t.altitude_m, t.battery_pct, frame.model_dump_json()))

        obs, error = self._extract(frame)
        with self._db:
            tracked = None
            if obs is not None:
                self._db.execute("INSERT INTO observations VALUES (?,?)", (fid, obs.source))
                tracked = track(self._db, frame, obs, self.policy.max_gap)
            self.rules.apply(frame, tracked)
            self._db.execute("UPDATE frames SET processing_status=?,error=? WHERE frame_id=?",
                             ("failed" if error else "complete", error, fid))
        return self.history.frames(frame_id=fid)[0]

    def run(self, frames):
        return [self.process(frame) for frame in frames]
