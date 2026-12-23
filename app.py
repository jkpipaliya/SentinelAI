from collections import Counter
from datetime import datetime
from pathlib import Path
import os
import shlex
from typing import get_args

import streamlit as st

from sentinelai.analyst import summary
from sentinelai.session_analyst import activity_log, answer
from sentinelai.extraction import GroqAgent, ReplayAgent
from sentinelai.models import Frame, Zone
from sentinelai.pipeline import Pipeline
from sentinelai.simulation import load_frames, parse_frames

st.set_page_config(page_title="SentinelAI · Patrol monitor", layout="wide")
state = st.session_state
scenarios = {"Full patrol": slice(None), "Vehicle visits": slice(0,12),
             "Gate watch": slice(12,25), "Storage and garage": slice(25,None)}
severity = {"critical":"🔴", "high":"🟠", "medium":"🟡", "low":"🔵"}


def configured_agent():
    settings = {}
    path = Path(__file__).with_name(".env")
    if path.is_file():
        for line in path.read_text().splitlines():
            key, _, value = line.strip().removeprefix("export ").partition("=")
            if key.strip() in {"GROQ_API_KEY","GROQ_MODEL"}:
                words = shlex.split(value, comments=True)
                if len(words)==1:
                    settings[key.strip()]=words[0]
    try:
        settings.update({k:st.secrets[k] for k in ("GROQ_API_KEY","GROQ_MODEL") if k in st.secrets})
    except FileNotFoundError:
        pass
    return GroqAgent(api_key=os.getenv("GROQ_API_KEY") or settings.get("GROQ_API_KEY"),
                     model=os.getenv("GROQ_MODEL") or settings.get("GROQ_MODEL"))


def restart(frames, mode, name):
    if "engine" in state:
        state.engine.close()
    state.engine = Pipeline(configured_agent() if mode == "Live Groq" else ReplayAgent())
    state.update(queue=frames, mode=mode, patrol=name, cursor=0, turns=[], brief=None)


with st.sidebar:
    st.header("Patrol controls")
    with st.form("setup"):
        scenario = st.selectbox("Scenario", [*scenarios, "Custom JSON", "Custom frame"])
        mode = st.radio("Inference", ["Replay", "Live Groq"], horizontal=True)
        upload = st.file_uploader("Custom dataset", type="json")
        with st.expander("Custom frame input"):
            description = st.text_area("Description")
            location = st.selectbox("Frame location", get_args(Zone))
            timestamp = st.text_input("Timestamp with UTC offset", "2026-12-20T23:58:00+05:30")
            altitude = st.number_input("Altitude (m)", min_value=0.0,value=15.0)
            battery = st.number_input("Battery (%)",0,100,90)
        start = st.form_submit_button("Start / reset session")
    if "engine" not in state:
        restart(load_frames(),"Replay","Full patrol")
    if start:
        try:
            if scenario == "Custom JSON":
                if not upload or upload.size > 1024*1024:
                    raise ValueError("Select a JSON file up to 1 MB.")
                frames = parse_frames(upload.getvalue())
            elif scenario == "Custom frame":
                frames = [Frame(frame_id="C001",timestamp=timestamp,description=description,
                    telemetry=dict(location=location,altitude_m=altitude,battery_pct=battery))]
            else:
                frames = load_frames()[scenarios[scenario]]
            restart(frames,mode,scenario)
        except ValueError as exc:
            st.error(str(exc))
    done = state.cursor == len(state.queue)
    step = st.button("Process next frame",disabled=done)
    run = st.button("Process remaining",disabled=done,type="primary")
    if step or run:
        end = state.cursor+1 if step else len(state.queue)
        with st.spinner("Processing frames…"):
            while state.cursor < end:
                state.engine.process(state.queue[state.cursor])
                state.cursor += 1
    st.progress(state.cursor/len(state.queue),text=f"{state.cursor} / {len(state.queue)} frames")

h = state.engine.history
agent = state.engine.agent if state.mode=="Live Groq" else None
frames, objects, events, alerts = h.frames(), h.objects(), h.events(), h.alerts()
stats = h.stats()
status = "Complete" if state.cursor==len(state.queue) else "In progress" if state.cursor else "Ready"
st.title("SentinelAI")
st.caption(f"Drone Security Analyst Agent  •  Simulated text frames  •  {state.patrol}  •  {state.mode}  •  {status}")
if stats["failed"]:
    st.warning(f"{stats['failed']} extractions failed. Inspect each frame for details.")
overview, timeline, incidents, explorer, chat = st.tabs(["Overview","Activity Timeline","Security Alerts","Frame Explorer","AI Security Analyst"])
with overview:
    for col,key in zip(st.columns(4),["frames","entities","events","alerts"]):
        col.metric(key.title(),stats[key])
    totals = Counter(a["severity"] for a in alerts)
    st.caption("   ·   ".join(f"{icon} {level.title()} {totals[level]}" for level,icon in severity.items()))
    if frames:
        f = frames[-1]
        with st.container(border=True):
            st.subheader(f"Current frame · {f['frame_id']}")
            st.text(f['description'])
            st.caption(f"{f['timestamp']}  ·  {f['location']}  ·  Altitude {f['altitude_m']:g} m  ·  Battery {f['battery_pct']}%")
        if st.button("Refresh monitoring summary"):
            state.brief = (*summary(h,agent),state.cursor)
        label,brief,count = state.brief or (*summary(h),state.cursor)
        st.info(brief)
        st.caption(f"{label} · through frame {count}")
        left,right = st.columns(2)
        left.subheader("Recent activity")
        left.dataframe([activity_log(r) for r in objects[-4:][::-1]],hide_index=True)
        right.subheader("Recent alerts")
        right.dataframe(alerts[-4:][::-1])
    else:
        st.info("Process the next frame to begin the patrol.")
with timeline:
    zone = st.selectbox("Timeline location",["All",*get_args(Zone)])
    st.subheader("Activity log")
    st.dataframe([activity_log(r) for r in objects if zone=="All" or r["location"]==zone],hide_index=True)
    st.subheader("Recorded events")
    st.dataframe([r for r in events if zone=="All" or r["location"]==zone])
with incidents:
    if not alerts:
        st.info("No alerts recorded in this session.")
    for a in reversed(alerts):
        with st.expander(f"{severity[a['severity']]} {a['severity'].upper()} · {a['rule']} · {a['status']} · {a['alert_id']}"):
            st.write(a["reason"],a["recommendation"])
            st.caption(f"{a['raised_at']} · {a['location']} · {a['event_id']}")
            st.dataframe([{k:v for k,v in row.items() if k!="original_json"} for row in h.evidence(a["alert_id"])])
with explorer:
    if frames:
        cols = st.columns(3)
        fid = cols[0].selectbox("Frame ID",["All"]+[r["frame_id"] for r in frames])
        loc = cols[1].selectbox("Location",["All",*get_args(Zone)])
        kind = cols[2].selectbox("Object type",["All",*sorted({r["kind"] for r in objects})])
        cols = st.columns(2)
        activity = cols[0].selectbox("Activity",["All",*sorted({r["activity"] for r in objects})])
        attr = cols[1].selectbox("Attribute",["All",*sorted({f"{k}={v}" for r in objects for k,v in r['attributes'].items()})])
        dates = [f["timestamp"] for f in frames]
        bounds = st.select_slider("UTC time range",dates,value=(dates[0],dates[-1])) if len(dates)>1 else (dates[0],dates[0])
        matches = h.frames(*(datetime.fromisoformat(t) for t in bounds),location=None if loc=="All" else loc,frame_id=None if fid=="All" else fid)
        obs = h.objects(None if kind=="All" else kind,dict([attr.split("=",1)]) if attr!="All" else None)
        obs = [r for r in obs if activity=="All" or r["activity"]==activity]
        if (kind,activity,attr)!=("All","All","All"):
            matches = [f for f in matches if f["frame_id"] in {o["frame_id"] for o in obs}]
        st.dataframe(matches)
        st.dataframe([r for r in obs if r["frame_id"] in {f["frame_id"] for f in matches}])
    else:
        st.caption("Indexed frames will appear here.")
with chat:
    preference = st.radio("Analyst inference", ["Follow patrol mode", "Live Groq", "Offline"], horizontal=True)
    if preference == "Live Groq" and agent is None:
        if "chat_agent" not in state:
            state.chat_agent = configured_agent()
        agent = state.chat_agent
    if preference == "Offline":
        agent = None
    st.caption(f"Active frame extraction: {state.mode} · Analyst: " +
               (f"Groq ({agent.model})" if agent and agent.client else
                "Groq credential missing" if agent else "Offline"))
    show_diagnostics = st.checkbox("Show analyst diagnostics")
    question = st.chat_input("Ask about visits, telemetry or alert evidence")
    if question:
        previous = state.turns[-1][3] if state.turns else None
        details = {}
        context = [{"question":t[0],"answer":t[2][:1200],"plan":t[3]} for t in state.turns[-4:]]
        label,result,query = answer(h,question,previous,agent,context,details,policy=state.engine.policy)
        state.turns.append((question,label,result,query,details))
    for question,label,result,_,*metadata in state.turns:
        st.chat_message("user").text(question)
        with st.chat_message("assistant"):
            st.caption("Offline retrieval" if metadata and metadata[0].get("stages",{}).get("planner")=="offline selected" else label)
            st.text(result)
            if metadata:
                for error in metadata[0]["errors"]:
                    st.caption(error)
                if show_diagnostics:
                    st.json(metadata[0])
