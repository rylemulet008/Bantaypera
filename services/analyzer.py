"""Combines the Gemini result with the local ML model into one final result."""
from services import advice_service, gemini_service, ml_service

FALLBACK_ADVICE = {
    "Scam": "Do not click any link, send money or share your OTP/PIN. Block the number and report it to your bank/GCash through the official app, or to 7726.",
    "Suspicious": "Be careful. Do not click, reply or send money yet. Verify through the bank or e-wallet's official app or hotline.",
    "Safe": "The message looks okay, but never share your OTP or password with anyone.",
}


def verdict_from_score(score: int) -> str:
    if score >= 70:
        return "Scam"
    if score >= 45:
        return "Suspicious"
    return "Safe"


def _finish(result: dict, text: str, language: str) -> dict:
    """Attach the verified-source advice. A 'money sent but not received' story cannot be proven safe."""
    advice = advice_service.build_advice(text, result["scam_type"], result["verdict"], language)
    if advice["scenario"] == "money_not_received" and advice_service.is_unverified_claim(text):
        # Someone describing money that did not arrive is not proof of a scam, and not proof it is safe.
        result["verdict"] = "Suspicious"
        result["risk_score"] = min(max(result["risk_score"], 50), 60)
        result["scam_type"] = "Fake Payment/Send-Money"
        result["explanation"] = ("The message says money was sent but you did not receive it. A text cannot prove either side, "
                                 "so check your official app first before you send, return or pay anything.")
        advice = advice_service.build_advice(text, result["scam_type"], result["verdict"], language)
    result["playbook"] = advice
    return result


def analyze_message(text: str, ml_model, api_key: str | None, language: str, model_name: str) -> dict:
    ml = ml_service.predict(ml_model, text)
    result = {"ml": ml, "source": "Gemini + ML"}

    if api_key:
        try:
            ai = gemini_service.analyze(text, api_key, language, model_name)
            result.update(ai)
            ml_verdict = verdict_from_score(ml["scam_probability"])
            result["agreement"] = ml_verdict == ai["verdict"]
            return _finish(result, text, language)
        except Exception as exc:  # network, quota, bad key, bad JSON...
            result["error"] = f"{type(exc).__name__}: {exc}"

    # Fallback: ML-only result so the app still works without the API
    score = ml["scam_probability"]
    verdict = verdict_from_score(score)
    result.update({
        "source": "ML only",
        "verdict": verdict,
        "risk_score": score,
        "scam_type": ml["category"] if verdict != "Safe" else "None",
        "red_flags": [],
        "explanation": "This result comes from the local ML model (no AI explanation because Gemini is not available).",
        "advice": FALLBACK_ADVICE[verdict],
        "agreement": None,
    })
    return _finish(result, text, language)
