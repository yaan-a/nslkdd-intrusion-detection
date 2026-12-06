"""Advisory guidance attached to each prediction.

Everything this module returns is advice for a human analyst. The system has
no blocking, quarantine or remediation capability, and every advisory says so
with automated_action = "none".

Recommendations come from backend/knowledge/attack_guidance.json and are
served only for entries a person has reviewed (review.status "reviewed" with a
reviewer and a date). Unreviewed entries still return their description and
reference links, with no recommendations.
"""
import json
from functools import lru_cache
from pathlib import Path

KNOWLEDGE_PATH = Path(__file__).resolve().parent / "knowledge" / "attack_guidance.json"
AUTOMATED_ACTION = "none"
NOTICE = ("Advisory only. This system does not block, quarantine or remediate "
          "any traffic. A prediction is not proof of an incident; a person must "
          "confirm it with other evidence and decide on any response.")


@lru_cache(maxsize=1)
def get_knowledge():
    return json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))


def is_reviewed(entry):
    review = entry.get("review") or {}
    return (review.get("status") == "reviewed"
            and bool(review.get("reviewed_by"))
            and bool(review.get("review_date")))


def _base(status, message):
    return {
        "automated_action": AUTOMATED_ACTION,
        "notice": NOTICE,
        "status": status,
        "message": message,
        "family": None,
        "description": None,
        "recommendations": [],
        "references": [],
        "review": None,
    }


def build_advisory(result):
    """Advisory block for a prediction from inference.predict_record."""
    family = result.get("family")
    binary_attack = result.get("label") == 1

    if family is None:
        if binary_attack:
            return _base("family_unavailable",
                         "The family model is not loaded, so no family-specific "
                         "guidance is available. Escalate to an analyst.")
        return _base("not_applicable", "No attack predicted.")

    predicted = family["prediction"]
    if predicted == "normal":
        if binary_attack:
            return _base("unclassified_attack",
                         "The binary model flags an attack but the family model "
                         "predicts normal traffic. No family-specific guidance; "
                         "escalate to an analyst.")
        return _base("not_applicable", "No attack predicted.")

    entry = get_knowledge()["families"].get(predicted)
    if entry is None:
        return _base("no_entry",
                     f"No guidance entry exists for family {predicted}.")

    reviewed = is_reviewed(entry)
    advisory = _base(
        "reviewed" if reviewed else "awaiting_review",
        "Reviewed guidance for the predicted family." if reviewed else
        "Guidance for this family has not been reviewed yet, so no "
        "recommendations are shown. The references are starting points for an "
        "analyst.")
    advisory.update(
        family=predicted,
        description=entry["description"],
        recommendations=list(entry["recommendations"]) if reviewed else [],
        references=list(entry["references"]),
        review=dict(entry["review"]),
    )
    if not family.get("agrees_with_binary", True):
        advisory["message"] += (" The binary model predicts normal traffic for "
                                "this record, so treat the family label with "
                                "extra caution.")
    return advisory
