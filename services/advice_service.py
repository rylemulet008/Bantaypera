"""Grounded advice: what to do after receiving a text, based on the verified dataset.

Every step lists the IDs of the rows in data/verified_sources.csv that support it.
The app shows those sources next to the advice, so nothing here is unsourced.
"""
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

SOURCES_PATH = Path(__file__).resolve().parent.parent / "data" / "verified_sources.csv"
LANG_KEYS = {"English": "en", "Taglish": "tl", "Bisaya": "ceb"}

# ---------------------------------------------------------------- steps
# Each step: text in English (en), Taglish (tl) and Bisaya (ceb) + supporting verified row IDs.
STEPS = {
    "hold_money": {
        "src": ["VER-127", "VER-136", "VER-143"],
        "en": "Do not send money, return money, or pay any fee until you have seen the money in your own account.",
        "tl": "Huwag magpadala, magbalik ng pera, o magbayad ng anumang fee hangga't hindi mo pa nakikita ang pera sa sarili mong account.",
        "ceb": "Ayaw pagpadala, ayaw pagbalik ug kuarta, ug ayaw pagbayad ug fee hangtod wala nimo makita ang kuarta sa imong kaugalingong account.",
    },
    "check_app": {
        "src": ["VER-033", "VER-084"],
        "en": "Open the official app yourself (not a link from the text) and check your balance and transaction history. GCash sends Express Send and Scan to Pay confirmations to the App Inbox, not by SMS with links.",
        "tl": "Buksan mo mismo ang official app (hindi ang link sa text) at i-check ang balance at transaction history mo. Ang Express Send at Scan to Pay confirmation ng GCash ay sa App Inbox ipinapadala, hindi sa SMS na may link.",
        "ceb": "Ablihi ang official app sa imong kaugalingon (dili ang link sa text) ug susiha ang imong balance ug transaction history. Ang Express Send ug Scan to Pay confirmation sa GCash ipadala sa App Inbox, dili sa SMS nga naay link.",
    },
    "verify_sender": {
        "src": ["VER-134", "VER-135", "VER-128", "VER-146"],
        "en": "Check with your friend or family member using a number you already have, not the number in the text. Scammers often start with \"this is my new number\".",
        "tl": "Kausapin ang kaibigan o kapamilya mo gamit ang number na hawak mo na, hindi ang number sa text. Madalas nagsisimula ang scammer sa \"bago kong number 'to\".",
        "ceb": "Kontaka ang imong higala o pamilya gamit ang number nga naa na nimo, dili ang number sa text. Kasagaran magsugod ang scammer sa \"bag-o nakong number ni\".",
    },
    "no_link": {
        "src": ["VER-007", "VER-020", "VER-024", "VER-027", "VER-028", "VER-029"],
        "en": "Do not tap any link in the text. Banks, GCash and Maya do not send clickable links by SMS, and BSP rules ban it.",
        "tl": "Huwag mag-click ng link sa text. Hindi nagpapadala ng link sa SMS ang mga bangko, GCash at Maya, at bawal ito sa BSP rules.",
        "ceb": "Ayaw pag-click ug link sa text. Ang mga bangko, GCash ug Maya dili mopadala ug link sa SMS, ug gidili kini sa BSP rules.",
    },
    "sender_spoof": {
        "src": ["VER-013", "VER-023", "VER-027", "VER-100", "VER-147"],
        "en": "A fake text can appear inside a real message thread from your bank or GCash, so do not trust the sender name alone.",
        "tl": "Puwedeng lumabas ang pekeng text sa loob ng totoong message thread ng bangko o GCash mo, kaya huwag magtiwala sa sender name lang.",
        "ceb": "Ang peke nga text mahimong makita sulod sa tinuod nga message thread sa imong bangko o GCash, busa ayaw pagsalig sa sender name lang.",
    },
    "no_otp": {
        "src": ["VER-005", "VER-007", "VER-038", "VER-058", "VER-083", "VER-100"],
        "en": "Never share your OTP, MPIN, password or card CVV. GCash, Maya and banks never ask for them by text, call or email.",
        "tl": "Huwag ibigay ang OTP, MPIN, password o CVV ng card mo. Hindi ito hinihingi ng GCash, Maya at mga bangko sa text, tawag o email.",
        "ceb": "Ayaw ihatag ang imong OTP, MPIN, password o CVV sa card. Dili kini hangyoon sa GCash, Maya ug mga bangko pinaagi sa text, tawag o email.",
    },
    "official_channel": {
        "src": ["VER-146", "VER-147", "VER-045"],
        "en": "To check an alert, contact your bank or e-wallet through its official app or official channels. Verify before you click or reply.",
        "tl": "Para ma-check ang alert, kontakin ang bangko o e-wallet mo sa official app o official channels nila. Mag-verify bago mag-click o mag-reply.",
        "ceb": "Aron masusi ang alert, kontaka ang imong bangko o e-wallet pinaagi sa official app o official channels nila. Mag-verify una sa pag-click o pag-reply.",
    },
    "kill_switch": {
        "src": ["VER-024", "VER-147", "VER-054"],
        "en": "If you already clicked or shared details, contact your bank or e-wallet right away through the official app. Banks must offer account kill switches and money locks (BSP Circular 1213), so use them if you have them.",
        "tl": "Kung nakapag-click ka na o nakapagbigay ng details, kontakin agad ang bangko o e-wallet mo sa official app. Kailangang may account kill switch at money lock ang mga bangko (BSP Circular 1213), gamitin ito kung meron.",
        "ceb": "Kung nakapag-click ka na o nakahatag ug details, kontaka dayon ang imong bangko o e-wallet sa official app. Kinahanglan naay account kill switch ug money lock ang mga bangko (BSP Circular 1213), gamita kini kung naa.",
    },
    "sec_check": {
        "src": ["VER-081", "VER-046", "VER-052"],
        "en": "Before sending any money, check the company in the SEC Check App or the official SEC website. It needs both a registration and a secondary license to sell investments.",
        "tl": "Bago magpadala ng pera, i-check ang kumpanya sa SEC Check App o sa official SEC website. Kailangan nito ng registration at secondary license para magbenta ng investment.",
        "ceb": "Sa dili pa magpadala ug kuarta, susiha ang kompanya sa SEC Check App o sa official SEC website. Kinahanglan niini ang registration ug secondary license aron mopaligid ug investment.",
    },
    "pse_only": {
        "src": ["VER-082", "VER-010", "VER-008"],
        "en": "Stocks are bought only through PSE-accredited Trading Participants, never by sending money to a personal e-wallet or joining a Telegram/WhatsApp group.",
        "tl": "Sa PSE-accredited Trading Participants lang nabibili ang stocks, hindi sa pagpapadala sa personal na e-wallet o pagsali sa Telegram/WhatsApp group.",
        "ceb": "Ang stocks mapalit lang pinaagi sa PSE-accredited Trading Participants, dili pinaagi sa pagpadala ug kuarta sa personal nga e-wallet o pagsalmot sa Telegram/WhatsApp group.",
    },
    "too_good": {
        "src": ["VER-047", "VER-152", "VER-002"],
        "en": "Be doubtful of guaranteed or very high returns. The SEC warns that \"too good to be true\" offers are a red flag.",
        "tl": "Magduda sa garantisado o napakataas na tubo. Babala ng SEC na red flag ang mga alok na \"too good to be true\".",
        "ceb": "Pagduhaduha sa garantiya o taas kaayo nga ganansya. Gipasidaan sa SEC nga red flag ang mga tanyag nga \"too good to be true\".",
    },
    "no_release_fee": {
        "src": ["VER-009", "VER-011", "VER-099", "VER-143", "VER-148", "VER-151"],
        "en": "Do not pay \"release\", \"tax\", \"processing\", \"activation\" or \"withdrawal\" fees to get your profit, loan or prize. Real companies do not ask for these upfront by e-wallet.",
        "tl": "Huwag magbayad ng \"release\", \"tax\", \"processing\", \"activation\" o \"withdrawal\" fee para makuha ang tubo, loan o premyo. Hindi ito hinihingi nang una ng totoong kumpanya sa e-wallet.",
        "ceb": "Ayaw pagbayad ug \"release\", \"tax\", \"processing\", \"activation\" o \"withdrawal\" fee aron makuha ang ganansya, loan o premyo. Dili kini hangyoon daan sa tinuod nga kompanya pinaagi sa e-wallet.",
    },
    "lender_check": {
        "src": ["VER-050", "VER-051", "VER-099", "VER-148", "VER-149"],
        "en": "Borrow only from lenders registered with the SEC, and use the lender's own official app. The SEC has shut down fake lenders that copy real company names.",
        "tl": "Umutang lang sa mga lender na rehistrado sa SEC, at gamitin ang official app ng lender. Ipinasara na ng SEC ang mga pekeng lender na ginagaya ang pangalan ng totoong kumpanya.",
        "ceb": "Mangutang lang sa mga lender nga rehistrado sa SEC, ug gamita ang official app sa lender. Gipasira na sa SEC ang mga peke nga lender nga nagsundog sa ngalan sa tinuod nga kompanya.",
    },
    "reference_threat": {
        "src": ["VER-129", "VER-069"],
        "en": "If a text says a friend used you as a loan reference, or threatens you over a loan you did not take, do not pay and do not give access to your contacts or photos. Report it.",
        "tl": "Kung sinasabi ng text na ginamit kang reference ng kaibigan sa loan, o tinatakot ka sa utang na hindi mo kinuha, huwag magbayad at huwag magbigay ng access sa contacts o photos mo. I-report ito.",
        "ceb": "Kung ang text nag-ingon nga gigamit ka isip reference sa higala sa loan, o gihadlok ka sa utang nga wala nimo kuhaa, ayaw pagbayad ug ayaw paghatag ug access sa imong contacts o photos. I-report kini.",
    },
    "no_apk": {
        "src": ["VER-049"],
        "en": "Do not install apps or APK files that come from links or chat messages.",
        "tl": "Huwag mag-install ng app o APK file na galing sa link o chat message.",
        "ceb": "Ayaw pag-install ug app o APK file nga gikan sa link o chat message.",
    },
    "no_account_lending": {
        "src": ["VER-073", "VER-013"],
        "en": "Never open, lend or sell your bank or e-wallet account to anyone, even for a job or \"passive income\". Scam money is moved through these accounts.",
        "tl": "Huwag magbukas, magpahiram o magbenta ng bank o e-wallet account mo kaninuman, kahit para sa trabaho o \"passive income\". Dito dinadaan ang pera ng scam.",
        "ceb": "Ayaw pag-abli, pagpahulam o pagbaligya sa imong bank o e-wallet account bisan kinsa, bisan para sa trabaho o \"passive income\". Diha ipaagi ang kuarta sa scam.",
    },
    "job_deposit": {
        "src": ["VER-014", "VER-151", "VER-056"],
        "en": "A job or \"task\" that asks for a deposit first, or for fees before you can withdraw your earnings, is a tasking scam.",
        "tl": "Scam ang trabaho o \"task\" na humihingi ng deposit muna, o ng fee bago mo ma-withdraw ang kita mo.",
        "ceb": "Scam ang trabaho o \"task\" nga mohangyo ug deposit una, o ug fee sa dili pa nimo ma-withdraw ang imong kita.",
    },
    "gov_check": {
        "src": ["VER-063", "VER-062", "VER-074", "VER-079", "VER-015", "VER-076", "VER-077"],
        "en": "Government agencies (LTO, SSS, PhilHealth, PDIC, Pag-IBIG, BIR) do not send links or ask for fees by text. Check only on the official .gov.ph website that you type yourself.",
        "tl": "Hindi nagpapadala ng link o humihingi ng fee sa text ang mga ahensya ng gobyerno (LTO, SSS, PhilHealth, PDIC, Pag-IBIG, BIR). Mag-check lang sa official .gov.ph website na ikaw mismo ang nag-type.",
        "ceb": "Ang mga ahensya sa gobyerno (LTO, SSS, PhilHealth, PDIC, Pag-IBIG, BIR) dili mopadala ug link o mohangyo ug fee pinaagi sa text. Mag-check lang sa official .gov.ph website nga ikaw mismo ang nag-type.",
    },
    "prize_check": {
        "src": ["VER-059", "VER-078", "VER-072"],
        "en": "You cannot win a raffle you did not join. Fake raffle texts often use made-up DTI permit numbers and ask for personal details or a fee.",
        "tl": "Hindi ka mananalo sa raffle na hindi mo sinalihan. Madalas gumagamit ng gawa-gawang DTI permit number ang pekeng raffle at humihingi ng personal details o fee.",
        "ceb": "Dili ka mudaog sa raffle nga wala nimo salmoti. Kasagaran naggamit ug gimugna nga DTI permit number ang peke nga raffle ug mohangyo ug personal nga detalye o fee.",
    },
    "hold_family": {
        "src": ["VER-128", "VER-134", "VER-135"],
        "en": "Do not send money or load urgently to a number that just texted you, even if it says it is family or an emergency. Hospital and \"new number\" texts are used to rush you.",
        "tl": "Huwag magpadala ng pera o load agad sa number na nag-text lang sa iyo, kahit sabihing kapamilya o emergency. Ginagamit ang \"nasa ospital\" at \"bagong number\" para madaliin ka.",
        "ceb": "Ayaw pagpadala ug kuarta o load dayon sa number nga nag-text lang nimo, bisan pa mag-ingon nga pamilya o emergency. Gigamit ang \"naa sa ospital\" ug \"bag-ong number\" aron madali-on ka.",
    },
    "safe_rule": {
        "src": ["VER-100", "VER-007", "VER-033"],
        "en": "This looks fine, but remember: banks, GCash and Maya never ask for your OTP or MPIN and never send links by SMS. When in doubt, check your transactions in the official app.",
        "tl": "Mukhang ayos ito, pero tandaan: hindi humihingi ng OTP o MPIN at hindi nagpapadala ng link sa SMS ang mga bangko, GCash at Maya. Kung nagdududa, i-check ang transactions sa official app.",
        "ceb": "Morag okay ni, apan hinumdomi: ang mga bangko, GCash ug Maya dili mohangyo sa imong OTP o MPIN ug dili mopadala ug link sa SMS. Kung naduha-duha, susiha ang transactions sa official app.",
    },
    # ---- reporting (shown for every Suspicious or Scam result)
    "report_inapp": {
        "src": ["VER-055", "VER-054"],
        "en": "If you sent money to a scammer, report it in GCash: Transactions > select the transaction > Get Help > Report as scam. GCash's Scam Protection page asks for reports to the police and GCash within 24 hours.",
        "tl": "Kung nakapagpadala ka na ng pera sa scammer, i-report sa GCash: Transactions > piliin ang transaction > Get Help > Report as scam. Ayon sa Scam Protection page ng GCash, mag-report sa pulis at sa GCash sa loob ng 24 oras.",
        "ceb": "Kung nakapadala na ka ug kuarta sa scammer, i-report sa GCash: Transactions > pilia ang transaction > Get Help > Report as scam. Matod sa Scam Protection page sa GCash, mo-report sa pulis ug sa GCash sulod sa 24 oras.",
    },
    "save_evidence": {
        "src": ["VER-070"],
        "en": "Take screenshots of the whole text: sender number or name, date and time, the full message, any link, and any bank or e-wallet account number.",
        "tl": "I-screenshot ang buong text: sender number o pangalan, petsa at oras, buong message, anumang link, at anumang bank o e-wallet account number.",
        "ceb": "I-screenshot ang tibuok nga text: sender number o ngalan, petsa ug oras, tibuok nga message, bisan unsang link, ug bisan unsang bank o e-wallet account number.",
    },
    "report_channels": {
        "src": ["VER-069", "VER-031", "VER-012"],
        "en": "Report the text: NTC Text Spam 1555 (ntcmis@ntc.gov.ph), CICC 1326 (cicc.gov.ph), PNP-ACG (cybercrime.gov.ph). Telcos: Globe 211, Smart 8888, DITO 185.",
        "tl": "I-report ang text: NTC Text Spam 1555 (ntcmis@ntc.gov.ph), CICC 1326 (cicc.gov.ph), PNP-ACG (cybercrime.gov.ph). Telco: Globe 211, Smart 8888, DITO 185.",
        "ceb": "I-report ang text: NTC Text Spam 1555 (ntcmis@ntc.gov.ph), CICC 1326 (cicc.gov.ph), PNP-ACG (cybercrime.gov.ph). Telco: Globe 211, Smart 8888, DITO 185.",
    },
    "bsp_bob": {
        "src": ["VER-146", "VER-045"],
        "en": "If your bank does not resolve your fraud complaint, report it to the BSP Online Buddy (BOB).",
        "tl": "Kung hindi naresolba ng bangko mo ang fraud complaint mo, i-report ito sa BSP Online Buddy (BOB).",
        "ceb": "Kung wala masulbad sa imong bangko ang imong fraud complaint, i-report kini sa BSP Online Buddy (BOB).",
    },
}

# ---------------------------------------------------------------- situations
SCENARIOS = {
    "money_not_received": {
        "title": {
            "en": "Money not received, \"sent by mistake\" or proof of payment",
            "tl": "Hindi natanggap na pera, \"nagkamali ng send\" o proof of payment",
            "ceb": "Wala madawat nga kuarta, \"nasayop ug send\" o proof of payment",
        },
        "steps": ["hold_money", "check_app", "verify_sender", "no_link", "sender_spoof", "report_inapp"],
    },
    "phishing": {
        "title": {"en": "Fake bank or e-wallet alert", "tl": "Pekeng alert ng bangko o e-wallet", "ceb": "Peke nga alert sa bangko o e-wallet"},
        "steps": ["no_link", "no_otp", "sender_spoof", "official_channel", "kill_switch", "report_inapp"],
    },
    "investment": {
        "title": {"en": "Investment or crypto offer", "tl": "Alok na investment o crypto", "ceb": "Tanyag nga investment o crypto"},
        "steps": ["sec_check", "pse_only", "too_good", "no_release_fee", "no_account_lending"],
    },
    "loan": {
        "title": {"en": "Online loan offer or threat", "tl": "Alok o banta tungkol sa online loan", "ceb": "Tanyag o hulga bahin sa online loan"},
        "steps": ["no_release_fee", "lender_check", "reference_threat", "no_apk", "no_link"],
    },
    "family": {
        "title": {"en": "\"New number\" or emergency money request", "tl": "\"Bagong number\" o emergency na hingi ng pera", "ceb": "\"Bag-ong number\" o emergency nga hangyo ug kuarta"},
        "steps": ["hold_family", "verify_sender", "report_inapp"],
    },
    "fee_prize_job": {
        "title": {"en": "Prize, job, or government text asking for a fee or link", "tl": "Text na premyo, trabaho o gobyerno na humihingi ng fee o link", "ceb": "Text nga premyo, trabaho o gobyerno nga mohangyo ug fee o link"},
        "steps": ["prize_check", "job_deposit", "no_release_fee", "gov_check", "no_link", "no_account_lending"],
    },
    "generic": {
        "title": {"en": "Suspicious text", "tl": "Kahina-hinalang text", "ceb": "Kadudahang text"},
        "steps": ["no_link", "no_release_fee", "official_channel"],
    },
    "safe": {
        "title": {"en": "Looks safe", "tl": "Mukhang ligtas", "ceb": "Murag luwas"},
        "steps": ["safe_rule"],
    },
}
REPORT_STEPS = ["save_evidence", "report_channels", "bsp_bob"]

# ---------------------------------------------------------------- detection
_NOT_RECEIVED = re.compile(
    r"(not received|didn'?t (receive|get)|did not (receive|get)|haven'?t (received|got)|never received|no money|nothing (came|arrived)"
    r"|(wala|walang|hindi|di|dili|wa|wala pa)\b.{0,30}(natanggap|pumasok|nadawat|dumating|nakita|na-?receive|nag-?receive)"
    r"|(natanggap|pumasok|nadawat|dumating)\b.{0,20}(hindi|wala|di pa|dili|wa pa))", re.I)
_ACCIDENTAL = re.compile(
    r"(accidentally sent|sent .{0,25}by mistake|wrong (transfer|send|number)|mistake(nly)? sent|nagkamali|nasayop|mali ang (send|padala)"
    r"|ibalik|pakibalik|pa-?balik|i-?refund|return (it|the money)|send back|kuhaa balik|ibalik)", re.I)
_FAMILY = re.compile(
    r"(new number|bagong number|bag-?o(ng)? number|number ko 'to|nawala (ang )?(phone|cellphone)|nawala akong|hospital|ospital|emergency|naaksidente)", re.I)
_ASK_MONEY = re.compile(r"(pa-?send|send ?(mo|ka|na)?|padala|pa-?load|pa-?gcash|pasend|send (money|me|ng)|magpadala|pagpadala|ipadala)", re.I)


_URL_OR_OTP = re.compile(r"(https?://|www\.|bit\.ly|\.(xyz|top|cc|online|site|co)\b|otp|mpin|password)", re.I)


def is_unverified_claim(text: str) -> bool:
    """True when the text only says money was sent but not received: not proof of a scam, not proof it is safe."""
    return bool(_NOT_RECEIVED.search(text)) and not _ACCIDENTAL.search(text) and not _URL_OR_OTP.search(text)


def pick_scenario(text: str, scam_type: str, verdict: str) -> str:
    """Choose the playbook for a message from its text and the detected scam type."""
    if _ACCIDENTAL.search(text) or _NOT_RECEIVED.search(text):
        return "money_not_received"
    if _FAMILY.search(text) and _ASK_MONEY.search(text):
        return "family"
    if verdict == "Safe":
        return "safe"
    by_type = {
        "Bank/E-Wallet Phishing": "phishing",
        "Investment/Crypto": "investment",
        "Online Loan": "loan",
        "Fake Payment/Send-Money": "money_not_received",
        "Non-Finance Scam": "fee_prize_job",
    }
    return by_type.get(scam_type, "generic")


@lru_cache(maxsize=1)
def _source_table() -> pd.DataFrame:
    return pd.read_csv(SOURCES_PATH, encoding="utf-8-sig").set_index("ID")


def _resolve(ids: list[str]) -> list[dict]:
    table = _source_table()
    out, seen = [], set()
    for i in ids:
        if i in seen or i not in table.index:
            continue
        seen.add(i)
        row = table.loc[i]
        out.append({"id": i, "org": row["Source_organization"], "url": row["Source_URL"]})
    return out


def build_advice(text: str, scam_type: str, verdict: str, language: str = "English") -> dict:
    """Return {"scenario", "title", "steps": [{text, sources}], "report": [...], "sources": [...]}."""
    lang = LANG_KEYS.get(language, "en")
    key = pick_scenario(text, scam_type, verdict)
    scenario = SCENARIOS[key]
    step_keys = list(scenario["steps"])
    report_keys = [] if key == "safe" else REPORT_STEPS

    def render(k):
        s = STEPS[k]
        return {"text": s[lang], "ids": s["src"]}

    steps = [render(k) for k in step_keys]
    report = [render(k) for k in report_keys]
    all_ids = [i for s in steps + report for i in s["ids"]]
    return {"scenario": key, "title": scenario["title"][lang], "steps": steps, "report": report,
            "sources": _resolve(all_ids)}
