"""The rubric's dimensions and the play rules that cap their scores."""

from __future__ import annotations

DIMENSIONS = ("core_loop", "first_minute", "choices", "mastery", "feel", "pacing", "variety",
              "fairness", "rewards", "respect")
CAP = 2  # a dimension whose play rule failed scores at most "competent" until it passes

# Play rules: measure (median over runs), limit, the rubric dimension a failure caps, lessons.
RULES = (
    {"id": "first_action", "measure": "seconds_to_first_action", "max": 10.0,
     "dimension": "first_minute", "lessons": ["teach-through-the-first-level",
                                               "unskippable-tutorial"],
     "why": "the player acts within 10 s of the start (common practice)"},
    {"id": "first_success", "measure": "seconds_to_first_success", "max": 60.0,
     "dimension": "first_minute", "lessons": ["vary-the-thirty-seconds"],
     "why": "a first win inside the first minute (common practice)"},
    {"id": "longest_quiet", "measure": "longest_quiet_seconds", "max": 90.0,
     "dimension": "pacing", "lessons": ["flat-intensity", "peaks-and-valleys"],
     "why": "no stretch over 90 s without a success, fail or choice: twice the 45 s rest of the "
            "Left 4 Dead director (Booth 2009); common practice"},
    {"id": "same_success_streak", "measure": "same_success_streak", "max": 10,
     "dimension": "variety", "lessons": ["same-loop-same-context", "vary-the-thirty-seconds"],
     "why": "at most 10 identical successes in a row before the context changes (common "
            "practice)"},
    {"id": "retry_time", "measure": "seconds_fail_to_play", "max": 5.0,
     "dimension": "fairness", "lessons": ["instant-retry", "cheap-deaths-long-restarts"],
     "why": "back in control within 5 s of a fail (common practice)"},
    {"id": "difficulty_spike", "measure": "spike_rooms", "max": 0,
     "dimension": "fairness", "lessons": ["playtest-then-ease"],
     "why": "no room with at least 5 fails and 3 times the median fails per room (common "
            "practice)"},
)


def caps_for(failed: list[str]) -> dict[str, int]:
    return {r["dimension"]: CAP for r in RULES if r["id"] in failed}
