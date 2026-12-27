import time

import pytest

from detector.features import find_clues, normalise

SHOULD_MATCH = [
    ("asks_money", "Pay a refundable registration fee of Rs 999 to confirm"),
    ("asks_money", "Send ₹1,500 for your training kit"),
    # A "no" about something else must not hide the demand for money.
    ("asks_money", "Do not worry, the security deposit of Rs 2500 will be returned"),
    ("asks_money", "No need to visit the office, just pay Rs 2500 for the laptop"),
    ("asks_money", "Don't delay, pay the training fee today"),
    ("asks_money", "No interview, pay registration fee of Rs 999"),
    ("asks_money", "Without fail pay Rs 999"),
    # The ways Indians write an amount.
    ("asks_money", "Please pay 2500 rs for the laptop"),
    ("asks_money", "Please pay 2500/- for the laptop"),
    ("asks_money", "Pay the total amount of Rs 2500"),
    ("urgency", "Reply within 24 hours or the seat is gone"),
    ("free_email", "Write to hr.team@gmail.com"),
    ("chat_only", "Contact HR on Telegram @hiring_desk"),
    ("chat_only", "Message us at wa.me/910000000000"),
    ("easy_money", "Earn Rs 5000 daily from home"),
    ("no_interview", "You are directly selected, no interview needed"),
    ("sensitive_info", "Share your Aadhaar and bank details"),
    ("micro_tasks", "Just like YouTube videos and get paid"),
    ("masked_link", "Apply at bit.ly/3xyz"),
]
SHOULD_NOT_MATCH = [
    ("asks_money", "We never charge a registration fee at any stage"),
    ("asks_money", "There is no application fee."),
    ("asks_money", "You will manage client payments and fee schedules"),
    ("asks_money", "We don’t charge any registration fee"),  # the curly ’ that phones type
    ("asks_money", "We do not charge any application, processing or registration fee."),
    ("asks_money", "Registration fee is not charged at any stage"),
    ("asks_money", "Registration fee: Nil"),
    # Here the company pays the student.
    ("asks_money", "We will pay Rs 15,000 per month as stipend"),
    ("asks_money", "The company will pay Rs 15,000 per month"),
    ("free_email", "Write to careers@acme.example"),
    ("no_interview", "The interview is on Monday"),
    ("sensitive_info", "Experience with bank reconciliation"),
    ("easy_money", "Stipend: Rs 20,000 per month"),
]


@pytest.mark.parametrize("clue,text", SHOULD_MATCH)
def test_clue_found(clue, text):
    assert clue in find_clues(text)


@pytest.mark.parametrize("clue,text", SHOULD_NOT_MATCH)
def test_clue_not_found(clue, text):
    assert clue not in find_clues(text)


def test_negated_mention_does_not_hide_a_real_one():
    text = "There is no interview fee. Pay the registration fee of Rs 500 today."
    assert "asks_money" in find_clues(text)


def test_kaggle_placeholders_and_real_contacts_normalise_alike():
    assert normalise("mail #EMAIL_0a1b#").split() == normalise("mail a.b@c.com").split()
    assert normalise("see #URL_0a1b#").split() == normalise("see https://x.io/a").split()


@pytest.mark.parametrize("number", ["98765 43210", "98765-43210", "+91 98765 43210", "040-23456789", "1800 425 0000"])
def test_phone_numbers_become_one_word(number):
    assert "phonenumber" in normalise(f"Call {number} today")


@pytest.mark.parametrize("number", ["05-01-2027", "05-01-2027 10:30", "2027-01-05", "15000 - 20000", "15000-20000"])
def test_dates_and_salary_ranges_are_not_phone_numbers(number):
    assert "phonenumber" not in normalise(f"Interview or salary: {number}")


def test_quote_keeps_the_whole_amount():
    assert find_clues("Pay Rs 1,499 today")["asks_money"] == "Pay Rs 1,499"


def test_quote_keeps_the_whole_phrase():
    assert find_clues("pay a refundable registration fee")["asks_money"] == "refundable registration fee"


@pytest.mark.parametrize("text", ["Salary Rs 500" + " " * 19_000 + "x", "Rs 1" + "\n" * 19_000, "1" * 20_000, "a." * 10_000, "www." * 5_000])
def test_a_strange_message_cannot_keep_the_server_busy(text):
    # The worst of these once needed hours. The limit is loose, so a slow laptop passes too.
    start = time.perf_counter()
    find_clues(text)
    normalise(text)
    assert time.perf_counter() - start < 1
