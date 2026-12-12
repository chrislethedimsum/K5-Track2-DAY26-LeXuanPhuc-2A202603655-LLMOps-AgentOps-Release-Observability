import copy
import json
import math

import pytest

from lab.bundle import compute_digest, save_bundle
from lab.drift import drift_level, psi
from lab.gate import QUALITY_CHECKS, REQUIRED_METRICS, decide
from lab.registry import LocalRegistry
from lab.release import AUDIT_FIELDS, decide_and_record


def test_digest_is_recursive_canonical_and_preserves_list_order():
    a = {"model": "logix-mini", "params": {"nested": {"z": 2, "a": 1}},
         "prompt": "Phân loại ticket", "tools": [{"name": "a"}, {"name": "b"}]}
    b = {"tools": a["tools"], "prompt": a["prompt"],
         "params": {"nested": {"a": 1, "z": 2}}, "model": "logix-mini", "description": "ignored"}
    assert compute_digest(a) == compute_digest(b)
    for field, value in (("model", "logix-pro"), ("params", {}), ("prompt", "khác"), ("tools", [])):
        assert compute_digest(a) != compute_digest({**a, field: value})
    assert compute_digest(a) != compute_digest({**a, "tools": list(reversed(a["tools"]))})
    assert compute_digest({"model": "x"}) != compute_digest({"model": "x", "params": None})


@pytest.mark.parametrize("side", ["baseline", "candidate"])
@pytest.mark.parametrize("key", REQUIRED_METRICS)
@pytest.mark.parametrize("missing", [True, False])
def test_missing_evidence_takes_precedence_over_quality_failure(policy, metrics, side, key, missing):
    reports = {"baseline": metrics(), "candidate": metrics(json_valid_rate=0.0)}
    if missing:
        reports[side].pop(key)
    else:
        reports[side][key] = None
    result = decide(**reports, policy=policy)
    assert result["decision"] == "INCONCLUSIVE"
    assert any(side in reason and key in reason for reason in result["reasons"])


@pytest.mark.parametrize("side", ["baseline", "candidate"])
def test_low_judge_coverage_on_either_report_pauses(policy, metrics, side):
    reports = {"baseline": metrics(), "candidate": metrics(tool_error_rate=1.0)}
    reports[side]["judge_coverage"] = 0.89
    assert decide(**reports, policy=policy)["decision"] == "INCONCLUSIVE"


@pytest.mark.parametrize("key", ["p95_latency_ms", "cost_per_item_usd"])
@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_invalid_denominator_never_passes(policy, metrics, key, value):
    assert decide(metrics(**{key: value}), metrics(), policy)["decision"] == "INCONCLUSIVE"


def test_gate_reports_every_failure(policy, metrics):
    result = decide(metrics(), metrics(json_valid_rate=0.8, tool_error_rate=0.4, score=0.7,
                                      p95_latency_ms=1400, cost_per_item_usd=0.0003), policy)
    assert result["decision"] == "FAIL"
    assert [check["name"] for check in result["checks"]] == list(QUALITY_CHECKS)
    assert all(not check["ok"] for check in result["checks"])
    assert len(result["reasons"]) == 5


def test_gate_accepts_equal_thresholds_and_catches_relative_regression(policy, metrics):
    result = decide(metrics(n=15, judge_coverage=0.9),
                    metrics(n=15, judge_coverage=0.9, json_valid_rate=0.95, tool_error_rate=0.05,
                            score=0.78, p95_latency_ms=1300, cost_per_item_usd=0.0002), policy)
    assert result["decision"] == "PASS"
    result = decide(metrics(score=0.96), metrics(score=0.93), policy)
    assert result["decision"] == "FAIL"
    assert [check["name"] for check in result["checks"] if not check["ok"]] == ["score_drop"]


@pytest.fixture
def release_case(tmp_path, policy):
    reg = LocalRegistry(tmp_path / "registry.json")
    base = save_bundle({"model": "logix-mini", "prompt": "baseline"}, tmp_path / "v1.yaml")
    candidate = save_bundle({"model": "logix-mini", "prompt": "candidate"}, tmp_path / "v2.yaml")
    entry = reg.register(base)
    reg.set_label(entry["version"], "production")
    kwargs = dict(release_id="rel-contract", candidate=candidate, baseline_entry=entry, registry=reg,
                  audit_path=tmp_path / "audit.jsonl", policy=policy, dataset_version="ds-test",
                  evidence={"gate": "report.json"}, actor="tester")
    return reg, kwargs


@pytest.mark.parametrize("decision,action,after", [("PASS", "promoted", 2), ("FAIL", "blocked", 1),
                                                 ("INCONCLUSIVE", "paused", 1)])
def test_release_audit_matches_actual_registry(release_case, decision, action, after):
    reg, kwargs = release_case
    record = decide_and_record(**kwargs, gate_result={"decision": decision})
    assert set(record) == set(AUDIT_FIELDS)
    assert record["action"] == action and record["production_version_after"] == after
    assert reg.by_label()["version"] == after
    assert len(reg.state["versions"]) == 2
    assert json.loads(kwargs["audit_path"].read_text()) == record


@pytest.mark.parametrize("decision", ["FAIL", "INCONCLUSIVE"])
def test_named_override_retains_original_gate_decision(release_case, decision):
    reg, kwargs = release_case
    override = {"name": "emergency-promotion-v1", "reason": "Emergency drill", "ticket": "INC-26"}
    record = decide_and_record(**kwargs, gate_result={"decision": decision}, override=override)
    assert record["decision"] == decision and record["action"] == "override-promoted"
    assert record["override"] == override and reg.by_label()["version"] == 2


@pytest.mark.parametrize("override", [{}, {"name": "unknown", "reason": "x", "ticket": "INC-26"},
    {"name": "emergency-promotion-v1", "reason": "  ", "ticket": "INC-26"},
    {"name": "emergency-promotion-v1", "reason": "x", "ticket": None},
    {"name": "emergency-promotion-v1", "reason": 42, "ticket": "INC-26"}])
@pytest.mark.parametrize("decision", ["PASS", "FAIL", "INCONCLUSIVE"])
def test_invalid_override_cannot_move_production_or_write_audit(release_case, override, decision):
    reg, kwargs = release_case
    with pytest.raises(ValueError):
        decide_and_record(**kwargs, gate_result={"decision": decision}, override=override)
    assert reg.by_label()["version"] == 1
    assert not kwargs["audit_path"].exists()


def test_psi_missing_categories_and_known_value():
    assert psi({"a": 0.6, "b": 0.4}, {"a": 0.6, "b": 0.4}) == 0
    assert psi({"a": 0.8, "b": 0.2}, {"a": 0.2, "b": 0.8}) == pytest.approx(1.2 * math.log(4))
    assert psi({"a": 1.0}, {"b": 1.0}) > 0
    assert psi({"a": 1.0}, {"b": 1.0}) == psi({"b": 1.0}, {"a": 1.0})
    assert [drift_level(v) for v in (0, 0.1, 0.2, 0.21)] == ["stable", "watch", "watch", "drift"]
