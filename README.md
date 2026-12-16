# BantayPera
AI Finance Scam Detector and Safety Advisor for Taglish and Bisaya Messages.

*Bantay* means guard and *pera* means money: BantayPera guards your money from scam texts.

**Team:** Jewel Sabang and Ryle Reymond Mulet (Section 3-B)
**Track:** Web Development + AI
**Live URL:** [paste Streamlit Cloud link here]
**Repo:** https://github.com/sabangjewel-web/bantaytext (the app was renamed from BantayText to BantayPera)

![Manual check, desktop](docs/screenshots/manual-check-desktop.png)

## What it does
Many money scams in the Philippines arrive as texts and chats written in Taglish or Bisaya, and most tools only handle English. BantayPera focuses on **finance scams**. It checks a message and tells the user if it is **Safe**, **Suspicious** or **Scam**, why, and what to do next.

| Scam type | Examples |
|---|---|
| Bank/E-Wallet Phishing | Fake GCash, Maya or bank "account limited" messages, OTP requests, fake ayuda payouts |
| Investment/Crypto | "Double your money", guaranteed returns, trading signal groups, fees to withdraw profits |
| Online Loan | Upfront "processing fee" loans, apps that ask for contacts and photos, debt harassment |
| Fake Payment/Send-Money | "Wrong transfer, please send back", fake proof of payment, fake emergency or new-number requests |
| Other Finance Scam | Any other scam that targets money, cards or accounts |
| Non-Finance Scam | Scams that are not about money (fake delivery, warrant, prize). Still flagged, but outside the main focus |

Real bank and e-wallet notices (receipts, OTPs that say never to share, bill reminders) are treated as Safe.

## How it works
1. User pastes a suspicious text message.
2. **Gemini API** (zero-shot, JSON output, finance-specialized prompt) returns the verdict, risk score, scam type, red flags and advice in English, Taglish or Bisaya. Advice is tailored, for example to check an investment on the SEC website or to contact the bank through its official app.
3. A local **TF-IDF + Logistic Regression** model gives a second opinion and shows if it agrees with Gemini.
4. If Gemini is unavailable (no key, quota, network), the app still works using the ML model only.

```
User text -> app.py (Streamlit UI) -> services/analyzer.py -+-> services/gemini_service.py -> Gemini API
                                                             +-> services/ml_service.py    -> local model
                                     <------- combined verdict, risk, advice -------------+
```

## User guide
**Manual check tab**
1. Pick a sample message (GCash scam, investment, wrong send, online loan or safe receipt) or paste your own (max 1000 characters).
2. Choose the explanation language in the sidebar (Taglish, English or Bisaya).
3. Click **Analyze**. You get the verdict, risk score, scam type, the ML second opinion, red flags and advice.
4. The **History and Dashboard** section shows your checks and two charts (verdicts and scam types) for the session.

**Auto-detect inbox (simulation) tab**
1. Set the number of messages and the delay between them.
2. Click **Start auto-scan**. Messages arrive one by one and the local ML model flags each one. A toast appears when a scam is found.
3. This is a simulation. It does not read real SMS or chat messages. A real Android version (notification listener) is future work.

Do not paste personal info (OTP, password, full account number). Messages you analyze are sent to the Google Gemini API.

## Setup requirements
| Item | Details |
|---|---|
| Python | 3.11 or newer |
| Dependencies | `pip install -r requirements.txt` |
| Gemini API key | Free at https://aistudio.google.com |
| Secrets | `GEMINI_API_KEY` (required for AI explanations). `GEMINI_MODEL` and `GEMINI_FALLBACK_MODEL` are optional. |
| Login accounts | None needed to use the app |
| Port | 8501 (Streamlit default) |

Without a key the app still runs in ML-only mode.

## Run locally
```
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml     (Windows)
cp .streamlit/secrets.toml.example .streamlit/secrets.toml       (Mac/Linux)
```
Then open `.streamlit/secrets.toml`, replace the placeholder with your real key, and run:
```
streamlit run app.py
```
`secrets.toml` is listed in `.gitignore`. Never commit it.

## Deploy (Streamlit Community Cloud)
1. Push the repo to GitHub (without `secrets.toml`).
2. Go to https://share.streamlit.io and click **New app**.
3. Pick the repo, branch `main` and main file `app.py`.
4. Open **Advanced settings > Secrets** and paste the contents of `.streamlit/secrets.toml.example` with your real key.
5. Click **Deploy**, then put the app link in the **Live URL** line above.

## Project structure
```
app.py                       Streamlit UI (two tabs)
services/gemini_service.py   Gemini API call, retries, fallback models, caching
services/ml_service.py       TF-IDF + Logistic Regression
services/analyzer.py         Combines both results
data/real_messages.csv       73 REAL Philippine messages (with source links)
data/training_messages.csv   192 labeled synthetic messages (training)
data/test_messages.csv       53 hold-out messages (testing and inbox simulation)
evaluate.py                  Accuracy evaluation (75/25 split, CV, hold-out)
EVALUATION_REPORT.md         Dataset description and accuracy proof
evaluation_results.txt       Full output of evaluate.py
.streamlit/secrets.toml.example   Placeholder for the API key
docs/screenshots/            Screenshots used in this README
```

## Accuracy
On the 73 real messages (grouped by source post so there is no leakage), the local model scores about 89% Safe vs Scam accuracy in cross-validation and catches about 92% of scams. A model that always says "Scam" would only get 65.8%.

**Limitation:** the real dataset has no Investment/Crypto, Online Loan or Fake Payment/Send-Money messages yet. Those three types are trained on synthetic messages only, so their real-world accuracy is not measured. Details are in `EVALUATION_REPORT.md`. Reproduce with `python evaluate.py`.

## Libraries and AI models
- **Libraries and frameworks:** Streamlit, Pandas, Plotly, scikit-learn, google-genai
- **AI models:** Gemini Flash (zero-shot classifier with structured JSON output) and TF-IDF + Logistic Regression (local model)

## Screenshots
| Manual check (mobile) | Auto-detect inbox |
|---|---|
| ![Mobile](docs/screenshots/manual-check-mobile.png) | ![Inbox](docs/screenshots/auto-detect-inbox.png) |

## Disclaimer
BantayPera is a student project and can make mistakes. Always verify with the official bank, e-wallet or courier.
