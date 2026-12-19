"""One comparable score per interview, with how sure we can be about it.

Each expectation point of the role's criteria is one observation: did the candidate demonstrate it? The
model judges single points against quoted words; the arithmetic here is fixed. With so few points per
interview a bare percentage would overstate what is known, so the score is the mean of a Beta posterior
(uniform prior) and is shown with its 80% credible interval.
"""

import math

CREDIT = {"supported": 1.0, "partial": 0.5, "incorrect": 0.0}
# Shown once a follow-up pointed the way, a point counts for less than when volunteered.
PROMPTED = 0.75
# Below this there is too little to compare candidates on.
MIN_POINTS = 4
_STEPS = 2000


def point_credits(points: int, findings: list[dict], turns: list[dict]) -> list[float]:
    """Credit for every expectation point of one question that was reached. Silence earns nothing."""
    order = {turn.get("id"): index for index, turn in enumerate(turns)}
    first_follow_up = next((i for i, turn in enumerate(turns) if turn.get("followUp")), len(turns))
    found = {finding["point"]: finding for finding in findings}
    credits = []
    for point in range(1, points + 1):
        finding = found.get(point)
        credit = CREDIT[finding["result"]] if finding else 0.0
        if finding and order.get(finding["turnId"], 0) > first_follow_up:
            credit *= PROMPTED
        credits.append(credit)
    return credits


def estimate(credits: list[float]) -> dict | None:
    if len(credits) < MIN_POINTS:
        return None
    alpha = 1 + sum(credits)
    beta = 1 + len(credits) - sum(credits)
    low, high = _quantiles(alpha, beta, (0.1, 0.9))
    return {
        "value": round(100 * alpha / (alpha + beta)),
        "low": round(100 * low),
        "high": round(100 * high),
        "points": len(credits),
    }


def _quantiles(alpha: float, beta: float, wanted: tuple[float, ...]) -> list[float]:
    """Numerical, to avoid a scientific library for two numbers. Valid for alpha, beta >= 1."""
    xs = [(i + 0.5) / _STEPS for i in range(_STEPS)]
    density = [math.exp((alpha - 1) * math.log(x) + (beta - 1) * math.log1p(-x)) for x in xs]
    total = sum(density)
    results, running, remaining = [], 0.0, list(wanted)
    for x, weight in zip(xs, density):
        running += weight / total
        while remaining and running >= remaining[0]:
            results.append(x)
            remaining.pop(0)
    return results + [1.0] * len(remaining)
