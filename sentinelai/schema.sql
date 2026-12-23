PRAGMA foreign_keys = ON;
CREATE TABLE frames (
 frame_id TEXT PRIMARY KEY, timestamp TEXT UNIQUE NOT NULL, description TEXT,
 location TEXT, altitude_m REAL, battery_pct INTEGER, processing_status TEXT,
 error TEXT, original_json TEXT
);
CREATE INDEX by_location ON frames(location,timestamp);
CREATE TABLE observations (frame_id TEXT PRIMARY KEY REFERENCES frames, source TEXT);
CREATE TABLE entities (
 entity_id TEXT PRIMARY KEY, kind TEXT, marker TEXT, first_seen TEXT,
 last_seen TEXT, observed_seconds REAL, last_transition TEXT, UNIQUE(kind,marker)
);
CREATE TABLE objects (
 frame_id TEXT REFERENCES observations, ordinal INTEGER, entity_id TEXT REFERENCES entities,
 kind TEXT, activity TEXT, description TEXT, visible_marker TEXT, attributes TEXT,
 PRIMARY KEY(frame_id,ordinal)
);
CREATE INDEX by_kind ON objects(kind,frame_id);
CREATE INDEX by_entity ON objects(entity_id,frame_id);
CREATE TABLE events (
 event_id TEXT PRIMARY KEY, kind TEXT, entity_id TEXT REFERENCES entities,
 location TEXT, started_at TEXT, last_seen_at TEXT
);
CREATE INDEX by_activity ON events(entity_id,kind);
CREATE TABLE alerts (
 alert_id TEXT PRIMARY KEY, event_id TEXT REFERENCES events, rule TEXT, severity TEXT,
 raised_at TEXT, location TEXT, reason TEXT, recommendation TEXT, status TEXT,
 UNIQUE(event_id,rule)
);
CREATE TABLE event_frames (
 event_id TEXT REFERENCES events, frame_id TEXT REFERENCES frames, PRIMARY KEY(event_id,frame_id)
);
CREATE TABLE alert_frames (
 alert_id TEXT REFERENCES alerts, frame_id TEXT REFERENCES frames, PRIMARY KEY(alert_id,frame_id)
);
