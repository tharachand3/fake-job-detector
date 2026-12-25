import pytest

from detector.data import SYNTHETIC_CSV, load_messages


@pytest.mark.parametrize("word", ["rs", "kindly", "joining", "candidate", "selected"])
def test_neutral_words_are_on_both_sides(word):
    """The model once learnt that "Kindly" and "Rs" mean scam, because almost only
    the made-up scams used them. Genuine Indian offices use both all the time."""
    messages = load_messages(SYNTHETIC_CSV)
    if messages.empty:
        pytest.skip("the synthetic messages were removed")
    has_word = messages["text"].str.contains(rf"\b{word}\b", case=False)
    in_scams, in_real = has_word[messages["label"] == 1].sum(), has_word[messages["label"] == 0].sum()
    assert in_real >= in_scams / 2
