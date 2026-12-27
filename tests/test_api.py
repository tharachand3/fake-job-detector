import json

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)
SCAM = (
    "Congratulations! You are directly selected for the internship, no interview. Pay the registration "
    "fee of Rs 999 within 24 hours to block your seat. Contact HR on Telegram."
)
REAL = (
    "Thank you for applying for the Backend Engineer Intern role. We would like to schedule a technical "
    "interview with our engineering team on Thursday at our Hyderabad office. Please review the job "
    "description and share your availability."
)


def check(text):
    return client.post("/api/check", json={"text": text})


def test_obvious_scam_is_flagged_with_three_reasons():
    body = check(SCAM).json()
    assert body["level"] == "danger"
    assert len(body["reasons"]) == 3
    assert all(r["push"] > 0 for r in body["reasons"])


def test_every_clue_in_the_message_is_shown_somewhere():
    body = check(SCAM).json()
    titles = {r["title"] for r in body["reasons"] + body["also_spotted"]}
    assert {"Asks you to pay", "Offers the job without an interview", "Moves you to WhatsApp or Telegram"} <= titles


def test_clues_are_either_found_or_listed_as_not_found():
    not_found = check(SCAM).json()["not_found"]
    assert "Asks you to pay" not in not_found
    assert "Hides where its link goes" in not_found


def test_a_warning_sign_is_never_a_reason_to_trust_a_message():
    # The model gives a Gmail address a small minus, so it once came up as good news.
    body = check(
        "Dear Candidate, you are shortlisted for the Infosys internship. Interview on Thursday at 4 pm. "
        "Send your resume to hr.infosys2026@gmail.com"
    ).json()
    assert body["level"] == "low"
    assert "Uses a free email address, not a company one" in {s["title"] for s in body["also_spotted"]}
    assert all(r["kind"] == "word" for r in body["reasons"])


def test_real_interview_mail_scores_below_scam():
    body = check(REAL).json()
    assert body["level"] == "low"
    assert body["score"] < check(SCAM).json()["score"]


@pytest.mark.parametrize("text", ["", "too short", "x" * 20_001, "1234567890 1234567890 !!!! ????"])
def test_unusable_text_is_rejected(text):
    assert check(text).status_code == 422


def test_the_longest_message_is_accepted_however_it_is_written():
    text = "Interview on Monday at our office. " + "😀" * 19_900
    assert client.post("/api/check", content=json.dumps({"text": text}), headers={"Content-Type": "application/json"}).status_code == 200


def test_a_huge_request_is_refused_before_it_fills_the_memory():
    def pieces():  # sent bit by bit, so the server cannot see the size beforehand
        yield b'{"text": "'
        for _ in range(300):
            yield b"a" * 10_000

    response = client.post("/api/check", content=pieces(), headers={"Content-Type": "application/json"})
    assert response.status_code == 413
