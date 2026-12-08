"""
Score maths: turns a default probability into a 300-900 score and a band.
Settings live in config/score_bands.json (created automatically if missing).
Used by calibrate.py now and by the app later.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "score_bands.json"

DEFAULT_CONFIG = {
    "base_score": 650,
    "base_odds": 30,
    "pdo": 50,
    "min_score": 300,
    "max_score": 900,
    "prob_floor": 0.001,
    "prob_ceiling": 0.999,
    "bands": [
        {"min": 750, "name": "Excellent", "risk": "Very low risk"},
        {"min": 700, "name": "Good", "risk": "Low risk"},
        {"min": 650, "name": "Fair", "risk": "Medium risk"},
        {"min": 550, "name": "Poor", "risk": "High risk"},
        {"min": 300, "name": "Very Poor", "risk": "Very high risk"},
    ],
}


def get_config():
    """Read the settings file (create it with defaults if it does not exist)."""
    if not CONFIG_PATH.exists():
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
    with open(CONFIG_PATH) as f:
        return json.load(f)


def score(prob):
    """
    Default probability (0 to 1) -> score (300 to 900).
    Works for one number or many. Higher risk always gives a lower score.
    Design choice, NOT the official CIBIL formula.
    """
    cfg = get_config()
    p = np.clip(np.asarray(prob, dtype=float), cfg["prob_floor"], cfg["prob_ceiling"])
    odds_good = (1.0 - p) / p
    points_per_doubling = cfg["pdo"] / np.log(2)
    raw = cfg["base_score"] + points_per_doubling * np.log(odds_good / cfg["base_odds"])
    out = np.clip(np.round(raw), cfg["min_score"], cfg["max_score"]).astype(int)
    return int(out) if out.ndim == 0 else out


def band(value):
    """Score -> {'name': ..., 'risk': ...} using the bands in the settings file."""
    cfg = get_config()
    bands = sorted(cfg["bands"], key=lambda b: b["min"], reverse=True)
    for b in bands:
        if value >= b["min"]:
            return {"name": b["name"], "risk": b["risk"]}
    return {"name": bands[-1]["name"], "risk": bands[-1]["risk"]}