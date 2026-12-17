import httpx
import pytest
from fastapi.testclient import TestClient

from app import llm
from app.main import app
from app.tutoring.guardrails import reveals_answer
from tests.helpers import begin, problem

client = TestClient(app)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def use_llm(monkeypatch, answer):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(llm, "generate_json", lambda *a, **k: answer)


def send_photos(data=PNG):
    return client.post("/api/extract", files={"question": ("q.png", data), "attempt": ("a.png", data)})


def test_session_round_trip():
    session = client.post("/api/diagnose", json={"problem": problem("2(x+3)=14", "2x+3=14").model_dump()}).json()
    response = client.post("/api/respond", json={"session": session, "reply": "2x+6=14\n2x=8\nx=4"})
    assert response.status_code == 200
    assert response.json()["phase"] == "transfer"


def test_setup_lists_both_students():
    body = client.get("/api/setup").json()
    assert [s["id"] for s in body["scenarios"]] == ["student-a", "student-b"]


def test_unconfirmed_reading_is_not_diagnosed():
    p = problem("2(x+3)=14", "2x+3=14")
    p.needs_student_confirmation = True
    assert client.post("/api/diagnose", json={"problem": p.model_dump()}).status_code == 409


def test_unsupported_question_explains_itself():
    response = client.post("/api/diagnose", json={"problem": problem("x+y=2", "x=2").model_dump()})
    assert response.status_code == 422 and "single variable" in response.json()["detail"]


def test_tampered_session_is_rejected_cleanly():
    session = begin("2(x+3)=14", "2x+3=14").model_dump()
    session["working_line"] = "not maths"
    assert client.post("/api/respond", json={"session": session, "reply": "x"}).status_code == 409


def test_photos_need_a_key_and_a_real_image():
    assert send_photos().status_code == 503
    assert send_photos(b"<script>").status_code == 415
    assert send_photos(PNG + b"0" * 4 * 1024 * 1024).status_code == 413


@pytest.mark.parametrize("confidence,ambiguities,step,confirm", [
    (0.98, [], "2x + 3 = 14", False),
    (0.5, [], "2x + 3 = 14", True),
    (0.98, ["3 or 8?"], "2x + 3 = 14", True),
    (0.98, [], "2x ? 14", True),
])
def test_ambiguous_photos_ask_for_confirmation(monkeypatch, confidence, ambiguities, step, confirm):
    use_llm(monkeypatch, {"question_text": "Solve", "question_expression": "2(x+3)=14",
                          "student_steps": [{"expression": step}], "confidence": confidence,
                          "ambiguities": ambiguities})
    assert send_photos().json()["needs_student_confirmation"] is confirm


def test_sideways_photo_is_flagged_and_escapes_are_cleaned(monkeypatch):
    use_llm(monkeypatch, {"upright": False, "question_text": "Solve", "question_expression": "",
                          "student_steps": [{"expression": "=> x \\u00d7 1/\\u221a2 = 3"}], "confidence": 0.95,
                          "ambiguities": []})
    found = send_photos().json()
    assert found["needs_student_confirmation"] and not found["photos_upright"]
    assert found["student_steps"][0]["expression"] == "x × 1/√2 = 3"


def test_several_equations_in_a_photo_stay_with_the_instruction(monkeypatch):
    use_llm(monkeypatch, {"question_text": "Solve:", "question_expression": "x + y = 3\\nx - y = 1",
                          "student_steps": [{"expression": "2x = 4"}], "confidence": 0.95, "ambiguities": []})
    found = send_photos().json()
    assert found["question_text"] == "Solve:\nx + y = 3\nx - y = 1" and found["question_expression"] == ""


@pytest.mark.parametrize("text,leaks", [
    ("Which terms does the 2 multiply in 2(x + 3) = 14?", False),
    ("You wrote 2x + 3 = 14. What happened to the 3?", False),
    ("It should be 2x + 6 = 14. See?", True),
    ("You should get 2x + 6 on the left.", True),
    ("So the answer is 4.", True),
    ("Try 5(y + 2) first. What do you get?", False),
])
def test_leak_guard(text, leaks):
    assert reveals_answer(text, "2(x + 3) = 14", ["2x + 3 = 14"]) is leaks


def test_leaking_model_message_is_replaced(monkeypatch):
    use_llm(monkeypatch, {"message": "The next line is 2x + 6 = 14."})
    message = begin("2(x+3)=14", "2x+3=14").messages[0]
    assert message.source == "template" and "2x + 6" not in message.text


def test_question_that_states_the_idea_is_replaced(monkeypatch):
    # Written by the live model during testing.
    use_llm(monkeypatch, {"message": "Remember, the 2 multiplies every term inside (x + 3). What do you get?"})
    assert begin("2(x+3)=14", "2x+3=14").messages[0].source == "template"


def test_good_model_message_is_used(monkeypatch):
    use_llm(monkeypatch, {"message": "What does the 2 outside the bracket do?"})
    assert begin("2(x+3)=14", "2x+3=14").messages[0].source == "llm"


def test_groq_request_uses_the_right_model_and_a_strict_schema(monkeypatch):
    sent = []

    def post(url, headers, json, timeout):
        sent.append(json)
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"choices": [{"message": {"content": '{"a": [{"b": "ok"}]}'}}]})

    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", post)
    llm._calls.clear()
    schema = {"type": "object", "properties": {"a": {"type": "array", "items": {
        "type": "object", "properties": {"b": {"type": "string"}}}}}}
    assert llm.generate_json("s", "t", schema) == {"a": [{"b": "ok"}]}
    llm.generate_json("s", "t", schema, images=[("image/png", PNG)])
    text, photo = sent
    assert (text["model"], photo["model"]) == ("openai/gpt-oss-120b", "qwen/qwen3.8-27b")
    assert photo["messages"][1]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    strict = text["response_format"]["json_schema"]["schema"]
    for part, field in ((strict, "a"), (strict["properties"]["a"]["items"], "b")):
        assert part["required"] == [field] and part["additionalProperties"] is False


def test_switches_model_at_the_limit(monkeypatch):
    used = []

    def post(url, headers, json, timeout):
        used.append(json["model"])
        full = json["model"] == "openai/gpt-oss-120b"
        return httpx.Response(429 if full else 200, request=httpx.Request("POST", url),
                              json={"choices": [{"message": {"content": "{}"}}]})

    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", post)
    llm._calls.clear()
    assert llm.generate_json("s", "t", {"type": "object", "properties": {}}) == {"weaker_model": True}
    assert used == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]


def test_groq_rate_limit_is_explained(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", lambda url, **k: httpx.Response(429, request=httpx.Request("POST", url)))
    llm._calls.clear()
    response = send_photos()
    assert response.status_code == 503 and "busy" in response.json()["detail"]


def test_only_retrieved_notes_are_credited(monkeypatch):
    use_llm(monkeypatch, {"message": "What does the 2 outside the bracket do?",
                          "used_notes": ["distribute-why", "distribute-area", "made-up"]})
    sources = begin("2(x+3)=14", "2x+3=14").messages[0].sources
    assert {s.place for s in sources} == {"Tutor notes"} and len(sources) == 2


def test_call_cap(monkeypatch):
    monkeypatch.setenv("LLM_CALLS_PER_MINUTE", "1")
    llm._calls.clear()
    llm._take_slot()
    with pytest.raises(llm.LLMUnavailable):
        llm._take_slot()
    llm._calls.clear()


def test_working_is_read_without_showing_the_question(monkeypatch):
    """With both photos in one call, the model rewrote x + y as x/2 + y to match the question."""
    calls = []

    def fake(system, text, schema, images=()):
        calls.append((text, len(images)))
        if "question_text" in schema["properties"]:
            return {"question_text": "If x/2 + y = 0.8, find a value.\n(a) 1", "question_expression": "",
                    "confidence": 1, "ambiguities": []}
        return {"line_count": 3, "confidence": 1, "ambiguities": [], "student_steps": [
            {"expression": "x + y = 0.8 —— (1)"}, {"expression": "= 7/(2x + y) = 5"}]}
    monkeypatch.setattr(llm, "configured", lambda: True)
    monkeypatch.setattr(llm, "generate_json", fake)
    found = send_photos().json()
    assert [n for _, n in calls] == [1, 1]
    assert "x, y" in calls[1][0] and "0.8" not in calls[1][0]
    assert [s["expression"] for s in found["student_steps"]] == ["x + y = 0.8", "7/(2x + y) = 5"]
    assert found["needs_student_confirmation"] and "may be missing" in found["ambiguities"][0]


@pytest.mark.parametrize("line,expected", [
    ("= 3/4", "= 3/4"), ("=> x = 4", "x = 4"), ("P(E) = 3/8 (1)", "P(E) = 3/8 (1)"), ("x = 2 ①", "x = 2"),
    ("= 7 = 4 + 5x", "7 = 4 + 5x"), ("x = 0.6.", "x = 0.6"), ("> b = y", "b = y"), ("x + y = 0.8 ····", "x + y = 0.8"),
])
def test_tidying_a_line(line, expected):
    from app.extraction.image_parser import tidy_line
    assert tidy_line(line) == expected


@pytest.mark.parametrize("line,flagged", [("2 7 = 4 + 5x", True), ("2 1/2 = 2.5", False), ("Frequency: 4, 6", False)])
def test_numbers_side_by_side_are_pointed_out(monkeypatch, line, flagged):
    use_llm(monkeypatch, {"question_text": "Solve it", "question_expression": "", "confidence": 1, "ambiguities": [],
                          "student_steps": [{"expression": line}]})
    assert send_photos().json()["needs_student_confirmation"] is flagged


@pytest.mark.parametrize("as_line", [True, False])
def test_a_cut_off_photo_is_a_warning_not_a_line(monkeypatch, as_line):
    note = "The photo cuts off the working"
    use_llm(monkeypatch, {"question_text": "Find y", "question_expression": "", "confidence": 1, "line_count": 2,
                          "ambiguities": [] if as_line else [note],
                          "student_steps": [{"expression": "b = y"}] + ([{"expression": note}] if as_line else [])})
    found = send_photos().json()
    assert [s["expression"] for s in found["student_steps"]] == ["b = y"] and found["needs_student_confirmation"]
    assert len(found["ambiguities"]) == 1 and "missing lines" in found["ambiguities"][0]
