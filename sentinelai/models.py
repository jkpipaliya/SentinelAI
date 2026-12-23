"""Validated inputs and records for one monitoring session."""

from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Zone = Literal["main_gate", "driveway", "garage", "restricted_storage", "parking"]
Rule = Literal["loitering", "restricted_access", "smoke", "low_battery"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Telemetry(Record):
    location: Zone
    altitude_m: float = Field(strict=True, ge=0)
    battery_pct: int = Field(strict=True, ge=0, le=100)


class Frame(Record):
    frame_id: Text
    timestamp: AwareDatetime
    description: Text
    telemetry: Telemetry


class DetectedObject(Record):
    kind: Literal["person", "vehicle", "smoke", "fire", "other"]
    description: Text
    activity: Literal["entering", "exiting", "moving", "waiting", "parked",
                      "visible", "unknown"]
    attributes: dict[Text, Text] = Field(default_factory=dict)
    visible_marker: Text | None = None


class Observation(Record):
    frame_id: Text
    location: Zone | None = None
    source: Literal["groq", "replay"]
    objects: list[DetectedObject]


class EvidenceRecord(Record):
    evidence_frame_ids: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def distinct_evidence(self) -> Self:
        if len(set(self.evidence_frame_ids)) != len(self.evidence_frame_ids):
            raise ValueError("Evidence frame IDs must be unique")
        return self


class Event(EvidenceRecord):
    event_id: Text
    kind: Literal["entry", "exit", "presence", "smoke", "low_battery"]
    entity_id: Text | None = None
    location: Zone
    started_at: AwareDatetime
    last_seen_at: AwareDatetime

    @model_validator(mode="after")
    def chronological(self) -> Self:
        if self.last_seen_at < self.started_at:
            raise ValueError("Event ends before it starts")
        return self


class Alert(EvidenceRecord):
    alert_id: Text
    event_id: Text
    location: Zone | None = None
    rule: Rule
    severity: Literal["medium", "high", "critical"]
    raised_at: AwareDatetime
    reason: Text
    recommendation: Text
    status: Literal["open", "resolved"] = "open"
