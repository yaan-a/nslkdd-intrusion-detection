"""Tests for the attack-family model and the advisory guidance layer."""
import copy
import json
from pathlib import Path

import numpy as np
import pytest

import advisory
from advisory import AUTOMATED_ACTION, build_advisory, get_knowledge, is_reviewed
from app import app
from inference import (feature_names, get_bundle, get_family_bundle,
                       predict_family_frame, predict_record)

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
ATTACK = json.loads((BACKEND_DIR / "test_payload.json").read_text(encoding="utf-8"))
NORMAL = json.loads((BACKEND_DIR / "test_payload_normal.json").read_text(encoding="utf-8"))
FAMILIES = ["normal", "DoS", "Probe", "R2L", "U2R"]
ATTACK_FAMILIES = FAMILIES[1:]


@pytest.fixture()
def client():
    return app.test_client()


# --- family model -------------------------------------------------------------

def test_family_bundle_loads_and_matches_binary_features():
    bundle = get_family_bundle()
    assert bundle is not None, "ml-service/model/nslkdd_family_model.pkl is missing"
    assert sorted(bundle["classes"]) == sorted(FAMILIES)
    assert bundle["kept_features"] == list(get_bundle()["kept_features"])


def test_family_prediction_shape():
    family = predict_record(ATTACK)["family"]
    assert family["prediction"] in FAMILIES
    assert set(family["probabilities"]) == set(FAMILIES)
    assert abs(sum(family["probabilities"].values()) - 1.0) < 1e-9
    assert family["confidence"] == max(family["probabilities"].values())


def test_family_on_sample_payloads():
    assert predict_record(NORMAL)["family"]["prediction"] == "normal"
    assert predict_record(ATTACK)["family"]["prediction"] == "DoS"  # neptune


@pytest.mark.slow
def test_family_model_reproduces_official_confusion_matrix(kddtest_frame):
    """API code path == export_family_model.py results on all of KDDTest+."""
    from analyze_attack_types import ATTACK_FAMILY

    bundle = get_family_bundle()
    stored = bundle["metrics"]["official"]["confusion_matrix"]
    labels = stored["labels"]
    probabilities = predict_family_frame(kddtest_frame[feature_names()])
    predicted = probabilities.idxmax(axis=1).to_numpy()
    truth = kddtest_frame["class"].str.lower().map(
        lambda c: "normal" if c == "normal" else ATTACK_FAMILY[c]).to_numpy()
    matrix = [[int(((truth == t) & (predicted == p)).sum()) for p in labels]
              for t in labels]
    assert matrix == stored["matrix"]
    assert np.isclose(float((truth == predicted).mean() * 100),
                      bundle["metrics"]["official"]["accuracy"], atol=0.01)


# --- knowledge base -------------------------------------------------------------

def test_knowledge_base_has_every_attack_family():
    families = get_knowledge()["families"]
    assert set(families) == set(ATTACK_FAMILIES)
    for name, entry in families.items():
        for field in ("name", "description", "act_now", "prevent", "references", "review"):
            assert field in entry, f"{name} lacks {field}"
        assert entry["references"], f"{name} has no references"
        for ref in entry["references"]:
            assert ref["title"] and ref["url"].startswith("https://")


def test_reviewed_entries_have_reviewer_date_and_content():
    for name, entry in get_knowledge()["families"].items():
        if entry["review"]["status"] == "reviewed":
            assert is_reviewed(entry), f"{name}: reviewer and date required"
            assert entry["act_now"] and entry["prevent"], f"{name}: reviewed but empty"


# --- advisory behaviour ----------------------------------------------------------

def _result(label, family, agrees=True):
    return {"label": label,
            "family": None if family is None else
            {"prediction": family, "agrees_with_binary": agrees}}


@pytest.mark.parametrize("result", [
    _result(0, "normal"), _result(1, "DoS"), _result(1, "R2L"),
    _result(1, "normal", agrees=False), _result(0, "Probe", agrees=False),
    _result(1, None), _result(0, None),
])
def test_every_advisory_is_advisory_only(result):
    block = build_advisory(result)
    assert block["automated_action"] == AUTOMATED_ACTION == "none"
    assert "does not block" in block["notice"]


def test_normal_prediction_has_no_guidance():
    block = build_advisory(_result(0, "normal"))
    assert block["status"] == "not_applicable"
    assert block["act_now"] == [] and block["prevent"] == []
    assert block["references"] == []
    assert block["general"] is None


def test_models_disagree_attack_without_family_escalates():
    block = build_advisory(_result(1, "normal", agrees=False))
    assert block["status"] == "unclassified_attack"
    assert "Escalate" in block["message"]
    assert block["general"]["recommendations"]


def test_unclassified_attack_gets_most_likely_family_guidance():
    result = _result(1, "normal", agrees=False)
    result["family"]["probabilities"] = {
        "normal": 0.595, "DoS": 0.34, "Probe": 0.04, "R2L": 0.025, "U2R": 0.0}
    block = build_advisory(result)
    assert block["status"] == "unclassified_attack"
    assert block["family"] == "DoS"
    assert block["low_confidence"] is True
    assert abs(block["family_probability"] - 0.34) < 1e-9
    assert block["act_now"] and block["prevent"]
    assert "DoS (34%)" in block["message"]


def test_attack_suspected_always_includes_general_steps():
    for result in (_result(1, "DoS"), _result(0, "Probe", agrees=False),
                   _result(1, None)):
        assert build_advisory(result)["general"]["recommendations"]


def test_family_predicted_but_binary_normal_is_flagged():
    block = build_advisory(_result(0, "Probe", agrees=False))
    assert block["family"] == "Probe"
    assert block["low_confidence"] is True
    assert "binary model predicts normal" in block["message"]


def _patched_knowledge(monkeypatch, review):
    knowledge = copy.deepcopy(get_knowledge())
    knowledge["families"]["DoS"]["act_now"] = ["Example step [source 1]"]
    knowledge["families"]["DoS"]["prevent"] = ["Example prevention [source 1]"]
    knowledge["families"]["DoS"]["review"] = review
    monkeypatch.setattr(advisory, "get_knowledge", lambda: knowledge)


@pytest.mark.parametrize("review", [
    {"status": "not_reviewed", "reviewed_by": None, "review_date": None},
    {"status": "reviewed", "reviewed_by": None, "review_date": "2026-12-01"},
    {"status": "reviewed", "reviewed_by": "A. Reviewer", "review_date": None},
])
def test_unreviewed_recommendations_are_served_as_drafts(monkeypatch, review):
    """Unreviewed text is shown, but always marked reviewed=False."""
    _patched_knowledge(monkeypatch, review)
    block = build_advisory(_result(1, "DoS"))
    assert block["status"] == "family"
    assert block["act_now"] == ["Example step [source 1]"]
    assert block["prevent"] == ["Example prevention [source 1]"]
    assert block["reviewed"] is False
    assert block["references"]


def test_reviewed_recommendations_are_served(monkeypatch):
    _patched_knowledge(monkeypatch, {"status": "reviewed",
                                     "reviewed_by": "A. Reviewer",
                                     "review_date": "2026-12-01"})
    block = build_advisory(_result(1, "DoS"))
    assert block["reviewed"] is True
    assert block["act_now"] == ["Example step [source 1]"]
    assert block["prevent"] == ["Example prevention [source 1]"]
    assert block["automated_action"] == "none"


# --- API ---------------------------------------------------------------------

def test_health_reports_family_model_and_no_automated_action(client):
    body = client.get("/health").get_json()
    assert body["family_model"]
    assert body["automated_action"] == "none"


def test_predict_returns_family_and_advisory(client):
    body = client.post("/predict", json=ATTACK).get_json()
    assert body["family"]["prediction"] == "DoS"
    assert body["advisory"]["automated_action"] == "none"
    assert body["advisory"]["family"] == "DoS"


def test_every_recommendation_cites_a_listed_source():
    """Each item ends with [source]; MITRE technique IDs must be in references."""
    import re
    knowledge = get_knowledge()
    entries = dict(knowledge["families"], general=knowledge["general"])
    for name, entry in entries.items():
        titles = " ".join(ref["title"] for ref in entry["references"])
        items = entry.get("recommendations", []) + entry.get("act_now", []) + entry.get("prevent", [])
        for item in items:
            match = re.search(r"\[([^\]]+)\]$", item)
            assert match, f"{name}: no [source] at the end of: {item}"
            source = match.group(1)
            for technique in re.findall(r"\bT\d{4}\b", source):
                assert technique in titles, f"{name}: {technique} not in references"
            if "NIST" in source:
                assert "NIST SP 800-61" in titles


def test_every_family_has_act_now_and_prevent_steps():
    for name, entry in get_knowledge()["families"].items():
        assert entry["act_now"], f"{name}: no act-now steps"
        assert entry["prevent"], f"{name}: no prevention steps"
        assert "recommendations" not in entry, f"{name}: use act_now / prevent"
