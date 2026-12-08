"""
Advice module: tries realistic changes to the user's profile, re-scores each
one with the model, and ranks them by points gained. Also has a goal mode that
searches for a set of changes that reaches a target score.
Only actions listed in config/features.json are ever tried.
"""
import json

import streamlit as st

from src import engine
from src.scoring import score as to_score

NAME = "Improve"
ENABLED = True  # set False to switch this module off safely

CONFIG_PATH = engine.ROOT / "config" / "features.json"

# Safety guard: these can never be suggested, even if added to the config.
FORBIDDEN = {"age", "dependents"}


def _load_actions():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        actions = json.load(f)["actions"]
    return [a for a in actions if a["key"] not in FORBIDDEN]


def _apply(profile, a, n):
    """Copy of the profile with action 'a' applied n steps, or None if it
    would not change anything in the intended direction."""
    cur = profile[a["key"]]
    if a["mode"] == "pct":
        new = cur * (1 + a["step"] * n / 100.0)
    else:
        new = cur + a["step"] * n
    if a["step"] < 0:
        new = max(new, a.get("floor", 0))
        if new >= cur:
            return None
    else:
        if new <= cur:
            return None
    if a["format"] == "count":
        new = int(round(new))
    else:
        new = round(float(new), 1)
    p = dict(profile)
    p[a["key"]] = new
    return p


def _eval(profile, ctx):
    """Return (score, probability) for a profile."""
    prob = engine.predict_prob(profile, ctx)
    return to_score(prob), prob


def _best_steps(profile, ctx, base_score, actions):
    """For each action, the largest realistic change that still gains points."""
    found = []
    for a in actions:
        best = None
        for n in range(1, a["max_steps"] + 1):
            p = _apply(profile, a, n)
            if p is None:
                break
            s, _ = _eval(p, ctx)
            gain = int(s - base_score)
            if gain > 0 and (best is None or gain > best["gain"]):
                best = {
                    "label": a["label"],
                    "note": a["note"],
                    "fmt": a["format"],
                    "takes_time": a["takes_time"],
                    "old": profile[a["key"]],
                    "new": p[a["key"]],
                    "gain": gain,
                    "from": int(base_score),
                    "to": int(s),
                }
        if best:
            found.append(best)
    found.sort(key=lambda d: d["gain"], reverse=True)
    return found


def _goal_plan(profile, ctx, base_score, base_prob, target, actions):
    """Greedy search: keep making the single best change until the target is
    reached or nothing helps any more."""
    current = dict(profile)
    steps = {a["key"]: 0 for a in actions}
    score_now, prob_now = base_score, base_prob

    for _ in range(60):
        if score_now >= target:
            break
        best = None
        for a in actions:
            n = steps[a["key"]] + 1
            if n > a["max_steps"]:
                continue
            p = _apply(profile, a, n)
            if p is None:
                continue
            trial = dict(current)
            trial[a["key"]] = p[a["key"]]
            s, pr = _eval(trial, ctx)
            if pr < prob_now and (best is None or pr < best[1]):
                best = (s, pr, a, n, trial)
        if best is None:
            break
        score_now, prob_now, chosen, n, current = best
        steps[chosen["key"]] = n

    changes = []
    for a in actions:
        if steps[a["key"]] > 0:
            changes.append(
                {
                    "label": a["label"],
                    "fmt": a["format"],
                    "takes_time": a["takes_time"],
                    "old": profile[a["key"]],
                    "new": current[a["key"]],
                }
            )
    return {
        "target": int(target),
        "final": int(score_now),
        "reached": score_now >= target,
        "changes": changes,
    }


def run(profile, ctx):
    actions = _load_actions()
    base_score, base_prob = _eval(profile, ctx)

    default_target = int(round(min(900, base_score + 50) / 10.0) * 10)
    target = int(st.session_state.get("goal_target", default_target))

    top = _best_steps(profile, ctx, base_score, actions)[:3]

    if base_score >= target:
        goal = {"already": True, "target": target, "final": int(base_score)}
    else:
        goal = _goal_plan(profile, ctx, base_score, base_prob, target, actions)
        goal["already"] = False

    return {
        "score": int(base_score),
        "top": top,
        "goal": goal,
        "default_target": default_target,
    }


def _fmt(kind, value):
    if kind == "percent":
        return f"{value:.0f}%"
    if kind == "rupees":
        return f"₹{value:,.0f}"
    return str(int(value))


def _change_line(c):
    tag = " *(takes time)*" if c["takes_time"] else ""
    return f"- **{c['label']}**{tag}: {_fmt(c['fmt'], c['old'])} → {_fmt(c['fmt'], c['new'])}"


def render(result):
    st.subheader("Top actions to improve your score")
    if not result["top"]:
        st.info(
            "No realistic change to the things you control would raise your "
            "estimated score. Your profile is already strong in these areas."
        )
    for i, t in enumerate(result["top"], 1):
        tag = " *(takes time)*" if t["takes_time"] else ""
        st.markdown(
            f"**{i}. {t['label']}**{tag}  \n"
            f"{_fmt(t['fmt'], t['old'])} → {_fmt(t['fmt'], t['new'])}: "
            f"about **+{t['gain']} points** (score {t['from']} → {t['to']})  \n"
            f"{t['note']}"
        )

    st.divider()
    st.subheader("Goal mode")
    st.slider(
        "Target score",
        min_value=300,
        max_value=900,
        value=result["default_target"],
        step=10,
        key="goal_target",
    )

    goal = result["goal"]
    if goal["already"]:
        st.success(f"You are already at {goal['final']}, which meets this target.")
    elif goal["reached"]:
        st.success(f"Target {goal['target']} is reachable with these changes:")
        for c in goal["changes"]:
            st.markdown(_change_line(c))
    else:
        st.warning(
            f"Target {goal['target']} is not reachable with realistic changes. "
            f"The best the plan reaches is about {goal['final']}."
        )
        for c in goal["changes"]:
            st.markdown(_change_line(c))

    st.caption(
        "These are estimates from the model, not guarantees. Only things you can "
        "actually change are suggested. Age and dependents are never suggested."
    )