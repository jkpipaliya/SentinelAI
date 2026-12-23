import json
import pytest
from streamlit.testing.v1 import AppTest
from sentinelai import analyst
from sentinelai.pipeline import Pipeline
from sentinelai.simulation import load_frames
from sentinelai.extraction import grounded
from sentinelai.models import DetectedObject


@pytest.fixture
def history():
    p = Pipeline()
    p.run(load_frames())
    yield p.history
    p.close()


class Agent:
    client = True


def test_followup(history):
    _, text, previous = analyst.answer(history,"How many visits did V17 make?")
    assert "2 entries" in text and "F002" in text
    assert "210 observed seconds" in analyst.answer(history,"What about its history?",previous)[1]


def test_model_route(history,monkeypatch):
    monkeypatch.setattr(analyst,"complete",lambda *args:'{"tool":"evidence","alert_id":"A5"}')
    label,text,_ = analyst.answer(history,"Why?",agent=Agent())
    assert label=="Groq retrieval · local answer fallback" and "F023" in text
    monkeypatch.setattr(analyst,"complete",lambda *args:'{"tool":"sql","sql":"DELETE FROM frames"}')
    label,text,_ = analyst.answer(history,"session statistics",agent=Agent())
    assert label=="Local fallback" and "frames 32" in text


def test_monitoring_summary(history,monkeypatch):
    monkeypatch.setattr(analyst,"complete",lambda *args:'{"order":[2,1,0]}')
    label,text = analyst.summary(history,Agent())
    assert label=="Groq summary" and "4 alerts" in text
    monkeypatch.setattr(analyst,"complete",lambda *args:'{"order":[99]}')
    assert analyst.summary(history,Agent())[0]=="Local summary"


def test_rising_smoke():
    text = "Gray smoke rises from a bin."
    assert grounded(DetectedObject(kind="smoke",activity="moving",description=text),text)


def test_dashboard_reruns_and_reset():
    app = AppTest.from_file("../app.py", default_timeout=20).run()
    def press(label):
        next(b for b in app.button if b.label==label).click().run()
        assert not app.exception
    press("Process next frame")
    app.run()
    assert app.session_state.engine.history.stats()["frames"]==1
    press("Process remaining")
    assert app.session_state.engine.history.stats()["alerts"]==4
    press("Refresh monitoring summary")
    app.chat_input[0].set_value("How many visits did V17 make?").run()
    assert "2 entries" in app.session_state.turns[-1][2]
    press("Start / reset session")
    assert app.session_state.engine.history.stats()["frames"]==0 and not app.session_state.turns


def test_critical_signaled_frames(history, monkeypatch):
    question = "What are the critical signaled frames"
    monkeypatch.setattr(analyst, "complete", lambda *args: '{"tool":"unknown"}')
    for agent in (None, Agent()):
        _, text, query = analyst.answer(history, question, agent=agent)
        assert query["severity"] == "critical"
        assert "F029" in text and "garage" in text and "smoke" in text
        assert "F031" not in text
    session = Pipeline()
    session.run(load_frames()[:28])
    assert "No matching critical alerts" in analyst.answer(session.history, question)[1]
    session.close()


@pytest.mark.parametrize("live", [False, True])
def test_patrol_questions(history, monkeypatch, live):
    monkeypatch.setattr(analyst, "complete", lambda *args: '{"tool":"unknown"}')
    agent = Agent() if live else None
    text = analyst.answer(history, "what vehicle were observed today?", agent=agent)[1]
    assert "2026-12-21" in text and "No matching vehicle" in text
    text = analyst.answer(history, "Tell me about the loitering incident.", agent=agent)[1]
    assert "A5" in text and "resolved" in text and "F023" in text
    text = analyst.answer(history, "What was the lowest recorded battery percentage?", agent=agent)[1]
    assert "18%" in text and "F032" in text and len(text.splitlines()) == 1


def test_today_before_midnight():
    session = Pipeline()
    session.run(load_frames()[:12])
    text = analyst.answer(session.history, "what vehicles were observed today?")[1]
    assert "2026-12-20" in text and "vehicle:V17" in text and "F008" in text
    session.close()


def test_four_turn_investigation(history, monkeypatch):
    plans = iter([{"tool":"session_summary"},{"tool":"visits","entity_id":"vehicle:V17"},
                  {"tool":"latest","kind":"pickup"},{"tool":"compare","attributes":{"marker":"unmarked"}}])
    def controlled(agent, prompt, data):
        if "facts" in data:
            return json.dumps({"answer":data["facts"]})
        return json.dumps(next(plans))
    monkeypatch.setattr(analyst,"complete",controlled)
    previous = None
    for question, expected in [
        ("What objects and activities were observed during the monitoring session?",
         ["Daytime","Nighttime","restricted storage","smoke","18%"]),
        ("How many times did the blue pickup marked V17 enter the property, and at what times?",
         ["2 entries","12:00:30 PM IST","F002","12:04:00 PM IST","F009"]),
        ("Where and when was it last seen?",["parked","garage","12:05:30 PM IST","F012"]),
        ("Was the unmarked blue pickup passing on the public road the same vehicle as V17?",
         ["cannot be confirmed","F008","F002"])]:
        details = {}
        mode,text,previous = analyst.answer(history,question,previous,Agent(),diagnostics=details)
        assert all(term in text for term in expected)
        assert mode=="Groq retrieval" and details["reads"] and not details["errors"]


def test_manual_questions_in_sequence(history):
    from pathlib import Path
    cases=json.loads((Path(__file__).parents[1]/"evaluation/analyst_cases.json").read_text())
    prev=None
    for question,terms,refs in cases:
        _,text,prev=analyst.answer(history,question,prev)
        assert all(t.lower() in text.lower() for t in terms), question
        assert all(ref in text for ref in refs), question


@pytest.mark.parametrize("question,expected",[
    ("Who waited longer at the gate?", "210 seconds"),
    ("Recap the patrol in a single sentence.", "battery"),
    ("What happened in restricted storage?", "F028"),
    ("What is the registration for V17?", "unavailable"),
    ("Minimum drone battery?", "12:05:30 AM"),
])
def test_alternate_wording(history,question,expected):
    assert expected in analyst.answer(history,question)[1]


def test_unseen_window_and_policy():
    from datetime import timedelta
    from sentinelai.rules import Policy
    policy=Policy(wait_seconds=60)
    p=Pipeline(policy=policy)
    frames=load_frames()[16:24]
    for f in frames:
        f.timestamp+=timedelta(days=4)
        f.frame_id="X"+f.frame_id
    p.run(frames)
    result=analyst.answer(p.history,"Explain loitering",policy=policy)[1]
    assert "60-second threshold" in result and "XF019" in result
    text=analyst.answer(p.history,"From December 24 at 23:59:30 to December 25 at 00:00:30")[1]
    assert "XF020" in text and "XF022" in text and "XF019" not in text
    p.close()


def test_multi_read_plan(history,monkeypatch):
    def complete(agent,prompt,data):
        if "facts" in data:
            return json.dumps({"answer":data["facts"]})
        return json.dumps({"calls":[{"tool":"durations","attributes":{"color":c},"activity":"waiting"} for c in ("gray","red")]})
    monkeypatch.setattr(analyst,"complete",complete)
    d={}
    _,result,_=analyst.answer(history,"Contrast the two visitors",agent=Agent(),diagnostics=d)
    assert len(d["calls"])==2 and d["stages"]["validation"]=="passed"
    assert "30 seconds" in result and "210 seconds" in result


def test_iso_offset_window(history):
    _,text,_=analyst.answer(history,"Show frames from 2026-12-20T18:29:00Z to 2026-12-20T18:31:30Z")
    assert "F019" in text and "F024" in text and "F025" not in text


def test_sanitized_provider_stage(history,monkeypatch):
    from groq import RateLimitError
    import httpx
    response=httpx.Response(429,request=httpx.Request("POST","https://example.com"))
    def fail(*args):
        raise RateLimitError("sensitive provider text",response=response,body=None)
    monkeypatch.setattr(analyst,"complete",fail)
    d={}
    _,text,_=analyst.answer(history,"Minimum battery?",agent=Agent(),diagnostics=d)
    assert d["stages"]["planner"]=="RateLimitError HTTP 429"
    assert "sensitive" not in str(d)
    assert d["stages"]["retrieval"]=="matched" and "18%" in text


def test_attribute_request_distinguishes_missing_entity(history):
    assert "unavailable" in analyst.answer(history,"What plate is recorded for V17?")[1]
    assert "unavailable in the observations" not in analyst.answer(history,"What plate is recorded for VAN42?")[1]


def test_battery_tie_in_new_session():
    p=Pipeline()
    frames=load_frames()[:3]
    for f in frames:
        f.telemetry.battery_pct=75
    p.run(frames)
    _,result,_=analyst.answer(p.history,"Minimum battery?")
    assert "75%" in result and "F001" in result and "F003" not in result


def test_dashboard_reports_modes_and_offline_stages():
    app=AppTest.from_file("../app.py", default_timeout=20).run()
    assert app.session_state.mode=="Replay"
    assert any("Analyst: Offline" in c.value for c in app.caption)
    app.chat_input[0].set_value("Session statistics").run()
    assert app.session_state.turns[-1][-1]["stages"]["planner"]=="offline selected"


def test_one_anonymous_attribute_group(history):
    _,text,_=analyst.answer(history,"How long was the gray-coated person waiting?")
    assert "30 seconds" in text and "red person" not in text


@pytest.mark.parametrize(("question","bad_call","expected"),[
    ("What activity occurred in restricted storage?", {"tool":"attributes","requested":["activity"]}, "F028"),
    ("What was the lowest battery percentage?", {"tool":"telemetry","requested":["battery_percentage"]},"F032"),
    ("How was the loitering threshold met?", {"tool":"alerts","requested":["threshold","duration"]}, "180-second"),
    ("Was the unmarked blue pickup the same vehicle as V17?", {"tool":"attributes","entity_id":"vehicle:V17"}, "F008"),
])
def test_observed_provider_plan_mismatches(history,monkeypatch,question,bad_call,expected):
    def complete(agent,prompt,data):
        if "facts" in data:
            return json.dumps({"answer":data["facts"]})
        return json.dumps({"calls":[bad_call]})
    monkeypatch.setattr(analyst,"complete",complete)
    details={}
    _,result,_=analyst.answer(history,question,agent=Agent(),diagnostics=details)
    assert expected in result and details["stages"]["plan_adjustment"]
