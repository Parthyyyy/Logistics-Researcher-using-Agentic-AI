import pytest

from app import create_app


@pytest.fixture
def calls():
    return []


@pytest.fixture
def client(tmp_path, calls):
    def research(topic):
        calls.append(("research", topic))
        if topic == "fail":
            raise RuntimeError("no model at http://internal:11434")
        return f"Report on {topic}"

    def answer(report, question):
        calls.append(("answer", report, question))
        return "Forty."

    (tmp_path / "secret.txt").write_text("private")
    return create_app(tmp_path / "reports", research, answer).test_client()


def ask(client, text):
    return client.post("/messages", json={"text": text})


def test_first_message_makes_a_report_and_the_next_is_about_it(client, calls):
    first = ask(client, "Port delays: 2026?")
    assert first.json == {"text": "Report on Port delays: 2026?", "kind": "report"}
    (name,) = client.get("/reports").json
    assert name.endswith("_Port delays 2026.md")
    assert ask(client, "How many?").json == {"text": "Forty.", "kind": "answer"}
    assert calls[1][0] == "answer" and "Report on Port delays" in calls[1][1]


def test_new_chat_starts_new_research(client, calls):
    ask(client, "one")
    client.post("/chats")
    assert ask(client, "two").json["kind"] == "report"


def test_old_report_can_be_opened_and_asked_about(client, calls):
    ask(client, "one")
    client.post("/chats")
    name = client.get("/reports").json[0]
    assert "Report on one" in client.get(f"/reports/{name}").json["content"]
    assert ask(client, "more?").json["kind"] == "answer"


@pytest.mark.parametrize("name", ["../secret.txt", "..%2Fsecret.txt", "..%5Csecret.txt", "missing.md"])
def test_only_reports_can_be_opened(client, name):
    assert client.get(f"/reports/{name}").status_code == 404


@pytest.mark.parametrize("text", ["", "   ", "x" * 501])
def test_empty_and_very_long_messages_are_refused(client, calls, text):
    assert ask(client, text).status_code == 400
    assert not calls


def test_failure_gives_a_clear_message_without_details(client):
    reply = ask(client, "fail")
    assert reply.status_code == 502
    assert "Ollama" in reply.json["error"] and "internal" not in reply.json["error"]
    assert client.get("/reports").json == []


def test_page_and_health(client):
    assert b"Logistics research crew" in client.get("/").data
    assert client.get("/health").json == {"status": "ok"}
