"""Borrower Improve tab: scenario simulator and goal mode.
Only things a borrower controls are changed (card use, debt-to-income, loan amount).
The list comes from config\\features_lc.json. FICO, age and dependents are never advised.
Every scenario score comes from running lc_engine.score on the changed profile.
No hand-written point formulas are used anywhere in this file.
"""
import json
import zlib
from pathlib import Path

import pandas as pd
import streamlit as st

from src import lc_engine, lc_score
from src.modules import borrower_score

NAME = "Improve"
ENABLED = True

FEATURES_FILE = Path(__file__).resolve().parent.parent.parent / "config" / "features_lc.json"


def md(text):
    """Escape $ so Streamlit does not read dollar amounts as math."""
    return text.replace("$", "\\$")


def load_actions():
    with open(FEATURES_FILE) as f:
        return json.load(f)["actions"]


def fmt(value, kind):
    if kind == "percent":
        return f"{value:.0f}%"
    if kind == "dollars":
        return f"${value:,.0f}"
    return f"{value:g}"


def step_unit(a):
    if a["mode"] == "pct":
        return "%"
    if a["format"] == "percent":
        return " points"
    return ""


def next_value(v, a):
    if a["mode"] == "pct":
        nv = v * (1 + a["step"] / 100.0)
    else:
        nv = v + a["step"]
    if a["step"] < 0:
        nv = max(nv, a.get("floor", 0))
    if a["key"] == "loan_amnt":
        nv = round(nv / 50.0) * 50.0
        nv = max(nv, a.get("floor", 0))
    else:
        nv = round(nv, 1)
    return nv


def value_path(profile, a):
    """Values after 0, 1, 2 ... steps. Stops at the floor or the step limit."""
    vals = [float(profile[a["key"]])]
    for _ in range(a["max_steps"]):
        nv = next_value(vals[-1], a)
        if (nv - vals[-1]) * a["step"] <= 1e-9:      # no move in the right direction
            break
        vals.append(nv)
    return vals


def score_for(profile, changes, cfg):
    """Fresh prediction from the shared engine for the profile with the changes applied."""
    p = dict(profile)
    p.update(changes)
    r = lc_engine.score(p)
    return lc_score.risk_to_score(r["pd"], cfg), r["pd"]


def run(profile, ctx):
    cfg = lc_score.load_config()
    actions = load_actions()
    paths = {a["key"]: value_path(profile, a) for a in actions}
    base_score, base_risk = score_for(profile, {}, cfg)
    tables = {}
    best_gain = {}
    for a in actions:
        k = a["key"]
        rows = []
        for n in range(1, len(paths[k])):
            s, r = score_for(profile, {k: paths[k][n]}, cfg)
            rows.append({
                "Step": n,
                "New value": fmt(paths[k][n], a["format"]),
                "New score": s,
                "Points gained": s - base_score,
                "Estimated default risk": f"{r * 100:.1f}%",
            })
        tables[k] = rows
        best_gain[k] = max([r["Points gained"] for r in rows], default=0)
    return {
        "profile": profile,
        "cfg": cfg,
        "actions": actions,
        "paths": paths,
        "tables": tables,
        "best_gain": best_gain,
        "base_score": base_score,
        "base_risk": base_risk,
        "rules": borrower_score.load_rules(),
    }


def plan_for_goal(profile, actions, paths, target, base_score, cfg):
    """Add one step at a time (the one that raises the score most) until the target is met.
    Then remove steps that are not needed to keep the same final score. Changes are trimmed
    in the order listed in features_lc.json (hardest first: card use, debt-to-income, then
    loan amount), so what is left is as easy as possible."""
    steps = {a["key"]: 0 for a in actions}

    def changes(s):
        return {k: paths[k][n] for k, n in s.items() if n > 0}

    score = base_score
    while score < target:
        best = None
        for a in actions:
            k = a["key"]
            if steps[k] >= len(paths[k]) - 1:
                continue
            trial = dict(steps)
            trial[k] += 1
            s, _ = score_for(profile, changes(trial), cfg)
            if best is None or s > best[0]:
                best = (s, k)
        if best is None:
            break
        steps[best[1]] += 1
        score = best[0]
    # Trim: undo steps that are not needed to keep the same final score.
    for a in actions:
        k = a["key"]
        while steps[k] > 0:
            trial = dict(steps)
            trial[k] -= 1
            s, _ = score_for(profile, changes(trial), cfg)
            if s >= score:
                steps = trial
            else:
                break
    return steps, score


def _slider_key(profile, key):
    """One slider key per profile, so a new assessment starts again from its own values."""
    sig = zlib.crc32(json.dumps(profile, sort_keys=True, default=str).encode())
    return f"imp_{sig}_{key}"


def _scenario_tab(result):
    profile = result["profile"]
    cfg = result["cfg"]
    actions = result["actions"]
    paths = result["paths"]
    base = result["base_score"]
    base_risk = result["base_risk"]
    rules = result["rules"]

    st.write(
        "Pick a different value for one or more of the things you control. "
        "The model is run again on the changed profile and compared with your starting point."
    )

    testable = [a for a in actions if len(paths[a["key"]]) > 1]
    for a in actions:
        if len(paths[a["key"]]) < 2:
            st.caption(md(f"{a['label']}: already at the lowest level we can test."))
    if not testable:
        st.info("None of these can go lower, so there is nothing to test here.")
        return

    slider_keys = [_slider_key(profile, a["key"]) for a in testable]

    def reset_sliders():
        for sk in slider_keys:
            st.session_state[sk] = 0

    changes = {}
    moved = []
    for a, sk in zip(testable, slider_keys):
        k = a["key"]
        vals = paths[k]
        st.session_state.setdefault(sk, 0)                # start (and reset) at the original value
        n = st.select_slider(
            md(f"{a['label']} (now {fmt(vals[0], a['format'])})"),
            options=list(range(len(vals))),
            format_func=lambda i, vals=vals, a=a: fmt(vals[i], a["format"]),
            key=sk,
            help=a["note"],
        )
        if n > 0:
            changes[k] = vals[n]
            moved.append(f"{a['label']}: {fmt(vals[0], a['format'])} to {fmt(vals[n], a['format'])}")

    st.button("Reset to my original profile", key="imp_reset", on_click=reset_sliders,
              disabled=not changes)

    s, r = score_for(profile, changes, cfg)

    st.markdown("**Starting point compared with your scenario**")
    comp = pd.DataFrame({
        "": ["Starting point", "Scenario", "Difference"],
        "Score": [str(base), str(s), f"{s - base:+d}"],
        "Band": [lc_score.band_of(base, cfg), lc_score.band_of(s, cfg), ""],
        "Estimated default risk": [
            f"{base_risk * 100:.1f}%",
            f"{r * 100:.1f}%",
            f"{(r - base_risk) * 100:+.1f} points",
        ],
        "Suggested decision": [
            borrower_score.decide(base_risk, rules),
            borrower_score.decide(r, rules),
            "",
        ],
    })
    st.dataframe(comp, hide_index=True)

    if moved:
        st.markdown("**Changes in this scenario**")
        for line in moved:
            st.markdown(md(f"- {line}"))
        if s == base:
            st.caption(
                "These changes did not move the score. Scores move in small jumps, "
                "so a bigger change may be needed."
            )
    else:
        st.caption("No slider has been moved yet, so the scenario matches your starting point.")

    st.caption(
        "Estimates from the model, not a guarantee of any score or lending decision. "
        "The suggested decision uses the same assumed rule as your result page."
    )


def _goal_tab(result):
    profile = result["profile"]
    cfg = result["cfg"]
    actions = result["actions"]
    paths = result["paths"]
    base = result["base_score"]

    mins = sorted(b["min"] for b in cfg["bands"])
    above = [m for m in mins if m > base]
    default_target = above[0] if above else min(base + 25, 900)
    target = st.number_input(
        "Target score", min_value=300, max_value=900, value=int(default_target), step=5, key="imp_goal"
    )
    st.caption(f"A score of {int(target)} is in the '{lc_score.band_of(int(target), cfg)}' band.")
    if target <= base:
        st.success("You are already at or above this score.")
        return

    steps, final = plan_for_goal(profile, actions, paths, int(target), base, cfg)
    used = [a for a in actions if steps[a["key"]] > 0]
    if final >= target:
        st.success(f"In the model, these changes could take you to about {final}.")
    else:
        st.warning(
            f"In the model, the most these three changes can do is about {final}, not {int(target)}. "
            "Reaching it would need a stronger credit record over time."
        )
    for a in used:
        k = a["key"]
        n = steps[k]
        st.markdown(md(
            f"- **{a['label']}:** {fmt(paths[k][0], a['format'])} to {fmt(paths[k][n], a['format'])}. "
            f"{a['note']}"
        ))
    if not used:
        st.write("No change available in these three areas.")
    st.caption(
        "This is one possible model scenario, not a guaranteed route to your target. It adds the change "
        "that helps most, one step at a time, until the target is met in the model, then drops changes "
        "that add no points. Other combinations may work too."
    )


def _steps_tab(result):
    actions = result["actions"]
    paths = result["paths"]
    ranked = sorted(actions, key=lambda a: -result["best_gain"][a["key"]])
    for a in ranked:
        k = a["key"]
        st.markdown(md(f"#### {a['label']}"))
        st.caption(a["note"])
        rows = result["tables"][k]
        if not rows:
            st.write("You are already at the lowest level we can test for this one.")
            continue
        st.write(
            f"Now: {fmt(paths[k][0], a['format'])}. "
            f"Best result: {result['best_gain'][k]:+d} points."
        )
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption(
        "Scores move in small jumps, so a step can show 0 points and the next one more. "
        "That is how the calibrated model works."
    )


def render(result):
    st.subheader("Improve your score")
    st.caption(
        "We only test things you can change yourself: card use, debt-to-income and loan amount. "
        "We never suggest changing your FICO score directly, your age or your dependents. "
        "Every new score comes from running the same model again on the changed profile. "
        "These are estimates, not a promise. US-style estimate built on Lending Club loans, not a CIBIL score."
    )

    cfg = result["cfg"]
    base = result["base_score"]
    st.markdown("**Your starting point**")
    m1, m2, m3 = st.columns(3)
    m1.metric("CreditPilot score", base)
    m2.metric("Band", lc_score.band_of(base, cfg))
    m3.metric("Estimated default risk", f"{result['base_risk'] * 100:.1f}%")

    tab1, tab2, tab3 = st.tabs(["Try a scenario", "Goal mode", "Step-by-step results"])
    with tab1:
        _scenario_tab(result)
    with tab2:
        _goal_tab(result)
    with tab3:
        _steps_tab(result)