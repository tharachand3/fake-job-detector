from detector.data import REAL_CSV, load_messages, split_real


def test_real_messages_have_a_source_and_both_labels():
    real = load_messages(REAL_CSV)
    assert real["source"].str.startswith("https://").all()
    assert 0.4 < real["label"].mean() < 0.6


def test_no_source_page_is_in_both_dev_and_test():
    dev, test = split_real(load_messages(REAL_CSV))
    assert not set(dev["source"]) & set(test["source"])
    assert test["label"].sum() > 0 and (test["label"] == 0).sum() > 0


def test_private_details_are_masked():
    text = " ".join(load_messages(REAL_CSV)["text"])
    assert "http" not in text and "www." not in text
