"""Read a single chronological replay without consulting evaluation labels."""

from pathlib import Path

from pydantic import TypeAdapter

from .models import Frame

DEFAULT_REPLAY = Path(__file__).resolve().parents[1] / "data" / "frames.json"


def load_frames(path: Path = DEFAULT_REPLAY) -> list[Frame]:
    """Raise ValueError for invalid data or OSError for an unreadable file."""
    return parse_frames(path.read_bytes())


def parse_frames(data: bytes) -> list[Frame]:
    frames = TypeAdapter(list[Frame]).validate_json(data)
    if not frames:
        raise ValueError("Replay must contain at least one frame")
    seen = set()
    for index, frame in enumerate(frames):
        if frame.frame_id in seen:
            raise ValueError(f"Duplicate frame ID {frame.frame_id}")
        if index and frame.timestamp <= frames[index - 1].timestamp:
            raise ValueError(f"Timestamps must increase at {frame.frame_id}")
        seen.add(frame.frame_id)
    return frames
