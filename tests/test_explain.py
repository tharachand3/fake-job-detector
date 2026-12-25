import pytest

from detector.data import SYNTHETIC_CSV, load_messages
from detector.explain import explain, find_in_message


def test_every_quote_is_word_for_word_in_the_message():
    for text in load_messages(SYNTHETIC_CSV)["text"]:
        result = explain(text)
        for sign in result["reasons"] + result["also_spotted"]:
            assert sign["quote"] is None or sign["quote"] in text


@pytest.mark.parametrize(
    "feature,quote",
    [
        ("using link", "using the link"),  # the model skips words like "the"
        ("kindly", "Kindly"),
        ("entry job", None),  # both words are there, but not in this order
    ],
)
def test_quote_is_what_the_sender_wrote(feature, quote):
    assert find_in_message(feature, "Apply using the link. Kindly reply for this job in data entry.") == quote
