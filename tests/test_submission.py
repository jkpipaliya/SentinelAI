import json
from datetime import timedelta

from streamlit.testing.v1 import AppTest

from sentinelai import session_analyst as qa
from sentinelai.extraction import GroqAgent
from sentinelai.pipeline import Pipeline
from sentinelai.simulation import load_frames


def test_local_outage_and_explicit_replay(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY",raising=False)
    frames=load_frames()
    p=Pipeline(GroqAgent())
    p.run(frames)
    assert len(p.history.frames())==32 and p.history.stats()["failed"]==32
    assert not p.history.objects() and [a["rule"] for a in p.history.alerts()]==["low_battery"]
    replay=Pipeline()
    replay.run(frames)
    assert len(replay.history.alerts())==4
    first=qa.activity_log(replay.history.objects()[0])
    assert all(term in first["Activity"] for term in ("blue pickup","V17","entering","main gate"))
    assert "12:00:30 PM IST" in first["Time"]


def test_explorer_without_model():
    app=AppTest.from_file("../app.py",default_timeout=20).run()
    next(b for b in app.button if b.label=="Process remaining").click().run()
    def indexed_ids():
        assert not app.exception
        table=next(d.value for d in app.tabs[3].dataframe if "processing_status" in d.value.columns)
        return list(table["frame_id"])
    assert indexed_ids()==[f.frame_id for f in load_frames()]
    def select(label,value):
        next(s for s in app.selectbox if s.label==label).select(value).run()
    select("Object type","vehicle")
    select("Location","main_gate")
    assert indexed_ids()==["F002","F006","F008","F009"]
    dates=[f["timestamp"] for f in app.session_state.engine.history.frames()]
    app.select_slider[0].set_value((dates[5],dates[7])).run()
    assert indexed_ids()==["F006","F008"]


def test_small_session_single_call(monkeypatch):
    p=Pipeline()
    p.run(load_frames())
    calls=[]
    def complete(agent,prompt,data):
        calls.append(data)
        return json.dumps(dict(answer="It entered twice.",supported=True,frames=["F002","F009"]))
    monkeypatch.setattr(qa.analyst,"complete",complete)
    agent=type("Agent",(),{"client":True})()
    mode,text,_=qa.answer(p.history,"How often did V17 enter?",agent=agent,policy=p.policy)
    assert mode=="Live Groq" and "F009" in text and len(calls)==1
    k=calls[0]["session"]
    assert k["statistics"]["frames"]==len(k["frames"])==32
    assert len(k["events"])==9 and len(k["alerts"])==4
    for raw,stored in zip(load_frames(),k["frames"],strict=True):
        assert raw.description==stored["description"] and raw.telemetry.battery_pct==stored["battery_pct"]
    assert k["frames"][1]["objects"][0]["visible_marker"]=="V17"
    monkeypatch.setattr(qa.analyst,"complete",lambda *args:'{"supported":true,"answer":"F999","frames":["F999"]}')
    assert qa.answer(p.history,"What is the driver's name?",agent=agent)[0]=="Local fallback"
    monkeypatch.setattr(qa.analyst,"complete",lambda *args:'{"supported":false,"answer":"Unknown","frames":[]}')
    assert "does not establish" in qa.answer(p.history,"Who was driving?",agent=agent)[1]


def test_large_session_retains_structured_route(monkeypatch):
    p=Pipeline()
    f=load_frames()[0]
    for i in range(qa.MAX_FRAMES+1):
        p.process(f.model_copy(update={"frame_id":str(i),"timestamp":f.timestamp+timedelta(seconds=i)}))
    assert qa.session_knowledge(p.history,p.policy) is None
    monkeypatch.setattr(qa.analyst,"answer",lambda *args:("structured","ok",{}))
    assert qa.answer(p.history,"How many frames?",agent=type("Agent",(),{"client":True})())[0]=="structured"


def test_time_range_works_during_groq_outage():
    p = Pipeline()
    p.run(load_frames())
    unavailable = type("Agent", (), {"client": None})()
    mode, text, _ = qa.answer(
        p.history,
        "Show frames from December 21, 00:02:30 to 00:03:30 IST, inclusive",
        agent=unavailable,
    )
    assert mode == "Local fallback"
    assert all(frame in text for frame in ("F026", "F027", "F028"))
    assert "fenced storage enclosure" in text
    p.close()


def test_followup_alerts_are_scoped_to_previous_frames(monkeypatch):
    p=Pipeline()
    p.run(load_frames())
    agent=type("Agent",(),{"client":True})()
    captured=[]
    def complete(agent,prompt,data):
        captured.append(data)
        return json.dumps({"supported":True,"answer":"irrelevant","frames":["F026"],
                           "reference":{"relation":"continue","turn":0,"operation":"check_alerts"}})
    monkeypatch.setattr(qa.analyst,"complete",complete)
    conversation=[{"question":"Show all pickup truck frames.",
                   "answer":"Frames F002, F003, F004, F005, F006, F008, F009, F010, F011, F012.",
                   "plan":{"frames":["F002","F003","F004","F005","F006","F008","F009","F010","F011","F012"]}}]
    mode,text,_=qa.answer(p.history,"do we have any alert for those frames?",agent=agent,
                          conversation=conversation,policy=p.policy)
    assert "No recorded alerts" in text
    assert "F026" not in text
    assert mode=="Local verified answer"
    assert not captured
    p.close()


def test_followup_context_is_sent_and_restricted(monkeypatch):
    p=Pipeline();p.run(load_frames())
    agent=type("Agent",(),{"client":True})()
    def complete(agent,prompt,data):
        assert data["conversation"][0]["frames"]==["F002","F003"]
        return json.dumps({"supported":True,"answer":"The frame shows V17 entering.","frames":["F002"],
                           "reference":{"relation":"continue","turn":0}})
    monkeypatch.setattr(qa.analyst,"complete",complete)
    mode,text,_=qa.answer(p.history,"what did those frames show?",agent=agent,
                          conversation=[{"answer":"Frames F002, F003.","plan":{"frames":["F002","F003"]}}],policy=p.policy)
    assert mode=="Live Groq" and "F002" in text
    p.close()


def test_topic_change_does_not_inherit_frames(monkeypatch):
    p=Pipeline();p.run(load_frames())
    monkeypatch.setattr(qa.analyst,"complete",lambda *args: json.dumps({
        "supported":True,"answer":"Storage access alert at F026.","frames":["F026"],
        "reference":{"relation":"independent"}}))
    mode,text,state=qa.answer(p.history,"What happened in restricted storage?",
        agent=type("Agent",(),{"client":True})(),
        conversation=[{"answer":"Pickup frames F002", "plan":{"frames":["F002"]}}])
    assert mode=="Live Groq" and state["frames"]==["F026"]
    p.close()


def test_ambiguous_or_legacy_memory_requests_clarification(monkeypatch):
    p=Pipeline();p.run(load_frames())
    for reference in ({"relation":"ambiguous"},{"relation":"continue","turn":0}):
        monkeypatch.setattr(qa.analyst,"complete",lambda *args: json.dumps({
            "supported":True,"answer":"Guess","frames":["F026"],"reference":reference}))
        mode,text,state=qa.answer(p.history,"What about those?",
            agent=type("Agent",(),{"client":True})(),conversation=[{"answer":"F002"}])
        assert mode=="Clarification required" and not state["frames"]
    p.close()
