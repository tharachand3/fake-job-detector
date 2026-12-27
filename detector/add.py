"""Add a real message you received to data/my_messages.csv.

    python -m detector.add

Phone numbers, emails, UPI IDs and usernames are masked before saving. Names are
not, because a program cannot spot them reliably. Take those out yourself.
"""
import csv
import re
from pathlib import Path

from detector.data import MY_CSV, load_messages
from detector.features import PHONE

# The masks keep what the model needs, such as "this was a gmail.com address".
_MASKS = [
    (r"[\w.+-]+@([\w-]+\.[\w.-]*\w)", r"name@\1"),
    (r"\b[\w.-]+@[a-z]{3,}\b(?!\.\w)", "name@upi"),
    (r"\b(t\.me|telegram\.me)/\w+", r"\1/name"),
    (r"(?<![\w.])@\w+", "@name"),
    (PHONE, "9000000000"),
]


def mask(text: str) -> str:
    for pattern, replacement in _MASKS:
        text = re.sub(pattern, replacement, text)
    return text


def add(text: str, label: str, path: Path = MY_CSV) -> bool:
    """Save one message. Returns False if it is already in the file."""
    if text in set(load_messages(path)["text"]):
        return False
    is_new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new:
            writer.writerow(["text", "label"])
        writer.writerow([text, label])
    return True


def main():
    print("Paste one message. Then type END on its own line and press Enter.\n")
    lines = []
    while (line := input()).strip() != "END":
        lines.append(line)
    text = mask("\n".join(lines).strip())
    if not text:
        raise SystemExit("Nothing pasted, so nothing was saved.")

    print(f"\nThis is what will be saved:\n\n{text}\n")
    answer = input("Is it a scam or real? Type s or r (anything else cancels): ").strip().lower()
    label = {"s": "scam", "r": "real"}.get(answer)
    if label is None:
        raise SystemExit("Cancelled. Nothing was saved.")
    print("Saved." if add(text, label) else "You already added this one.")

    mine = load_messages(MY_CSV)
    print(f"Your messages so far: {mine['label'].sum()} scam, {(mine['label'] == 0).sum()} real.")


if __name__ == "__main__":
    main()
