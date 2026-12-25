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
    assert body["level"] in ("caution", "danger")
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


def test_real_interview_mail_scores_below_scam():
    body = check(REAL).json()
    assert body["level"] == "low"
    assert body["score"] < check(SCAM).json()["score"]


@pytest.mark.parametrize("text", ["", "too short", "x" * 20_001, "1234567890 1234567890 !!!! ????"])
def test_unusable_text_is_rejected(text):
    assert check(text).status_code == 422
