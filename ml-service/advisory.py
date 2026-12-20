"""Advisory guidance attached to each prediction.

Everything this module returns is advice for a human analyst. The system has
no blocking, quarantine or remediation capability, and every advisory says so
with automated_action = "none".

Guidance comes from ml-service/knowledge/attack_guidance.json:
  - "general": first steps for any suspected attack, shown whenever either
    model flags an attack.
  - "families": per attack family (DoS, Probe, R2L, U2R), "act_now" (what to
    do while an attack is suspected or under way) and "prevent" (hardening and
    preparation so it does not happen again).

Entries are served whether or not a person has reviewed them, but each block
carries "reviewed": true/false so the interface can label unreviewed text as a
draft. An entry counts as reviewed only when review.status is "reviewed" and a
reviewer and a date are filled in.

When the binary model flags an attack but the family model predicts normal,
the guidance for the most probable attack family is returned with
low_confidence = true, instead of no guidance at all.
"""
import json
from functools import lru_cache
from pathlib import Path

KNOWLEDGE_PATH = Path(__file__).resolve().parent / "knowledge" / "attack_guidance.json"
AUTOMATED_ACTION = "none"
ATTACK_FAMILIES = ["DoS", "Probe", "R2L", "U2R"]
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


def _general_block():
    entry = get_knowledge().get("general")
    if not entry:
        return None
    return {
        "recommendations": list(entry["recommendations"]),
        "references": list(entry["references"]),
        "reviewed": is_reviewed(entry),
        "review": dict(entry["review"]),
    }


def _base(status, message, attack_suspected):
    return {
        "automated_action": AUTOMATED_ACTION,
        "notice": NOTICE,
        "status": status,
        "message": message,
        "general": _general_block() if attack_suspected else None,
        "family": None,
        "family_probability": None,
        "low_confidence": False,
        "description": None,
        "act_now": [],
        "prevent": [],
        "references": [],
        "reviewed": False,
        "review": None,
    }


def _add_family(advisory, family_name):
    entry = get_knowledge()["families"].get(family_name)
    if entry is None:
        advisory["message"] += f" No guidance entry exists for {family_name}."
        return advisory
    advisory.update(
        family=family_name,
        description=entry["description"],
        act_now=list(entry["act_now"]),
        prevent=list(entry["prevent"]),
        references=list(entry["references"]),
        reviewed=is_reviewed(entry),
        review=dict(entry["review"]),
    )
    return advisory


def build_advisory(result):
    """Advisory block for a prediction from inference.predict_record."""
    family = result.get("family")
    binary_attack = result.get("label") == 1

    if family is None:
        if binary_attack:
            return _base("family_unavailable",
                         "The family model is not loaded, so only general "
                         "guidance is available. Escalate to an analyst.", True)
        return _base("not_applicable", "No attack predicted.", False)

    predicted = family["prediction"]

    if predicted == "normal":
        if not binary_attack:
            return _base("not_applicable", "No attack predicted.", False)
        # The binary model flags an attack the family model cannot name.
        probabilities = family.get("probabilities") or {}
        attack_probabilities = {name: probabilities[name]
                                for name in ATTACK_FAMILIES if name in probabilities}
        advisory = _base(
            "unclassified_attack",
            "The binary model flags an attack but the family model predicts "
            "normal traffic, so the attack type is uncertain. Escalate to an "
            "analyst.", True)
        if attack_probabilities:
            likely = max(attack_probabilities, key=attack_probabilities.get)
            advisory["message"] += (
                f" The most likely attack family is {likely} "
                f"({attack_probabilities[likely]:.0%}); its guidance is shown "
                "with low confidence.")
            _add_family(advisory, likely)
            advisory.update(family_probability=attack_probabilities[likely],
                            low_confidence=True)
        return advisory

    advisory = _base("family", f"Guidance for the predicted family, {predicted}.", True)
    _add_family(advisory, predicted)
    advisory["family_probability"] = family.get("confidence")
    if not family.get("agrees_with_binary", True):
        advisory["low_confidence"] = True
        advisory["message"] += (" The binary model predicts normal traffic for "
                                "this record, so treat the family label with "
                                "extra caution.")
    return advisory
