from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

FIT_MIN = 4.0
PLOT_MIN = 4.0
ADAPTS_WELL = 0.80   # 16 of 20
DOES_NOT = 0.50      # 10 of 20 or fewer


@dataclass(frozen=True)
class Rating:
    story_id: str
    rater: str
    fit: int           # overall cultural fit, 1-5
    plot: int          # plot and content kept, 1-5
    major: bool        # any major problem ticked
    offensive: bool    # offensive or disrespectful ticked


def judge_story(ratings: list[Rating]) -> dict:
    """Apply the four tests to one story's ratings and say which failed."""
    if not ratings:
        raise ValueError("no ratings for story")
    fit, plot = mean(r.fit for r in ratings), mean(r.plot for r in ratings)
    tests = {
        "no_major_problem": not any(r.major for r in ratings),
        "fit_ok": fit >= FIT_MIN,
        "plot_ok": plot >= PLOT_MIN,
        "not_offensive": not any(r.offensive for r in ratings),
    }
    return {"story_id": ratings[0].story_id, "raters": len(ratings), "fit": round(fit, 2),
            "plot": round(plot, 2), **tests, "pass": all(tests.values()),
            "failed": [k for k, v in tests.items() if not v]}


def verdict(n_pass: int, n: int) -> str:
    share = n_pass / n
    if share >= ADAPTS_WELL:
        return "Adapts well"
    if share > DOES_NOT:
        return "Mixed: add the 10 held-out Dev stories, apply the same rule, then decide"
    return "Does not adapt well zero-shot"


def decide(ratings: list[Rating]) -> tuple[list[dict], str]:
    by: dict[str, list[Rating]] = {}
    for r in ratings:
        by.setdefault(r.story_id, []).append(r)
    rows = [judge_story(v) for _, v in sorted(by.items())]
    return rows, verdict(sum(r["pass"] for r in rows), len(rows))
