# Fake job offer detector

Paste a job mail or WhatsApp message. The app scores how closely it resembles known scams and highlights the warning signs.

![The home page: the headline "Before you pay, paste it here" beside a box for the message, with Paste, Fake example and Real example buttons](docs/home.jpg)

![A fake internship message with a red "Likely scam" stamp on it. Four tricks are marked in the text and listed beside it](docs/scam.jpg)

**Live:** https://fake-job-detector-4hqk.onrender.com (free plan: the first visit after a quiet spell takes about a minute to wake up)

**Stack:** Python, scikit-learn, FastAPI, React, Docker

## The problem

Fake internships ask students for a "refundable registration fee" and disappear. The best-known public dataset has 17,880 job postings, of which 866 (4.8%) are fake. It is mostly American, and only 4 of its fakes are located in India. None of its fakes mention WhatsApp or Telegram. A model trained on it alone misses the scams Indian students receive.

## Results

### Real Indian messages

`data/india_real.csv` holds 119 real messages, each with the public page it was quoted from: 59 scams that victims pasted on complaint sites or that news and fact-check sites quoted, and 60 genuine notices, mails and postings from Indian employers, colleges and government sites. Phone numbers, emails, links and people's names are masked.

They are split once, by source page, into 79 dev messages and 40 locked test messages. Every round is judged by 5-fold cross-validation on the dev part (`python -m detector.rounds`, results in `reports/rounds.json`).

| Round | What changed | PR-AUC | Emails only | Scams caught | False alarms |
|---|---|---|---|---|---|
| 0 | The old model: Kaggle + 80 synthetic messages | 0.839 | 0.935 | 23 of 39 | 5 |
| 1 | + real messages, weighted as before (20%) | 0.961 | 1.000 | 30 of 39 | 1 |
| 2 | Real messages weigh more (35%). **This one ships** | 0.965 | 1.000 | 30 of 39 | 0 |
| 3 | Drop the synthetic messages | 0.983 | 0.991 | 27 of 39 | 0 |

Caught and false alarms are counted at score 0.44, the old "be careful" line. Round 2 ships, chosen before the test part was scored. Round 3 ranks a little better, but it catches fewer, and the synthetic messages are the only Telegram and Hinglish examples left.

**Locked test part** (40 real messages, 20 scams), scored once:

| | PR-AUC | "Be careful" or worse | "This looks like a scam" |
|---|---|---|---|
| Before (round 0) | 0.780 | 12 caught, 2 false alarms | 7 caught, 1 false alarm |
| After (round 2) | 0.928 | 14 caught, 2 false alarms | 12 caught, 0 false alarms |

40 messages is a small test. One message more or less moves recall by 5 points. After the clue rules were corrected on 27 December 2026, the shipped model was run on it once more to see that nothing had changed: the counts are the same, and no choice was made from it.

### Kaggle postings

Precision and recall are for the fake class. Every experiment uses 5-fold cross-validation on the train set.

| What changed | Accuracy | Precision | Recall | PR-AUC |
|---|---|---|---|---|
| Always say "real" | 95.2% | 0.0% | 0.0% | 0.048 |
| Words only (TF-IDF + logistic regression) | 96.6% | 99.0% | 29.9% | 0.810 |
| + `class_weight="balanced"` | 97.5% | 72.9% | 76.0% | 0.834 |
| + threshold tuned for recall | 95.3% | 51.0% | 88.2% | 0.834 |
| + 9 hand-written clues | 97.1% | 67.7% | 78.6% | 0.819 |
| + India messages (this one ships) | 96.7% | 62.8% | 79.2% | 0.813 |

The last three rows each use their own tuned threshold, so compare those models by PR-AUC, which ignores the threshold.

**Held-out test set** (3,576 postings, 173 fake):

| Level shown in the app | Precision | Recall |
|---|---|---|
| "Be careful" or worse | 65.0% | 85.0% |
| "This looks like a scam" | 91.0% | 58.4% |

Adding the real messages cost about 2 points of recall here (86.7% before). The app is for Indian messages, so that trade is worth it.

The 80 synthetic messages in `data/india_synthetic.csv` were written for this project to imitate common scams. Their numbers are in [reports/results.md](reports/results.md), but they show that the method works, not how well it does on real messages.

## Decisions

What was wrong, the options and the reason for each later fix are in [DECISIONS.md](DECISIONS.md). These are the decisions about the model.

- **Split by ad, not by row.** Scammers repost ads. With a random split, 67 of 173 test fakes had an identical description in the train set.
- **Favour recall.** A missed scam costs a student money. A false alarm costs a minute of checking. The "be careful" threshold maximises F2, which gives recall more weight.
- **Keep the clues although they lower the Kaggle score.** They cost about 0.014 PR-AUC there. On the Indian messages they gain 0.095 on the 80 synthetic ones (0.711 to 0.805) and make no real difference on the 79 real ones (0.953 against 0.951). They stay because "asks you to pay" is a reason a student can check, and a list of words is not. Before the real messages were added, the gain on the synthetic ones was 0.170.
- **Logistic regression.** Each reason shown is that feature's exact share of the decision. The model file is 0.6 MB and the whole app uses about 180 MB of memory.

## What didn't work

- **Short, polite messages.** "Kindly send your resume for the customer service job. Our manager will meet you at the office on Friday." scored 84 out of 100 without a single clue in it, and after adding real messages it scores 90. In a message this short every word counts for a lot, and "send", "customer service" and "kindly" all push the same way. The real genuine messages are almost all notices and postings, and the real scams are mostly WhatsApp chats and SMS, so the model also learns how a message is written, not only what it asks for. The fix is real genuine messages that are short and chatty, such as an HR's WhatsApp text.
- **Notices against chats.** The same reason is why the table above also scores emails alone: emails are the one kind of message on both sides. There the gain is small (0.935 to 1.000 on dev, 0.961 to 0.971 on the locked test), so much of the overall gain may come from the style difference.
- **The first synthetic messages taught the wrong lesson.** Almost only the scams said "Kindly" and "Rs", so a genuine offer that began "Dear candidate, you are selected" scored 90. Real Indian offices write like that all the time. Rewording 22 of the genuine messages brought it down to 37, and `tests/test_data.py` now checks that such words appear on both sides of the synthetic messages. PR-AUC on the India messages fell from 0.867 to 0.817. The old number was partly the model recognising a writing style.
- **"Dear" became the next shortcut.** The same thing happened with the real messages: "dear" is in 12 of the scams the model learnt from and in only 3 of the genuine ones, so it now weighs more than "asks you to pay". "Dear student, your interview is on Thursday at 10 am. Please bring your resume." scores 61, and with "Hello" it scores 15. Longer genuine mails are mostly fine. The cure is more genuine messages that begin with "Dear", not a rule against one word.
- **Shortcut words.** "accion", a real company's name, is one of the strongest "scam" words. "hyderabad" lowers the score. Neither is a real clue.
- **Two clues earn nothing.** Urgency has a weight near zero, because genuine ads are urgent too (5.4% of them, against 8.9% of the fakes). The free email clue is even negative: Kaggle masks every address, so the model learnt it from a handful of messages. The page still points both out, also on a green result, but they never raise a score.
- **Accuracy.** The model that never catches a scam scores 95.2%.
- **Not tried:** BERT.

The score is not a probability, because balanced class weights inflate it.

## The page

An Indian office checks a document by stamping it, so that is what the page does with a job offer. The message sits on a sheet of copier paper, and the verdict lands on it as a rubber stamp in one of the inks every office keeps: red for a likely scam, violet for "check first", green for no strong signs. The evidence is then marked in the text, one stroke after another, numbered to match the list below.

- One typeface, Anek Latin from Ek Type in Mumbai. Its width axis gives a narrow, heavy poster style for headlines and a normal width for reading.
- The stamp's worn edges come from an SVG filter (noise that cuts small gaps, then warps the outline), so no image is downloaded.
- The message box is the first thing on the page, and the Check button stays in reach of the thumb. Paste reads the clipboard in one tap. Warn a friend shares the tricks, never the message itself.
- It reads English only, and says so when a message has Hindi, Telugu or other letters in it.
- It works from 320 px wide, with a keyboard, with a screen reader and with reduced motion (the stamp then simply appears).

## On a phone, as an app

On Android, open the live link in Chrome and tap **Install app** on the page, or Chrome's menu (⋮) > **Install app**. It then opens from the home screen without the browser bar. To check a WhatsApp message, long-press it, tap **Share** and pick **Offer check**.

Three things make a web page installable:

- `web/public/manifest.webmanifest` tells the phone the app's name, icons, colours and which page to open. Its `share_target` puts the app in Android's Share menu.
- `web/sw/sw.js` is a service worker, a script the browser keeps between visits. It saves the page on the phone, so the app opens at once, even offline or while the free server is asleep. Checks always go to the server.
- The site is served over HTTPS.

When the app opens it asks `/api/health` how the server is, and shows a wake-up notice with a seconds count while the free server starts. `python web/scripts/make_icons.py` redraws the PNG icons.

Chrome turns an installed page into a real Android app package (a WebAPK), so a separate APK is not needed.

## Run it

You need Python 3.12 or newer and Node 22.12 or newer.

On Linux or a Mac:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cd web
npm install
npm run build
cd ..
uvicorn api.main:app
```

On Windows, in Command Prompt:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
cd web
npm install
npm run build
cd ..
uvicorn api.main:app
```

Then open http://127.0.0.1:8000. The API docs are at http://127.0.0.1:8000/docs. For live reload while editing the page, also run `npm run dev` in `web/`.

| Command | What it does |
|---|---|
| `python -m pytest` | API and model tests |
| `npm test` (in `web/`) | Page tests |
| `python -m detector.add` | Adds a real message, with private details masked |
| `python -m detector.download` | Gets the dataset, 50 MB, checked by SHA-256 |
| `python -m detector.train` | Trains again and rewrites `reports/`, about 3 minutes |
| `python -m detector.rounds` | Compares the training rounds on real messages, about 3 minutes |

**Deploy:** push to GitHub, then on Render choose New > Blueprint and pick the repo. `render.yaml` does the rest. The free plan sleeps after 15 idle minutes, and waking it takes about a minute.
To host the page separately, build it with `VITE_API_URL` set to the API's address, and set `ALLOWED_ORIGINS` on the API to the page's address.

**Chrome extension:** open `chrome://extensions`, turn on Developer mode, and load the `extension` folder. Select text on any page, right-click, and choose "Check this job message". It opens the live app. To use your own copy, change `APP_URL` in `extension/background.js`.

## Files

| Path | What it does |
|---|---|
| `detector/features.py` | The clues, the text clean-up and the model pipeline |
| `detector/data.py` | Loading and leak-free splitting |
| `detector/add.py`, `detector/download.py` | Adding your own messages, getting the dataset |
| `detector/train.py` | Experiments, final model, one test |
| `detector/rounds.py` | Retraining rounds on real messages, one locked test |
| `data/india_real.csv` | 119 real messages and the page each came from |
| `detector/explain.py` | Score and top 3 reasons for one message |
| `api/main.py` | The API |
| `web/` | The React page |
| `web/public/manifest.webmanifest`, `web/sw/sw.js` | What makes the page installable and work offline |
| `notebooks/walkthrough.ipynb` | The ideas, one at a time |
| `DECISIONS.md` | Every fix: what was wrong, the options, why this one |

Data: [Real / Fake Job Posting Prediction](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction) on Kaggle.
