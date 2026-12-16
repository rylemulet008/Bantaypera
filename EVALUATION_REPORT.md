# BantayPera: Dataset and Accuracy Report

## 1. Data used

| File | Messages | What it is |
|---|---|---|
| `data/real_messages.csv` | **145** | REAL messages from the Philippines: 73 collected by the team + 72 from the verified-source dataset. Each row has its source, source URL, date and category. |
| `data/verified_sources.csv` | 170 | The verified-source dataset as received (official sources: BSP, SEC, NTC, CICC, UnionBank and others). Only its 72 usable SMS rows were merged into the real set. |
| `data/training_messages.csv` | 192 | Synthetic messages written by the team (52 Safe, 60 non-finance scams, 20 each for bank/e-wallet phishing, online loan, investment/crypto and fake payment/send-money). |
| `data/test_messages.csv` | 53 | Separate synthetic hold-out set, for reference only. |

### Real dataset
- Raw collection: 90 rows. After cleaning: **73 usable messages**.
  - Removed: 10 rows with no message text (empty or link-only), 2 truncated messages, 5 duplicates.
- **114 scam, 31 legitimate.**
- Sources: SMS, SMS/RCS, e-wallet app notifications, e-commerce app and public social media posts. Most rows have a link to the original post.
- Personal data was replaced with placeholders ([NAME], [PHONE], [OTP], ...).
- Scam types in the real data after relabeling for the finance focus: **bank / e-wallet phishing (47)**, **fake payment/send-money (5)**, **online loan (3)**, and **non-finance scams (59)** such as traffic fine, warrant, SIM, fake delivery and prize/raffle messages. These are still flagged by the app. There are **no real investment/crypto messages**.

### Verified-source dataset (added)
- 170 rows from official sources. Only **72 are usable** as messages: 66 scam SMS examples and 6 legitimate examples. The other 98 rows (SEC advisories, scam patterns) describe scams in words and are **not SMS**, so they were not used for training. They are kept in `verified_sources.csv` for reference.
- None of the 66 scam SMS is an investment scam. Investment scams appear only in the 98 descriptive rows.
- Many of these messages are short templates (about half are 60 characters or fewer, and some use [link] placeholders).
- The 6 legitimate rows are security and anti-scam notices (for example, "Account Secure ka na!" and NTC scam warnings), not normal bank receipts.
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
| Before real data (synthetic training only, tested on real) | 60.0% | 59.6% | 61.3% |
| **75% train / 25% test**, real messages, mean of 30 random splits | **93.4%** (all 30 splits reached 75% or more; lowest 89.2%, highest 100%) | 99.4% | 71.7% |
| **5-fold cross-validation**, real messages, 20 repeats | **88.4%** | 93.5% | 69.5% |

Reference points:
- Always answering "Scam" would score **78.6%** on this data (it is now 79% scam), so the model beats guessing by about 10 points in cross-validation. Balanced accuracy (81.5% in cross-validation) is a fairer number here.
- Exact-type accuracy (which scam type, on the real messages) is about 81% to 88%.
- The synthetic hold-out set gives 96.2% (exact type 100%) but it was written by the same team, so it is optimistic. It is the only test that covers investment/crypto, online loan and fake payment/send-money.

**Main finding:** a model trained only on synthetic messages performs poorly on real Philippine scam texts (60.0%). Adding the real collected messages is what brings it above the 75% target. This is why real data collection was necessary.

## 4. Limitations (please read)
- **Small real dataset (145 messages) and few legitimate ones (31).** The 75/25 test set has only about 36 messages (about 8 legitimate), so that test is optimistic and varies between splits. Use the cross-validation figure (88.4%) and balanced accuracy.
- **Weakness: false alarms.** About 30% of legitimate messages are wrongly flagged as scams. Most are delivery notices, telco notices and anti-scam advisories that use scam-like words ("verify", "deactivated", "scam"). More real legitimate messages would fix this.
- **Missed scams (about 6%)** are mostly very short or generic messages such as "Hi Ma, this is my new number."
- **Real Investment/Crypto examples: none. Online Loan: 3. Fake Payment/Send-Money: 5.** Investment is trained on synthetic data only, and the other two have very few real examples, so their real-world accuracy is not reliable. Collecting real examples with source links is the most important next step.
- **The class labels were mapped by us** from the collected categories to the finance labels (for example, "Government / E-Wallet Phishing" about GCash ayuda became Bank/E-Wallet Phishing).
- The metric threshold (50%) was chosen to match how the app computes scam probability.
- Most real scams come from Facebook posts, so the data may not reflect every scam type received on phones.
- Real Safe messages include many non-finance ones (telco, courier), so Safe-vs-Scam accuracy is not only about finance messages.
- This evaluates the **local ML model** only. The Gemini part of the app has not been measured.
