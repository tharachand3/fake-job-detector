# Decisions

A record of what was wrong, what could be done about it, and why this fix was chosen. The newest round of work is first, and inside a round the entries are in the order the fixes were made. The decisions about the model itself are in the [README](README.md#decisions).

Each entry has the same four parts:

- **What was wrong**, with a message or a step that shows it.
- **Options** that were considered.
- **Chosen**, and why.
- **Checked** with which test.

---

## Round of 27 December 2026: make it better and ready to ship

Eight separate checks (breakage, errors, logic, security, UI, accessibility, speed, tests) read the whole project. Every problem was then repeated by hand, and only the ones that really happened were fixed.

### 1. A "no" about something else hid a demand for money

**What was wrong.** The app must not warn about "We never charge a registration fee", so it skipped a fee when it saw *no*, *not* or *never* up to 40 letters before it. But scams also say no: "**Do not** worry, the security deposit of Rs 2500 will be returned." The clue was skipped, the score fell from 68 to 11, and the page put a tick beside "Asks you to pay". The opposite also happened. "We don’t charge any registration fee" was flagged, because phones type a curly ’ and the rule knew only the straight one.

Two more mistakes were in the same clue. "We will **pay Rs 15,000** per month as stipend" scored 97, though here the company pays the student. And "pay 2500 rs" and "pay 2500/-", the way many Indians write an amount, were missed.

**Options.**

1. Remove the "no" rule. Simple, but then every honest "no fee" notice gets a warning.
2. Use a language model or a grammar library to understand the sentence. Better at language, but slow, heavy for a free server, and it cannot show its reason as simply.
3. Keep the rule, but make a "no" count only inside its own part of the sentence.

**Chosen: 3.** Words like *just*, *only* and *but*, and a comma followed by *pay*, *the* or *please*, start a new part. A "no" before them does not reach the words after them. The rule also looks at what comes after ("fee: Nil", "fee is not charged") and at who pays ("we will pay").

**Did the model need training again?** No. The clue is also an input to the model, so this had to be measured. The new rules change 5 of 14,304 training postings, 1 of 79 Indian development messages and none of the 3,576 test postings. The saved model stays, and the test numbers in the README stay true.

**Checked.** 14 new sentences in `tests/test_features.py`, both kinds: must match and must not match.

