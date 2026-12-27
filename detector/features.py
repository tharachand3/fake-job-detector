"""Turn a message into numbers: its words (TF-IDF) plus hand-written clues."""
import html
import re

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

# name -> (what the app tells the user, pattern)
_CLUES = {
    "asks_money": (
        "Asks you to pay",
        r"\b(?:refundable\s+)?(?:registration|application|processing|security|training|joining|interview|"
        r"onboarding|certificate|verification|enrol?lment|document(?:ation)?|refundable|laptop|kit)"
        r"\s+(?:fees?|charges?|deposit|amount|cost)\b"
        r"|\b(?:pay|send|deposit|transfer)\s+(?:only\s+|just\s+|us\s+|(?:an?|the)\s+\w+\s+(?:\w+\s+)?of\s+)?"
        r"(?:(?:rs\.?|inr|₹|\$)\s*\d[\d,]*|\d[\d,]*\s*(?:/-|(?:rs|rupees|inr)\b))"
        r"|\brefundable\b",
    ),
    "urgency": (
        "Pushes you to act fast",
        r"\bwithin\s+(?:\d+|one|two|a few)\s*(?:hours?|hrs?|minutes?|mins?)\b|\burgent(?:ly)?\b"
        r"|\b(?:few|limited|last|only \d+)\s+(?:seats?|slots?|spots?|vacanc(?:y|ies))\b"
        r"|\b(?:hurry|act now|act fast|immediately|last chance|offer expires)\b",
    ),
    "free_email": (
        "Uses a free email address, not a company one",
        # The first part means "start at the beginning of the address". Without it, a
        # long word with no @ in it is tried again from each of its letters.
        r"(?<![\w.+-])[\w.+-]+@(?:gmail|yahoo|hotmail|outlook|rediffmail|ymail|proton(?:mail)?)\.\w+",
    ),
    "chat_only": (
        "Moves you to WhatsApp or Telegram",
        r"\b(?:telegram|whats\s?app)\b|\b(?:wa\.me|t\.me)/\S+",
    ),
    "easy_money": (
        "Promises quick or easy money",
        r"\bearn\b[^.\n]{0,40}\b(?:daily|per day|a day|/day|weekly|per hour)\b"
        # "++" and "*+" never give back what they took. With plain "+" and "*", the three
        # gaps in a row can share out a long run of spaces in millions of ways, and one
        # message could keep the server busy for hours.
        r"|(?:rs\.?|inr|₹|\$)\s*+[\d,]++\s*+(?:-|to)?\s*+[\d,]*+\s*+(?:daily|per day|a day|/day)"
        r"|\b(?:easy|quick|guaranteed|extra)\s+(?:money|cash|income|earnings?)\b",
    ),
    "no_interview": (
        "Offers the job without an interview",
        r"\b(?:no|without(?: any)?)\s+interviews?\b|\bdirect(?:ly)?\s+(?:selected|selection|joining|hired)\b"
        r"|\binterview\s+(?:is\s+)?not\s+(?:required|needed)\b",
    ),
    "sensitive_info": (
        "Asks for ID or bank details",
        r"\baadh?aar\b|\bpan\s+card\b|\botp\b|\bcvv\b|\bupi\s+(?:pin|id)\b"
        r"|\bbank\s+(?:account\s+)?(?:details|number|information)\b|\bsocial security number\b",
    ),
    "micro_tasks": (
        "Pays for trivial tasks",
        r"\b(?:lik(?:e|ing)|subscrib(?:e|ing)|rat(?:e|ing)|review(?:ing)?)\b[^.\n]{0,30}"
        r"\b(?:videos?|channels?|hotels?|products?|restaurants?|reels?)\b"
        r"|\b(?:copy[\s-]?paste|form[\s-]?filling|ad posting|simple tasks?)\b",
    ),
    "masked_link": (
        "Hides where its link goes",
        r"\b(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|t\.ly|is\.gd|shorturl\.at)/\S+",
    ),
}
CLUE_NAMES = list(_CLUES)
CLUE_LABELS = {name: label for name, (label, _) in _CLUES.items()}
_PATTERNS = {name: re.compile(p, re.IGNORECASE) for name, (_, p) in _CLUES.items()}
# "We never charge a registration fee" must not count as asking for money, but
# "Do not worry, pay Rs 999" must. So a "no" only counts in the same part of the
# sentence: these words and signs start a new part.
_NEW_PART = re.compile(
    r"[.!?\n]|\b(?:just|only|but)\b"
    r"|,\s*(?=(?:so|please|kindly|the|your|you|pay|send|deposit|transfer)\b)",
    re.IGNORECASE,
)
_NO_BEFORE = re.compile(r"\b(?:no|not|never|without(?!\s+fail\b)|\w+n['’]t)\b", re.IGNORECASE)
_NO_AFTER = re.compile(
    r"\s*(?:[:-]|is|are|will be)?\s*"
    r"(?:nil\b|(?:not|never)\s+(?:required|needed|charged|collected|taken|applicable)\b)",
    re.IGNORECASE,
)
# "We will pay Rs 15,000 per month" is a stipend, not a fee.
_EMPLOYER_PAYS = re.compile(
    r"\b(?:we|company|employer|firm|client)(?:['’]ll|\s+(?:will|shall|can))?\s+(?:pay|send|deposit|transfer)$",
    re.IGNORECASE,
)
_NEARBY = 60  # letters to look at on each side of a match


def _is_harmless(text: str, match: re.Match) -> bool:
    """True when the words around a match say that nobody has to pay or share anything."""
    first_word = re.match(r"\w*", match.group()).group()
    before = text[max(0, match.start() - _NEARBY) : match.start()] + first_word
    after = text[match.end() : match.end() + _NEARBY]
    same_part = _NEW_PART.split(before)[-1]
    return bool(_NO_BEFORE.search(same_part) or _NO_AFTER.match(after) or _EMPLOYER_PAYS.search(before))


def find_clues(text: str) -> dict[str, str]:
    """Return {clue name: the exact words that triggered it}."""
    found = {}
    for name, pattern in _PATTERNS.items():
        for match in pattern.finditer(text):
            if name in ("asks_money", "sensitive_info") and _is_harmless(text, match):
                continue
            found[name] = match.group().strip()
            break
    return found


def clue_matrix(texts) -> np.ndarray:
    """One 0/1 column per clue. One mention tells us as much as five."""
    rows = [find_clues(t) for t in texts]
    return np.array([[float(n in r) for n in CLUE_NAMES] for r in rows]).reshape(-1, len(CLUE_NAMES))


def _clue_names_out(_transformer, _input_names):
    return np.array(CLUE_NAMES, dtype=object)


# Ten digits or more, with spaces or dashes allowed between them. A date with a time
# (05-01-2027 10:30) and a salary range (15000 - 20000) also have that many, so they
# are left out. Indian mobile numbers start with 6 to 9, so 98765-43210 still counts.
_NOT_PHONE = r"(?:\d{1,2}-\d{1,2}-\d{4}|\d{4}-\d{1,2}-\d{1,2}|[1-5]\d{4}\s*-\s*\d{5})\b"
PHONE = rf"(?<![\d-])(?!{_NOT_PHONE})\+?\d(?:[\s-]*\d){{9,}}"


def normalise(text: str) -> str:
    """Kaggle hides contacts as #EMAIL_ab12#; real messages contain real ones. Make them match."""
    text = html.unescape(text)
    text = re.sub(r"#EMAIL_\w+#|(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]+", " emailaddress ", text)
    text = re.sub(r"#URL_\w+#|https?://\S+|www\.\S+", " weblink ", text)
    text = re.sub(rf"#PHONE_\w+#|{PHONE}", " phonenumber ", text)
    return text.lower()


def build_model(use_clues: bool = True, class_weight=None) -> Pipeline:
    parts = [
        (
            "words",
            TfidfVectorizer(
                preprocessor=normalise,
                token_pattern=r"[a-z]{2,}",  # letters only, so it can't memorise ID numbers
                stop_words="english",
                ngram_range=(1, 2),
                min_df=5,
                max_features=30_000,
                sublinear_tf=True,
            ),
            "text",
        )
    ]
    if use_clues:
        parts.append(("clues", FunctionTransformer(clue_matrix, feature_names_out=_clue_names_out), "text"))
    return Pipeline(
        [
            ("features", ColumnTransformer(parts)),
            ("classifier", LogisticRegression(class_weight=class_weight, max_iter=1000)),
        ]
    )
