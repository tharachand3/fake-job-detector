"""Add a real message you received to data/my_messages.csv.

    python -m detector.add

Phone numbers, emails, UPI IDs, PAN numbers and usernames are masked before saving.
Names and account numbers are not, because a program cannot spot them reliably.
Take those out yourself: the file is in a public repository.
"""
import csv
import re
from pathlib import Path

from detector.data import MY_CSV, load_messages
from detector.features import PHONE

# The masks keep what the model needs, such as "this was a gmail.com address".
_MASKS = [
    (r"[\w.+-]+@([\w-]+\.[\w.-]*\w)", r"name@\1"),
    (r"(?i)\b[\w.-]+@[a-z]{3,}\b(?!\.\w)", "name@upi"),
    (r"(?i)\b(t\.me|telegram\.me|chat\.whatsapp\.com|instagram\.com|linkedin\.com/in)/[\w.+-]+", r"\1/name"),
    (r"(?i)\b[a-z]{5}\d{4}[a-z]\b", "ABCDE1234F"),  # a PAN number
    (r"(?<![\w.])@\w+", "@name"),
    (PHONE, "9000000000"),
]


def mask(text: str) -> str:
    for pattern, replacement in _MASKS:
        text = re.sub(pattern, replacement, text)
    return text


def add(text: str, label: str, path: Path = MY_CSV) -> bool:
    """Save one message. Returns False if it is already in the file."""
    if " ".join(text.split()) in {" ".join(old.split()) for old in load_messages(path)["text"]}:
        return False
    is_new = not path.exists()
    # Someone may have edited the file by hand and left out the last line break.
    glue = not is_new and not path.read_bytes().endswith(b"\n")
    with path.open("a", newline="", encoding="utf-8") as file:
        if glue:
            file.write("\n")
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
    print("The file is public. If you see a name, an account number or a landline above, cancel and take it out.")
    answer = input("Is it a scam or real? Type s or r (anything else cancels): ").strip().lower()
    label = {"s": "scam", "r": "real"}.get(answer)
    if label is None:
        raise SystemExit("Cancelled. Nothing was saved.")
    print("Saved." if add(text, label) else "You already added this one.")

    mine = load_messages(MY_CSV)
    print(f"Your messages so far: {mine['label'].sum()} scam, {(mine['label'] == 0).sum()} real.")


if __name__ == "__main__":
    main()
