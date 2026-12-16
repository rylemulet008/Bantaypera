# BantayPera: Dataset and Accuracy Report

## 1. Data used

| File | Messages | What it is |
|---|---|---|
| `data/real_messages.csv` | **73** | REAL messages collected in the Philippines. Each row has its source channel, source URL, date collected and category. |
| `data/training_messages.csv` | 192 | Synthetic messages written by the team (52 Safe, 60 non-finance scams, 20 each for bank/e-wallet phishing, online loan, investment/crypto and fake payment/send-money). |
| `data/test_messages.csv` | 53 | Separate synthetic hold-out set, for reference only. |

### Real dataset (collected by the team)
- Raw collection: 90 rows. After cleaning: **73 usable messages**.
  - Removed: 10 rows with no message text (empty or link-only), 2 truncated messages, 5 duplicates.
- **48 scam, 25 legitimate.**
- Sources: SMS, SMS/RCS, e-wallet app notifications, e-commerce app and public social media posts. Most rows have a link to the original post.
- Personal data was replaced with placeholders ([NAME], [PHONE], [OTP], ...).
- Scam types in the real data after relabeling for the finance focus: **bank / e-wallet phishing (24)**, including fake GCash payouts from "DSWD" and a fake gambling cash-out, and **non-finance scams (24)** such as traffic fine, warrant, fake delivery and prize/raffle messages. These are still flagged by the app.
- Legitimate types: bank and e-wallet receipts and alerts, OTP messages, telco promos and advisories, courier notices.

## 2. Method
- Model: TF-IDF (character + word n-grams) + Logistic Regression. Trained on synthetic + real messages.
- A message counts as **flagged as scam** when P(scam) = 1 - P(Safe) is at least 50%, the same logic the app uses.
- **Accuracy** = correct decisions (Safe vs Scam) / total messages.
- Messages that came from the same source post are always kept together, either all in training or all in testing, so the model is never tested on a near-copy of something it studied.
- Reproduce with `python evaluate.py`. Full output: `evaluation_results.txt`.

## 3. Results

| Test | Safe vs Scam accuracy | Scams caught | Safe correct |
|---|---|---|---|
| Before real data (synthetic training only, tested on real) | 49.3% | 41.7% | 64.0% |
| **75% train / 25% test**, real messages, mean of 30 random splits | **88.9%** (27 of 30 splits reached 75% or more; lowest 61.1%, highest 100%) | 91.9% | 83.2% |
| **5-fold cross-validation**, real messages, 20 repeats | **89.0%** | 92.1% | 83.0% |

Reference points:
- Always answering "Scam" would score 65.8% on this data, so the model clearly beats guessing.
- Exact-type accuracy (which scam type, on the real messages) is about 80% to 81%.
- The synthetic hold-out set gives 96.2% (exact type 100%) but it was written by the same team, so it is optimistic. It is the only test that covers investment/crypto, online loan and fake payment/send-money.

**Main finding:** a model trained only on synthetic messages performs poorly on real Philippine scam texts (49.3%). Adding the real collected messages is what brings it above the 75% target. This is why real data collection was necessary.

## 4. Limitations (please read)
- **Small real dataset (73 messages).** The 75/25 test set is only about 18 messages, so results vary a lot between splits (56% to 100%). Cross-validation is the more stable figure.
- **There are no real Investment/Crypto, Online Loan or Fake Payment/Send-Money messages in the real dataset.** These three types exist only as synthetic training data, so their accuracy on real messages is unknown. Collecting real examples (with source links) is the most important next step.
- **The class labels were mapped by us** from the collected categories to the finance labels (for example, "Government / E-Wallet Phishing" about GCash ayuda became Bank/E-Wallet Phishing).
- The metric threshold (50%) was chosen to match how the app computes scam probability.
- Most real scams come from Facebook posts, so the data may not reflect every scam type received on phones.
- Real Safe messages include many non-finance ones (telco, courier), so Safe-vs-Scam accuracy is not only about finance messages.
- This evaluates the **local ML model** only. The Gemini part of the app has not been measured.
