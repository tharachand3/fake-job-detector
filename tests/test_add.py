import pandas as pd
import pytest

from detector.add import add, mask
from detector.data import load_messages
from detector.features import find_clues


@pytest.mark.parametrize(
    "before,after",
    [
        ("Mail priya.hr@gmail.com", "Mail name@gmail.com"),
        ("Call +91 98765 43210 now", "Call 9000000000 now"),
        ("Pay to rahul@okaxis", "Pay to name@upi"),
        ("Message wa.me/919876543210", "Message wa.me/9000000000"),
        ("Join t.me/rahul_jobs or @rahul_hr", "Join t.me/name or @name"),
        ("Aadhaar 1234 5678 9012", "Aadhaar 9000000000"),
        ("Pay to RAHUL@YBL", "Pay to name@upi"),
        ("PAN abcde1234f", "PAN ABCDE1234F"),
        ("Join https://t.me/+AbC-12 or chat.whatsapp.com/XyZ", "Join https://t.me/name or chat.whatsapp.com/name"),
        ("See linkedin.com/in/rahul-k-12", "See linkedin.com/in/name"),
        ("Pay Rs 1,499 within 24 hours", "Pay Rs 1,499 within 24 hours"),
        ("Interview on 05-01-2027 10:30 am", "Interview on 05-01-2027 10:30 am"),
        ("Stipend Rs 15000 - 20000 per month", "Stipend Rs 15000 - 20000 per month"),
    ],
)
def test_private_details_are_masked(before, after):
    assert mask(before) == after


def test_masking_keeps_the_clues():
    text = "Pay Rs 999. Mail priya@gmail.com or wa.me/919876543210"
    assert find_clues(mask(text)).keys() == find_clues(text).keys()


def test_messages_are_added_once(tmp_path):
    path = tmp_path / "mine.csv"
    assert add('Pay Rs 499,\n"today"', "scam", path)
    assert add("Interview on Monday at ₹0 cost", "real", path)
    assert not add("Interview on Monday  at ₹0 cost\n", "real", path)  # the same words, other spaces
    assert pd.read_csv(path)["text"].tolist() == ['Pay Rs 499,\n"today"', "Interview on Monday at ₹0 cost"]
    assert load_messages(path)["label"].tolist() == [1, 0]


def test_a_missing_last_line_break_does_not_join_two_messages(tmp_path):
    path = tmp_path / "mine.csv"
    path.write_text("text,label\nPay Rs 499,scam", encoding="utf-8")
    assert add("Interview on Monday", "real", path)
    assert load_messages(path)["text"].tolist() == ["Pay Rs 499", "Interview on Monday"]
