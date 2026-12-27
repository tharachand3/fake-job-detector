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

**The list, worst first.** The number is the entry below.

| | Problem | Who it hurt |
|---|---|---|
| 17 | One short message could freeze the whole site | Every visitor |
| 18 | A huge request could fill the server's memory | Every visitor |
| 1 | A "no" about something else hid a demand for money | A student gets a green stamp on a fee scam |
| 4 | Hindi, Telugu and mixed messages looked safe | The same |
| 3 | A Gmail address was shown as good news | The same |
| 9 | Translate could blank the page | Students who use Chrome in their own language |
| 6, 19 | An update could leave the installed app blank | Users of the installed app |
| 2 | Dates and salary ranges were read as phone numbers | Genuine offers called a scam |
| 8 | A screen reader went silent after Check | Blind students |
| 10 | The button strip covered the message box | First visitors on small phones |
| 7 | "You’re offline" came up when back online | Anyone on weak data |
| 5 | "Warn a friend" sent broken English | The student's name is on it |
| 13 | A shared message could reach the server log | The student's privacy |
| 14 | Private details got past the mask | People named in added messages |
| 12 | Each check wasted processor time | Everyone, a little |
| 15, 16 | Tests and README did not match the project | Whoever has to trust or explain it |
| 11 | Focus ring, locked rotation, button row | Keyboard, wheelchair and laptop users |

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

### 2. Dates and salary ranges were read as phone numbers

**What was wrong.** "Your interview is scheduled on 05-01-2027" scored 81 ("This looks like a scam") and gave the reason "Includes a phone number". With slashes, 05/01/2027, the same mail scored 69. The pattern took any run of ten or more digits, spaces and dashes, and 05-01-2027 is ten characters long. "Rs 15000-20000" had the same fate, and `python -m detector.add` replaced both with 9000000000 before saving.

**Options.**

1. Count digits, not characters. This fixes a plain date (8 digits), but not a date with a time or a range such as 15000-20000 (10 digits).
2. Add a phone number library. Exact, but it is a new package for one line of work.
3. Count digits, and leave out what starts like a date or like a salary range.

**Chosen: 3.** Indian mobile numbers start with 6, 7, 8 or 9, so 98765-43210 is still a number and 15000-20000 is not. Both files now use the same pattern, `PHONE` in `detector/features.py`, so they cannot drift apart. A range such as 60000-80000 is still read as a number. That one cannot be told apart by its digits alone.

**Did the model need training again?** No. On the 3,576 test postings the saved model gives the same counts before and after: 147 caught with 79 false alarms at "be careful", and 101 with 10 at "looks like a scam".

**Checked.** 12 new cases in `tests/test_features.py` and `tests/test_add.py`.

### 3. A Gmail address was shown as good news

**What was wrong.** A message from "hr.infosys2026@gmail.com" got the green stamp, and under it the page said "Words that lowered the score: hr.infosys2026@gmail.com". The warning "Uses a free email address, not a company one" was nowhere. The reason is in the training data: the American dataset hides every email address, so the model saw only a handful of Gmail addresses and learnt a small minus for them (-1.26).

**Options.**

1. Drop the clue from the model. It needs new training, and the page would no longer point the address out.
2. Force the weight to be zero or more. It also needs new training, and it means the model is no longer plain logistic regression.
3. Leave the score alone and fix what the page says: on a green result, a warning sign is never listed as a reason to trust the message.

**Chosen: 3.** The fault that could hurt a student was the wrong words on the page, and this fixes it in one line without touching the numbers. The minus itself is still there. The honest cure is more Indian messages with Gmail addresses, both real and fake.

**Checked.** A new test in `tests/test_api.py` sends that message and looks for the warning.

### 4. Messages in Hindi, Telugu or mixed language looked safe

**What was wrong.** "Interview Thursday को 4 pm है। ₹1500 रजिस्ट्रेशन शुल्क आज ही जमा करें।" asks for ₹1500. The model knows only English words, so it saw "interview" and "Thursday", scored it 3 and showed a tick beside "Asks you to pay". Nothing on the page said that it reads English only. A message fully in Hindi got "Paste the whole message", though the student had done that. So did a message over 20,000 characters, which needed the opposite advice.

**Options.**

1. Teach the model Hindi and Telugu. The right answer in the long run, but it needs hundreds of labelled messages in each language.
2. Send the message to a translation service first. It is a new feature, it costs money, and a private message would leave the app.
3. Say plainly what the checker could not read.

**Chosen: 3.** A tool that says "I could not read this" is safer than one that guesses. The page now says that it reads English only. When a green result has words in another script, it shows "Not fully checked" in place of the ticks. Too long and not English have their own messages.

**Still open.** Hinglish in English letters ("1500 rupaye jama karein") cannot be spotted by its letters, so only the line on the first page covers it.

**Checked.** New tests in `web/src/verdicts.test.js` and `web/src/checkMessage.test.js`.

### 5. "Warn a friend" sent broken English

**What was wrong.** Many results are explained by single words, and each of those has the title "Common in scam posts". So the text for a friend read: "It common in scam posts, common in scam posts and common in scam posts." The heading on the page, "What gave it away", also promised a trick when there was none. The old test used only hand-written clues, so it passed.

**Options.**

1. Reword the title to fit both places. "Uses words common in scam posts" three times over is still poor.
2. Send only the tricks (the hand-written clues), and leave the sentence out when there are none.

**Chosen: 2.** A friend can act on "asks you to pay", not on "uses the word kindly". When only words raised the score, the heading now says so, which also helps a genuine applicant see that no trick was found.

**Checked.** The test now has a word-only result, which is the case that broke.

### 6. After an update, the installed app could open to a blank page

**What was wrong.** The app keeps its files on the phone in a set, one set for each version. On every opening, the old version also fetched the newest page and put it into its **own old set**. The new page asks for new script files, and those arrive only when the new version finishes installing. If the network dropped in between, the next opening had a new page with no script: a white screen. The same code answered every address with the app, so `/docs` (the API documentation) never opened again after one visit.

**Options.**

1. Ask the network first and use the saved copy only when offline. Always fresh, but then the app waits a minute whenever the free server is asleep.
2. Keep "saved copy first", and stop changing a set after it is made. The page and its scripts then always come from the same version.

**Chosen: 2.** It is less code than before. A new version still arrives by itself, because the browser compares `sw.js` on every visit and installs the whole new set or nothing. The version number now also changes when only `index.html` changes. And only `/` is answered from the phone.

**The price.** The first opening after a release still shows the old version, and the next one shows the new. That was so before too.

**Checked.** `web/src/serviceWorker.test.js` runs the real file with a pretend phone. The "new release" test fails on the old code.

**Correction, the same day.** This fix was not enough. The check on the live app after the release found one more cause, see entry 19.

### 7. "You’re offline" came up just when the phone was back online

**What was wrong.** Press Check while offline, and nothing seemed to happen, because the error was hidden behind the notice that said the same. Then the connection came back, the notice went away, and the hidden red error appeared: "You’re offline." In the same way, "The checker isn’t answering" stayed for good after three bad minutes, because the page stopped asking the server.

**Options.**

1. Clear the error with a timer. It hides the symptom and can be early or late.
2. Show the message only while its cause is true, and keep asking the server.

**Chosen: 2.** The condition was the wrong way round, so the fix is one sign (`===` to `!==`), and the notice steps aside while the error is on screen. When the server looks down, the page now asks again every 30 seconds instead of never.

**Checked.** In a real browser: offline, press Check, back online. And with a fast clock: server down for four minutes, then back.

### 8. A screen reader went silent after pressing Check

**What was wrong.** Pressing Check removes the form, and the pressed button with it. Focus then had nowhere to go, so a blind student heard nothing: for a second when the server is awake, and for up to a minute and a half when it is asleep. The line that explains the wait was also below the whole message, so with a long message nobody saw it.

**Options.**

1. Add a hidden live region that announces each step. It works, but the same words would then live in two places.
2. Move focus to the heading, which already says the right thing: "Reading the message", then the verdict.

**Chosen: 2.** One detail matters: focusing the same element twice says nothing. So the verdict is a new heading (React's `key`), not the old one with new words. The line about waiting now sits right under the heading. The example buttons also vanish when pressed, so they hand focus to the Check button.

**Checked.** In a real browser, reading which element has focus at each step. Not yet tried with TalkBack on a phone.

### 9. Chrome's Translate could blank the whole page

**What was wrong.** Many students keep Chrome in Hindi or Telugu. Translate swaps the words on the page for its own, without telling React. When the verdict came, React tried to remove a piece of text that was no longer there, stopped with an error, and the page went white. The verdict was lost.

**Options.**

1. Catch the error and show "something went wrong". The page survives, but the verdict is still lost.
2. Tell Translate to leave the pasted message alone.

**Chosen: 2.** The coloured marks only fit the original words, so translating that part was never useful. Headings and advice can still be translated. The number after each mark is now also read as "sign 1". Before, "Rs 1,500" with mark 1 was read and copied as "1,5001".

**Checked.** In a real browser, swapping the words the way Translate does. The old page went blank with a `removeChild` error, and the new one shows the verdict. Not yet tried with Translate itself on a phone.

### 10. The sticky button strip covered the box it belongs to

**What was wrong.** On a phone 360 px wide and 640 px tall, the strip with the Check button sat on top of the Paste button. While the free server woke up, the strip also held the notice, grew to 260 px and hid the whole message box, just when the notice said "Paste your message meanwhile". On a zoomed page it could cover the full screen.

**Options.**

1. Make the headline or the notice smaller. It only moves the problem to the next phone size.
2. Never stick. Then a long message pushes the button far down, which is why it sticks at all.
3. Stick only when it helps: when there is text to check, and the screen is tall enough.

**Chosen: 3.** One CSS rule asks whether the box is still showing its placeholder (`:has(textarea:placeholder-shown)`), and one asks for the screen height.

**Checked.** Pictures at 360 x 640, before and after, with the server awake and asleep.

### 11. Three small fixes to reach everyone

| What was wrong | Fix | Why |
|---|---|---|
| The keyboard focus ring was violet on the dark "Already paid?" band: contrast 2.08 to 1, where 3 to 1 is the minimum. It hid the focus on "Call 1930". | A light ring in that band, 15.8 to 1. | These are the two links someone needs in an emergency. |
| The installed app was locked upright. | Removed the `orientation` line from the manifest. | Nothing on the page needs it, and some people have their phone fixed sideways. |
| On a laptop window about 1000 px wide, the three buttons under a result ran past the edge, and "Check another" broke into two lines. | The row wraps when it is short of space. | One line of CSS, and no new breakpoint. |

### 12. Each check used about 65 times more processor time than it needed

**What was wrong.** A profile of 20 checks showed two wastes. First, 92% of the time went into building the list of 30,000 word names, again for every message, though it never changes. Second, the maths library started a thread for each processor it could see and kept them all busy waiting. On the free server, which has a fraction of one processor, both are felt.

| | Processor time per check | Processor time to start |
|---|---|---|
| Before | about 118 ms | 1.6 s |
| One maths thread | 29 ms | 1.0 s |
| One maths thread, and the names kept | 1.8 ms | 1.0 s |

**Options.**

1. Pay for a bigger server. It hides the waste.
2. Keep the names after the first time (`lru_cache`), and allow one maths thread.
3. Replace pandas and scikit-learn on the server with hand-written code. Faster to start, but there would then be two versions of the same maths to keep equal.

**Chosen: 2.** Three lines, and the scores do not change. "Measure first" is the lesson here: reading the code, the model's own maths looks like the slow part, and it is not.

**Checked.** All tests, and the timing above (a 4-core machine, two or three runs of each).

### 13. "Nothing is saved" was not always true

**What was wrong.** When a message is shared from WhatsApp, it travels in the address (`/?text=...`). Normally the phone answers that address itself. But when the saved copy is missing, for example after clearing the browser's data, the address goes to the server, and the server wrote every address into its log, message included. The page promises "Checked, then forgotten. Nothing is saved."

**Options.**

1. Share with POST, so the message is not in the address. Cleaner, but then the server must also handle that form when no saved copy exists.
2. Switch the server's access log off.

**Chosen: 2.** One word in the Dockerfile keeps the promise. Errors are still logged. The hosting company may keep its own log of addresses, which the app cannot control, so option 1 is the next step if this app grows.

**Checked.** With the setting, opening `/?text=...` on a local server leaves no line in the log.

### 14. Private details got past the mask when adding a message

**What was wrong.** `python -m detector.add` saves messages in `data/my_messages.csv`, and that file is public on GitHub. It hides phone numbers and emails, but it let through UPI IDs in capitals (RAHUL@YBL), PAN numbers, WhatsApp and Telegram invite links, and Instagram and LinkedIn profiles. The file is still empty, so nothing has leaked. It also saved a message twice if only the spaces were different, and it could join two messages into one if the file had no last line break.

**Options.**

1. Keep the file out of Git. Safe, but then the messages do not travel with the project, and training on another laptop gives a different model.
2. Mask more, and say clearly what a program cannot mask.

**Chosen: 2.** The new masks cover what has a fixed shape. Names and account numbers have none, so the program now shows a warning before it saves.

**Checked.** 5 new tests in `tests/test_add.py`.

### 15. The tests stayed green when the app was broken

**What was wrong.** Three things were broken on purpose in a scratch copy: the part that serves the page, the cache headers, and the order of the levels (so that "This looks like a scam" could never appear). All 62 Python tests still passed. The test for an obvious scam accepted "be careful" as well, and the cache test called the function directly without asking the app.

**Options.**

1. Aim for a coverage number. A line can be run by a test and still not be checked by it.
2. Break the code on purpose, and add a test wherever nothing fails. This is called mutation testing, done by hand.

**Chosen: 2.** The new tests ask the real app for the real built page, check a score exactly on each line, and check that the saved model, the pinned scikit-learn and the report belong together. Each of the breaks now fails at least one test.

**Still open.** Nothing runs the tests by itself on a push. A GitHub Actions file would do it, but it is a new part of the project, so it is left as a choice.

### 16. The README did not match the project

**What was wrong.**

- The reason for keeping the hand-written clues was a number (a gain of 0.170) from before the real messages were added. With today's model the gain is 0.095 on synthetic messages and nothing on the 79 real ones.
- The picture of the home page showed an older result (147 fake ads), and both picture descriptions were of an older design.
- The commands had comments after them. In the Windows Command Prompt, `#` does not start a comment, so `uvicorn api.main:app  # http://...` stopped with an error.
- The Chrome extension opened 127.0.0.1, though the app is live.
- "Dear" had become a new shortcut word, and the README said that this kind of problem was solved.

**Options.**

1. Remove the weak numbers. The page looks better, and the first good interview question breaks it.
2. Say what the reports say, also where it is not flattering.

**Chosen: 2.** Every number was compared with `reports/`, and the ones that did not match were corrected or dated. The notebook was run again with the current model.

**Still open.**

- "Dear student, your interview is on Thursday at 10 am. Please bring your resume." scores 61. This needs more genuine messages and a new training, not a special rule.
- The cross-validation tables in `reports/` were made before entries 1 and 2. The saved model gives the same test counts with the new rules, but training again would move those tables a little.

### 17. One short message could freeze the whole site

**What was wrong.** The clue "Promises quick or easy money" looks for things like "Rs 500 - 1,000 daily". Its pattern had three places in a row where spaces were allowed. When a message had an amount, then a long gap, and no "daily" after it, the computer tried every way of sharing the gap between the three places. Twice the gap meant eight times the work: 200 spaces took 0.02 seconds, 1,200 took 4.8, and the allowed 20,000 letters would have taken hours. Python cannot do anything else during a pattern search, so every other visitor waited too. Anyone could have done it on purpose, without a login. This is called ReDoS, a denial of service through a regular expression.

**Options.**

1. Shorten long gaps before checking. Easy, but the quotes shown to the student must match the original message letter for letter.
2. Run each check with a time limit in a separate process. Safe against every slow pattern, but heavy on a small server.
3. Tell the pattern never to give back what it took (`++` and `*+`, new in Python 3.11).

**Chosen: 3.** It removes the cause, and it finds exactly the same things: no difference on all 18,079 messages in the data and on 120,000 random ones, so the model needs no new training. 20,000 letters now take under 0.03 seconds. A weaker form of the same fault was in the two email patterns, where a long word with no @ was tried again from each of its letters. Those now start only at the beginning of a word.

**Checked.** `tests/test_features.py` sends five strange messages with a time limit. A search over 456 hostile messages found nothing slower than 0.03 seconds.

### 18. A huge request could fill the server's memory

**What was wrong.** A message may have 20,000 letters, but that rule was only checked after the whole request had been read into memory. A request of 15 MB took the server from 180 MB to 585 MB, and the free server has 512 MB. It would have been stopped and started again, as often as someone liked.

**Options.**

1. Trust the `Content-Length` header. Simple, but a sender can leave it out, and then either everything or nothing is refused.
2. Count while reading, and stop at the limit.

**Chosen: 2.** The limit is 241,000 bytes, the most that 20,000 letters can need, so no real message is refused. The memory stays at 182 MB with a request of any size.

**Checked.** Two tests in `tests/test_api.py`: the longest allowed message passes, and a huge one sent in small pieces gets the answer 413.

**Why these two entries came last.** The code is public and the old version was live. Writing "this message freezes the site" in public before the fix is live helps an attacker more than anyone else. So the fix goes live first and the explanation is published with it. This is called responsible disclosure.

### 19. The saved scripts were on the phone, but the browser never found them

**How it was found.** After the release, the live app was opened in a browser that had the old version. The first visit was blank for 12 seconds. The second was fine. All tests had passed.

**What was wrong.** The page asks for its script with a header called `Origin`. The server answers with `Vary: Origin`, which means "my answer can be different for another Origin". So the browser refused the saved copy, because it had been saved without that header, and asked the server instead. Nobody noticed, because the browser's ordinary cache usually had the script as well. When that cache is empty, or on a reload just after a release, the old script is nowhere, and the page stays white.

There was a second way to a white page. For some seconds during a release, the old server still answers. A phone could then save the old page with the new scripts, and keep that mix until the next release.

**Options.**

1. Remove the `Vary` header on the server. It is correct when the page is hosted on another address, so removing it could break that.
2. Tell the search to ignore it (`ignoreVary`). Safe here, because built files have a hash in their name: the same name always means the same content.

**Chosen: 2**, for the first cause. For the second, the app now checks that the saved page asks only for files it has saved. If not, it saves nothing and tries again on the next visit.

**Why the tests missed it.** The pretend phone in the test was simpler than a real one: it knew nothing about `Vary`. A test can only find what its stand-in can do wrong. The pretend phone now behaves like a browser here, and two tests fail on the earlier code.

**Checked.** In a real browser: a release with the tab open, a release where half the answers come from the old server, and offline with an emptied cache. The earlier code goes white in all three, and the new code in none.

### Left open on purpose

These were found and not changed, because each is a choice for the owner or needs something that is not there yet.

- **"Do not pay" comes after the message on a phone.** With a long message it is below the first screen. Moving it above the stamped sheet changes the design.
- **The Back button leaves the site from a result**, and a reload loses the message. Fixing it means keeping the message in the browser's history, which has to fit the promise that nothing is saved.
- **The first visit after a quiet spell takes about a minute.** The page and the checker share one free server that sleeps. Hosting the page separately would open it at once.
- **Nothing runs the tests on a push.** GitHub Actions would.
- **More genuine messages are needed**, above all short ones that begin with "Dear", and then a new training.
- **Not tried on a real phone yet:** TalkBack, Translate and the installed app. They were checked in a browser on a computer.
