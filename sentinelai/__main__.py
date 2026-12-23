"""Run the synthetic monitoring sequence locally."""
import argparse
import json

from .extraction import GroqAgent, ReplayAgent
from .pipeline import Pipeline
from .simulation import load_frames


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["groq", "replay"], default="replay")
    parser.add_argument("--limit", type=int, default=32)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    session = Pipeline(GroqAgent() if args.mode == "groq" else ReplayAgent())
    try:
        session.run(load_frames()[:args.limit])
        h = session.history
        print(json.dumps(dict(mode=args.mode, statistics=h.stats(),
                              failures=[f["error"] for f in h.frames() if f["error"]][:1],
                              observation=h.objects(frame_id="F002"),
                              entries=h.events("entry"), alerts=h.alerts(),
                              indexed=h.frames(frame_id="F031")), indent=2))
    finally:
        session.close()


if __name__ == "__main__":
    main()
