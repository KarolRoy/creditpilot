"""Borrower Scam checker tab: reads a written description (or pasted message) and flags scam warning signs."""
import re

import streamlit as st

NAME = "Scam checker"
ENABLED = True

# weight 3 = critical, 2 = serious, 1 = warning sign
FLAGS = {
    "upfront_fee": {
        "weight": 3,
        "label": "Asks you to pay a fee before you get the money",
        "question": "They asked me to pay a fee, deposit or insurance BEFORE the loan is paid out",
        "advice": "Real lenders take fees out of the loan or add them to repayments. They do not ask you to send money first.",
    },
    "odd_payment": {
        "weight": 3,
        "label": "Wants payment by gift card, crypto, wire or a personal account",
        "question": "They asked me to pay by gift card, crypto, wire transfer, cash app or to a personal account",
        "advice": "These payments cannot be traced or reversed. Legitimate lenders do not ask for them.",
    },
    "secret_codes": {
        "weight": 3,
        "label": "Asks for OTP, PIN, password, CVV or ID numbers",
        "question": "They asked for my OTP, PIN, password, card CVV or government ID number",
        "advice": "Never share these. A lender needs your ID only through a secure application, never over chat.",
    },
    "remote_access": {
        "weight": 3,
        "label": "Wants remote access to your phone or computer",
        "question": "They asked me to install an app (AnyDesk, TeamViewer, etc.) or share my screen",
        "advice": "This gives them control of your bank apps. Refuse and end the conversation.",
    },
    "guaranteed": {
        "weight": 2,
        "label": "Promises guaranteed approval or no credit check",
        "question": "They promised guaranteed approval or 'no credit check'",
        "advice": "Real lenders always assess risk before approving. A guarantee before any check is a classic scam line.",
    },
    "pressure": {
        "weight": 2,
        "label": "Pressures you to act quickly",
        "question": "They are pressuring me to decide within hours or say the offer expires today",
        "advice": "Scammers rush you so you cannot think or check. A real offer will still be there tomorrow.",
    },
    "no_licence": {
        "weight": 2,
        "label": "Lender cannot be verified as registered or licensed",
        "question": "I cannot find this lender in an official register, or they have no real address or website",
        "advice": "Look the lender up on the official regulator register yourself, not through links they send.",
    },
    "no_agreement": {
        "weight": 2,
        "label": "No written loan agreement or clear terms",
        "question": "They will not give me a written agreement showing the rate, fees and repayment schedule",
        "advice": "Never accept a loan without a written agreement you have read in full.",
    },
    "unsolicited": {
        "weight": 1,
        "label": "Offer came to you unasked, or through chat apps",
        "question": "The offer reached me unasked (call, SMS, WhatsApp, Telegram or social media)",
        "advice": "Be extra careful with loan offers you did not apply for.",
    },
    "rate_low": {
        "weight": 2,
        "label": "Interest rate looks too good to be true",
        "question": None,
        "advice": "An unusually low rate is bait. Compare with offers from known lenders.",
    },
    "rate_high": {
        "weight": 1,
        "label": "Very high interest rate (above 36% a year)",
        "question": None,
        "advice": "Rates this high are typical of predatory or payday-style loans, even when not a scam.",
    },
}

CHECK_IDS = [k for k, v in FLAGS.items() if v["question"]]

# (flag, regex, skip if the phrase is negated, e.g. "they did not ask for my OTP")
TEXT_PATTERNS = [
    ("upfront_fee",
     r"\b(processing|advance|insurance|registration|release|verification|activation|clearance|legal|stamp duty|documentation|file) (fee|fees|charges?)\b"
     r"|\b(security|refundable|advance) deposit\b"
     r"|\bup-?front\b"
     r"|\bpay(ing)? (a |the )?(fee|fees|deposit|charges?|money|amount) (first|before|in advance)\b"
     r"|\basked (me )?(to )?(pay|send|transfer|deposit)\b[^.]{0,40}(fee|fees|charges?|deposit|money|amount|insurance|₹|rs\.? ?\d|\$ ?\d)",
     True),
    ("odd_payment",
     r"gift ?cards?|bitcoin|crypto(currency)?|\busdt\b|western union|moneygram|wire transfer|cash ?app|\bupi\b"
     r"|personal (bank )?account|(agent|individual|someone|stranger)'?s? (bank )?account",
     True),
    ("secret_codes",
     r"\botp\b|one[- ]time password|verification code|\bcvv\b|\bcvc\b|\bpin\b|password|\bssn\b|social security"
     r"|aadhaar|aadhar|\bpan (card|number)\b|card number|net ?banking (id|details|login)",
     True),
    ("remote_access",
     r"anydesk|teamviewer|quick ?support|rustdesk|airdroid|remote (access|control)|screen ?shar(e|ing)|\bapk\b",
     True),
    ("guaranteed",
     r"guaranteed|100% (approval|approved)|no credit check|without (a |any )?(credit|cibil) check|no cibil"
     r"|bad credit (is )?(ok|accepted)|instant approval|definitely (get|be) approved|sure (to get|approval)"
     r"|without (any )?(documents|income proof|collateral|verification)|no documents",
     False),
    ("pressure",
     r"act now|limited time|expires? (today|soon|tonight)|offer (ends|expires|valid)|today only|last chance|right now"
     r"|within \d+ ?(hours?|hrs?|minutes?|mins?)|\burgent(ly)?\b|hurry|immediately|\basap\b|(by|before) (tonight|end of (the )?day)"
     r"|only \d+ (slots|spots) left|don'?t (miss|delay)",
     True),
    ("unsolicited",
     r"whatsapp|telegram|instagram|facebook|social media|\bdm me\b|text me|\bsms\b|unknown number|out of the blue"
     r"|(called|messaged|texted|contacted|emailed|msg'?d) me|(didn'?t|did not|never) apply|unsolicited",
     False),
    ("no_licence",
     r"not (registered|licen[cs]ed|verified|listed|rbi|an? nbfc)|unregistered|no (licen[cs]e|website|address|office|registration)"
     r"|(can'?t|cannot|couldn'?t|could not) (find|verify)|fake (website|company|app)",
     False),
    ("no_agreement",
     r"(won'?t|will not|refus\w+|didn'?t|did not|no one|nobody) (give|send|provide|share|show)\b[^.]{0,30}(agreement|contract|terms|paperwork|in writing)"
     r"|no (written )?(agreement|contract|paperwork)|nothing in writing|verbal(ly)? only|hidden (charges|fees)",
     False),
]

NEGATION = re.compile(
    r"\b(not|never|no|don'?t|do not|didn'?t|did not|without|wasn'?t|won'?t|neither|nor)\b|n't\b", re.I
)
CUR = r"(?<![a-z])(?:₹|rs\.?|inr|\$|usd)\s?"
UPFRONT_CUE = re.compile(
    r"\b(first|before|advance|up-?front|prior|release|unlock|to (get|receive|process|activate|clear|approve))\b", re.I
)


def md(text):
    """Escape $ so Streamlit does not read dollar amounts as math."""
    return text.replace("$", "\\$")


def _negated(text, start):
    """True if the phrase sits in a clause like 'they did not ask for ...'."""
    before = text[max(0, start - 35):start]
    clause = re.split(r"[.;,!?\n]|\bbut\b|\band\b|\bthen\b", before, flags=re.I)[-1]
    return bool(NEGATION.search(clause))


def find_in_text(text):
    """Return {flag_id: [matched phrases]} from the written description."""
    found = {}
    for fid, pattern, check_neg in TEXT_PATTERNS:
        for m in re.finditer(pattern, text, re.I):
            if check_neg and _negated(text, m.start()):
                continue
            snippet = m.group(0).strip()
            seen = found.setdefault(fid, [])
            if snippet.lower() not in [s.lower() for s in seen] and len(seen) < 2:
                seen.append(snippet)
    return {k: v for k, v in found.items() if v}


def extract_fee(text):
    """Pull a money amount that sits next to fee/deposit/pay words. Returns (amount, label) or None."""
    num = r"(\d[\d,]*(?:\.\d+)?)"
    m = re.search(
        r"\b(?:fee|fees|charges?|deposit|insurance|pay|send|transfer)\b[^.\d₹$]{0,40}(" + CUR + r")" + num,
        text, re.I,
    )
    if not m:
        m = re.search(
            r"(" + CUR + r")" + num + r"[^.]{0,30}\b(?:fee|fees|charges?|deposit|insurance)\b",
            text, re.I,
        )
    if not m:
        return None
    sym = m.group(1).strip()
    label = sym if sym in ("₹", "$") else sym.upper().rstrip(".") + " "
    try:
        return float(m.group(2).replace(",", "")), label
    except ValueError:
        return None


def extract_rate(text):
    """Pull an interest rate (% a year) from the text. Monthly rates are converted to yearly."""
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s?(?:%|percent|per ?cent)", text, re.I):
        window = text[max(0, m.start() - 40): m.end() + 30].lower()
        if not re.search(r"interest|rate|roi|p\.?a\b|per annum|a year|yearly|annual|month|apr", window):
            continue
        value = float(m.group(1))
        if re.search(r"per month|a month|monthly|/month|p\.?m\b", window):
            value *= 12
        return value
    return None


def evaluate(text, checks, fee, apr):
    """Return {flag_id: [reasons]} from the description, ticked boxes and numbers."""
    text = (text or "").replace("’", "'")
    hits = {}

    def add(fid, why):
        lst = hits.setdefault(fid, [])
        if why not in lst:
            lst.append(why)

    for fid, snippets in find_in_text(text).items():
        for s in snippets:
            add(fid, f'you mentioned "{s}"')

    found_fee = extract_fee(text)
    if found_fee and UPFRONT_CUE.search(text):
        amount, label = found_fee
        add("upfront_fee", f"you mentioned paying {label}{amount:,.0f} before getting the loan")

    for fid, ticked in checks.items():
        if ticked:
            add(fid, "you ticked this")
    if fee > 0:
        add("upfront_fee", f"they asked for {fee:,.0f} before paying out")

    rate = apr if apr > 0 else extract_rate(text)
    if rate is not None:
        if rate < 3:
            add("rate_low", f"{rate:g}% a year is far below normal loan rates")
        elif rate > 36:
            add("rate_high", f"{rate:.0f}% a year")
    return hits


def verdict(hits):
    points = sum(FLAGS[f]["weight"] for f in hits)
    critical = any(FLAGS[f]["weight"] >= 3 for f in hits)
    if critical or points >= 4:
        return "red", points
    if points >= 2:
        return "orange", points
    if points >= 1:
        return "yellow", points
    return "green", points


def run(profile, ctx):
    return {}


def render(result):
    st.subheader("Scam checker")
    st.caption(
        "Describe the offer in your own words, or paste the message. We pick out the warning signs for you. "
        "Nothing you type here is saved. This is a rule-based check, not a guarantee either way."
    )

    text = st.text_area(
        "What happened? Describe the offer or paste what the lender sent",
        key="sc_text", height=160,
        placeholder=(
            "e.g. Someone messaged me on WhatsApp offering a loan with no credit check. "
            "They want a ₹5,000 processing fee first and asked for my OTP..."
        ),
    )
    st.caption("Press Ctrl+Enter or click outside the box to run the check.")

    with st.expander("Add anything we missed (optional)"):
        st.markdown("#### Tick everything that applies")
        checks = {}
        for fid in CHECK_IDS:
            checks[fid] = st.checkbox(FLAGS[fid]["question"], key=f"sc_{fid}")

        st.markdown("#### Numbers from the offer")
        c1, c2 = st.columns(2)
        fee = c1.number_input(
            "Fee they want before paying out", min_value=0.0, value=0.0, step=50.0, key="sc_fee"
        )
        apr = c2.number_input(
            "Interest rate offered (% a year, 0 if unknown)",
            min_value=0.0, max_value=300.0, value=0.0, step=0.5, key="sc_apr",
        )

    entered = bool((text or "").strip()) or any(checks.values()) or fee > 0 or apr > 0
    st.markdown("---")
    if not entered:
        st.info("Describe the offer above and the warning signs will show up here.")
    else:
        hits = evaluate(text, checks, float(fee), float(apr))
        level, points = verdict(hits)

        if level == "red":
            st.error("Very likely a scam or a predatory offer. Do not pay anything or share any codes.")
        elif level == "orange":
            st.warning("Suspicious. Several warning signs. Verify the lender independently before going on.")
        elif level == "yellow":
            st.warning("One warning sign found. Be careful and double-check the lender.")
        else:
            st.success(
                "No red flags found in what you entered. This does not prove the offer is safe, "
                "so still verify the lender."
            )
            if (text or "").strip():
                st.caption(
                    "Tip: add details like who contacted you, what they asked for, any amounts, "
                    "and whether they gave you a written agreement."
                )

        if hits:
            st.markdown("#### Red flags found")
            for fid in sorted(hits, key=lambda f: -FLAGS[f]["weight"]):
                f = FLAGS[fid]
                why = "; ".join(hits[fid])
                st.markdown(md(f"- **{f['label']}** ({why}). {f['advice']}"))

    with st.expander("What to do if you think it is a scam"):
        st.markdown(
            "- Stop replying. Do not pay, and do not share OTPs, PINs, passwords or ID numbers.\n"
            "- If you already paid or shared details, call your bank at once using the number on your card.\n"
            "- Find the lender's official contact details yourself and ask them if the offer is real.\n"
            "- Report it. India: cybercrime.gov.in or helpline 1930. US: reportfraud.ftc.gov."
        )