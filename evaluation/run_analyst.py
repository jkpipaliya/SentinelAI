"""Run with python -m evaluation.run_analyst [--live]. Saves only synthetic QA results."""
import argparse
import json
import time
from pathlib import Path

from sentinelai.analyst import answer
from sentinelai.extraction import GroqAgent
from sentinelai.pipeline import Pipeline
from sentinelai.simulation import load_frames


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--case",action="append",type=int,help="Run one-based case number; repeatable")
    parser.add_argument("--frames",help="Comma-separated frame IDs for a focused live investigation")
    args=parser.parse_args()
    agent=GroqAgent(retries=1) if args.live else None
    if args.live and not agent.client:
        parser.error("Set GROQ_API_KEY before running.")
    p=Pipeline(agent)
    stages=[]
    for frame in load_frames():
        if args.frames and frame.frame_id not in args.frames.split(","):
            continue
        start=time.monotonic()
        row=p.process(frame)
        stages.append(dict(frame=frame.frame_id,status=row["processing_status"],error=row["error"],seconds=round(time.monotonic()-start,2)))
        if args.live:
            time.sleep(3)
    print(p.history.stats(),flush=True)
    output={"extraction":stages,"turns":[]}
    path=args.output or Path(__file__).with_name("live_results.json" if args.live else "offline_results.json")
    previous=None
    cases=json.loads(Path(__file__).with_name("analyst_cases.json").read_text())
    for index,(question,terms,refs) in enumerate(cases,1):
        if args.case and index not in args.case:
            continue
        start=time.monotonic()
        diag={}
        mode,text,previous=answer(p.history,question,previous,agent,diagnostics=diag,policy=p.policy)
        row=dict(question=question,mode=mode,answer=text,diagnostics=diag,
                 seconds=round(time.monotonic()-start,3),
                 expected_terms_present=all(t.lower() in text.lower() for t in terms),
                 expected_refs_present=all(r in text for r in refs))
        output["turns"].append(row)
        path.write_text(json.dumps(output,indent=2))
        print(mode,diag["intent"],row["seconds"],flush=True)
        if args.live:
            time.sleep(4)


if __name__=="__main__":
    main()
