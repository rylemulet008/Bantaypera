"""BantayPera: AI Finance Scam Detector and Safety Advisor for Taglish and Bisaya Messages."""
import os
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from services import ml_service
from services.analyzer import analyze_message, verdict_from_score
from services.gemini_service import DEFAULT_MODEL

st.set_page_config(page_title="BantayPera", page_icon="🛡️", layout="centered")

SAMPLES = {
    "GCash scam": "ALERT: Ang GCash account mo ay LIMITED na. I-verify agad sa gcash-verify-ph.xyz/login at ilagay ang OTP o ma-block permanently within 24 hrs.",
    "Investment": "Mag-invest ng P5,000 ngayon, kikita ka ng P15,000 in 7 days! GUARANTEED, SEC registered daw. Limited slots lang, message mo ko sa Telegram.",
    "Wrong send": "Pa-send naman po ng P2,000 sa GCash, nagkamali po ako ng send sa inyo ng P5,000. Pakibalik po agad, salamat.",
    "Not received": "Sabi ng friend ko nag-send siya ng 10,000 pesos sa GCash ko pero wala akong natanggap.",
    "Online loan": "Naa kay pre-approved nga loan nga PHP 30,000! Ipadala ang processing fee nga PHP 1,000 sa GCash aron ma-release ugma.",
    "Safe receipt": "GCash: You received PHP 750.00 from Pedro L. Ref No. 4417203958. Thank you for using GCash.",
}
INBOX_PATH = Path(__file__).resolve().parent / "data" / "test_messages.csv"
COLORS = {"Safe": "green", "Suspicious": "orange", "Scam": "red"}
ICONS = {"Safe": "✅", "Suspicious": "⚠️", "Scam": "🚨"}


def get_secret(name: str, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return os.environ.get(name, default)


LABELS = {
    "English": {"do": "What to do", "report": "Report it", "src": "Where this advice comes from (verified sources)"},
    "Taglish": {"do": "Ano ang gagawin", "report": "I-report", "src": "Saan galing ang payong ito (verified sources)"},
    "Bisaya": {"do": "Unsay buhaton", "report": "I-report", "src": "Asa gikan kini nga tambag (verified sources)"},
}


def show_playbook(pb: dict, verdict: str, language: str | None = None):
    """Show the step-by-step advice, the reporting steps and the verified sources behind them."""
    labels = LABELS[language or st.session_state.get("lang", "English")]
    box = st.success if verdict == "Safe" else st.warning if verdict == "Suspicious" else st.error
    box(f"**{labels['do']}: {pb['title']}**")
    for n, step in enumerate(pb["steps"], 1):
        st.markdown(f"{n}. {step['text']}")
    if pb["report"]:
        with st.expander(f"📣 {labels['report']}"):
            for step in pb["report"]:
                st.markdown(f"- {step['text']}")
    with st.expander(f"📚 {labels['src']}"):
        for s in pb["sources"]:
            st.markdown(f"- **{s['id']}** · {s['org']} · [link]({s['url']})")


@st.cache_resource
def load_model():
    return ml_service.train_model()


model = load_model()
api_key = get_secret("GEMINI_API_KEY")
model_name = get_secret("GEMINI_MODEL", DEFAULT_MODEL)

if "history" not in st.session_state:
    st.session_state.history = []
if "text" not in st.session_state:
    st.session_state.text = ""

st.title("🛡️ BantayPera")
st.caption("AI Finance Scam Detector for Taglish and Bisaya messages: GCash and bank phishing, "
           "investment and crypto scams, online loans, and fake payments")

with st.sidebar:
    st.header("Settings")
    language = st.radio("Explanation language", ["Taglish", "English", "Bisaya"], index=1)
    st.session_state["lang"] = language
    st.markdown("---")
    st.markdown("**How to use**\n1. Paste the text message\n2. Click *Analyze*\n3. Read the verdict and the steps to take")
    st.markdown("---")
    st.info("Do not paste personal info (OTP, password, full account number). "
            "Messages you analyze are sent to the Google Gemini API.")
    if not api_key:
        st.warning("No Gemini API key found. Running in ML-only mode.")

tab_manual, tab_auto = st.tabs(["🔍 Manual check", "📥 Auto-detect inbox (simulation)"])

with tab_manual:
    st.subheader("Sample messages")
    cols = st.columns(len(SAMPLES))
    for col, (name, msg) in zip(cols, SAMPLES.items()):
        if col.button(name, width="stretch"):
            st.session_state.text = msg

    text = st.text_area("Paste the suspicious message here:", key="text", height=140, max_chars=1000)

    if st.button("🔍 Analyze", type="primary", width="stretch"):
        if not text.strip():
            st.warning("Please enter a message first.")
        else:
            with st.spinner("Analyzing message..."):
                res = analyze_message(text.strip(), model, api_key, language, model_name)
            if "error" in res:
                st.error(f"Could not connect to Gemini, showing the ML result instead. ({res['error'][:150]})")

            color = COLORS[res["verdict"]]
            st.markdown(f"## {ICONS[res['verdict']]} :{color}[{res['verdict'].upper()}]")
            c1, c2, c3 = st.columns(3)
            c1.metric("Risk score", f"{res['risk_score']}/100")
            # st.metric truncates long labels such as "Fake GCash/Bank", so render this one as text
            c2.markdown(f"<div style='font-size:0.875rem;opacity:0.7'>Scam type</div>"
                        f"<div style='font-size:1.6rem;line-height:1.3'>{res['scam_type']}</div>",
                        unsafe_allow_html=True)
            c3.metric("ML second opinion", f"{res['ml']['scam_probability']}%")
            st.progress(res["risk_score"] / 100)

            st.markdown(f"**Explanation:** {res['explanation']}")
            if res["red_flags"]:
                st.markdown("**Red flags:**")
                for flag in res["red_flags"]:
                    st.markdown(f"- 🚩 {flag}")
            show_playbook(res["playbook"], res["verdict"])
            if res.get("agreement") is True:
                st.caption("Gemini and the ML model agree.")
            elif res.get("agreement") is False:
                st.caption("Gemini and the ML model disagree. Stay careful.")
            st.caption(f"Source: {res['source']}")

            st.session_state.history.append({
                "Time": datetime.now().strftime("%H:%M:%S"),
                "Message": text.strip()[:60] + ("..." if len(text.strip()) > 60 else ""),
                "Verdict": res["verdict"],
                "Risk": res["risk_score"],
                "Type": res["scam_type"],
            })

    st.markdown("---")
    st.subheader("📊 History and Dashboard")
    if st.session_state.history:
        hist = pd.DataFrame(st.session_state.history)
        st.dataframe(hist, width="stretch", hide_index=True)
        scams = hist[hist["Type"] != "None"]
        left, right = st.columns(2)
        with left:
            st.plotly_chart(px.pie(hist, names="Verdict", title="Verdicts",
                                   color="Verdict", color_discrete_map=COLORS), width="stretch")
        with right:
            if not scams.empty:
                st.plotly_chart(px.pie(scams, names="Type", title="Scam types"), width="stretch")
            else:
                st.caption("No scams detected yet.")
        if st.button("Clear history"):
            st.session_state.history = []
            st.rerun()
    else:
        st.caption("No history yet. Analyze a message to see it here.")


def render_card(item: dict):
    """One 'notification' card in the simulated inbox."""
    with st.container(border=True):
        top, right = st.columns([4, 1])
        top.markdown(f"**{ICONS[item['verdict']]} :{COLORS[item['verdict']]}[{item['verdict'].upper()}]**"
                     f"  ·  {item['time']}  ·  _Unknown sender_")
        right.markdown(f"**{item['risk']}%** risk")
        st.write(item["message"])
        # Always render exactly one caption: Streamlit reuses elements by position while the feed
        # re-renders, so a card with a different element count could inherit another card's caption.
        if item["verdict"] != "Safe":
            st.caption(f"Possible type: {item['type']}. Do not click links or share your OTP.")
        else:
            st.caption("Looks safe. Still, never share your OTP or password with anyone.")


def load_inbox_pool() -> pd.DataFrame:
    pool = pd.read_csv(INBOX_PATH)
    # BantayPera focuses on finance scams, so the simulated inbox shows finance scams and safe messages
    return pool[pool["label"] != "Non-Finance Scam"]


with tab_auto:
    st.subheader("📥 Auto-detect inbox (simulation)")
    st.info("**This is a SIMULATION.** It shows how automatic detection would work when a new message "
            "arrives. It does not read real SMS or chat messages on your phone yet. "
            "The messages come from a test set that the model has not seen before.")
    c1, c2 = st.columns(2)
    n_msgs = c1.slider("Number of incoming messages", 3, 12, 8)
    delay = c2.slider("Seconds between messages", 0.0, 3.0, 1.2, 0.1)

    if "inbox" not in st.session_state:
        st.session_state.inbox = []

    if st.button("▶️ Start auto-scan", type="primary", width="stretch"):
        pool = load_inbox_pool().sample(n=n_msgs).reset_index(drop=True)
        st.session_state.inbox = []
        feed = st.empty()
        progress = st.progress(0.0, text="Waiting for incoming messages...")
        for i, row in pool.iterrows():
            time.sleep(delay)
            ml = ml_service.predict(model, row["message"])
            verdict = verdict_from_score(ml["scam_probability"])
            st.session_state.inbox.append({
                "time": datetime.now().strftime("%H:%M:%S"),
                "message": row["message"],
                "verdict": verdict,
                "risk": ml["scam_probability"],
                "type": ml["category"],
            })
            if verdict == "Scam":
                st.toast("🚨 Possible SCAM detected in the new message!", icon="🚨")
            with feed.container():
                for item in reversed(st.session_state.inbox):
                    render_card(item)
            progress.progress((i + 1) / len(pool), text=f"Scanned: {i + 1}/{len(pool)}")
        progress.empty()
    else:
        for item in reversed(st.session_state.inbox):
            render_card(item)

    if st.session_state.inbox:
        inbox = pd.DataFrame(st.session_state.inbox)
        counts = inbox["verdict"].value_counts()
        st.markdown("---")
        a, b, c = st.columns(3)
        a.metric("🚨 Scam", int(counts.get("Scam", 0)))
        b.metric("⚠️ Suspicious", int(counts.get("Suspicious", 0)))
        c.metric("✅ Safe", int(counts.get("Safe", 0)))
        st.caption("The automatic scan uses the local ML model (fast, no internet and no Gemini quota). "
                   "For a deeper explanation, use the Manual check tab.")
