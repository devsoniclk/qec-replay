"""Drift and hot-detector analysis across recorded sessions."""
from __future__ import annotations
import math
from statistics import median
from typing import Dict, List


def rates(s: Dict) -> List[float]:
    return [f / s["shots"] for f in s["fires"]]


def _pool(sessions: List[Dict]) -> Dict:
    n = len(sessions[0]["fires"])
    return {"shots": sum(s["shots"] for s in sessions), "fires": [sum(s["fires"][i] for s in sessions) for i in range(n)]}


def drift(baseline: List[Dict], current: Dict, alpha: float = 0.01) -> List[Dict]:
    """Two-proportion z-test per detector, Bonferroni corrected. Returns drifted detectors."""
    if not baseline:
        return []
    b = _pool(baseline)
    n = len(current["fires"])
    if len(b["fires"]) != n:
        raise ValueError("detector count differs from baseline")
    z_crit = _z_for(alpha / n)
    out = []
    for i in range(n):
        p1, n1 = b["fires"][i] / b["shots"], b["shots"]
        p2, n2 = current["fires"][i] / current["shots"], current["shots"]
        p = (b["fires"][i] + current["fires"][i]) / (n1 + n2)
        se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0
        if se and abs(p2 - p1) / se > z_crit:
            out.append({"detector": i, "baseline": round(p1, 5), "current": round(p2, 5), "z": round((p2 - p1) / se, 2)})
    return out


def _z_for(two_sided_alpha: float) -> float:
    """Inverse normal tail by bisection (no scipy)."""
    lo, hi = 0.0, 40.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if math.erfc(mid / math.sqrt(2)) > two_sided_alpha:
            lo = mid
        else:
            hi = mid
    return hi


def hot(session: Dict, factor: float = 3.0) -> List[Dict]:
    r = rates(session)
    m = median(r)
    if m == 0:
        return [{"detector": i, "rate": x} for i, x in enumerate(r) if x > 0.05]
    return [{"detector": i, "rate": round(x, 5), "x_median": round(x / m, 1)} for i, x in enumerate(r) if x > factor * m]
