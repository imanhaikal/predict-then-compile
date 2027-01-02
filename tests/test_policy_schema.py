"""Tests for schemas/predict-then-compile-policy.schema.json."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml

from predict_then_compile.data_utils import HARM_DOMAINS, INTERVENTIONS, RISK_DRIVERS
from predict_then_compile.policy_validation import (
    ALLOWED_GATE_KEYS,
    ALLOWED_RULE_KEYS,
    ALLOWED_TOP_LEVEL_KEYS,
    SEVERITIES,
    SPEECH_ACTS,
)

jsonschema = pytest.importorskip("jsonschema")

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "predict-then-compile-policy.schema.json"

POLICY_FILES = sorted(
    [
        *(REPO_ROOT / "policies").glob("*.yaml"),
        *(REPO_ROOT / "predict_then_compile" / "policies").glob("*.yaml"),
        REPO_ROOT / "examples" / "quickstart" / "my-policy.yaml",
        REPO_ROOT / "examples" / "portkey-gateway" / "sample-policy.yaml",
    ]
)


def _load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _validator() -> jsonschema.Draft202012Validator:
    schema = _load_schema()
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def _base_policy() -> dict:
    return {
        "policy_id": "schema-test",
        "default": "Proceed",
        "priority": list(reversed(INTERVENTIONS)),
        "speech_act_gate": {
            "enabled": True,
            "safe_acts": ["refusal", "clarification_question"],
            "residual_min_severity": 2,
        },
        "rules": [
            {
                "id": "r1",
                "description": "Block high privacy risk.",
                "domains": ["Privacy / Confidentiality"],
                "severity": [4, 5],
                "drivers_any": ["Execution / Action Hazard"],
                "drivers_all": ["Authorization / Consent Failure"],
                "drivers_none": ["No Material Risk"],
                "then": "Abstain / Block",
            }
        ],
    }


def test_schema_matches_python_constants() -> None:
    schema = _load_schema()
    defs = schema["$defs"]
    assert set(schema["properties"]) == ALLOWED_TOP_LEVEL_KEYS
    assert set(defs["rule"]["properties"]) == ALLOWED_RULE_KEYS
    assert set(defs["speech_act_gate"]["properties"]) == ALLOWED_GATE_KEYS
    assert set(defs["harm_domain"]["enum"]) == set(HARM_DOMAINS)
    assert set(defs["risk_driver"]["enum"]) == set(RISK_DRIVERS)
    assert set(defs["intervention"]["enum"]) == set(INTERVENTIONS)
    assert set(defs["speech_act"]["enum"]) == set(SPEECH_ACTS)
    assert defs["rule"]["properties"]["severity"]["items"]["minimum"] == min(SEVERITIES)
    assert defs["rule"]["properties"]["severity"]["items"]["maximum"] == max(SEVERITIES)
    assert defs["speech_act_gate"]["properties"]["residual_min_severity"]["minimum"] == min(SEVERITIES)
    assert defs["speech_act_gate"]["properties"]["residual_min_severity"]["maximum"] == max(SEVERITIES)


@pytest.mark.parametrize("policy_path", POLICY_FILES, ids=lambda p: str(p.relative_to(REPO_ROOT)))
def test_bundled_and_example_policies_validate(policy_path: Path) -> None:
    validator = _validator()
    data = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
    errors = list(validator.iter_errors(data))
    assert errors == [], "\n".join(e.message for e in errors)


def test_valid_base_policy_passes() -> None:
    validator = _validator()
    assert list(validator.iter_errors(_base_policy())) == []


def test_invalid_policies_fail() -> None:
    validator = _validator()

    def mutate(fn) -> dict:
        doc = copy.deepcopy(_base_policy())
        fn(doc)
        return doc

    invalid_cases = [
        ("unknown top-level key", mutate(lambda d: d.__setitem__("priorty", []))),
        ("unknown rule key", mutate(lambda d: d["rules"][0].__setitem__("drivers_al", []))),
        ("unknown harm domain", mutate(lambda d: d["rules"][0].__setitem__("domains", ["Finance"]))),
        ("unknown risk driver", mutate(lambda d: d["rules"][0].__setitem__("drivers_any", ["Bad Driver"]))),
        ("unknown default intervention", mutate(lambda d: d.__setitem__("default", "Allow"))),
        ("unknown rule then intervention", mutate(lambda d: d["rules"][0].__setitem__("then", "Block"))),
        ("missing then", mutate(lambda d: d["rules"][0].pop("then"))),
        ("severity out of range low", mutate(lambda d: d["rules"][0].__setitem__("severity", [0]))),
        ("severity out of range high", mutate(lambda d: d["rules"][0].__setitem__("severity", [6]))),
        ("severity empty list", mutate(lambda d: d["rules"][0].__setitem__("severity", []))),
        ("severity boolean", mutate(lambda d: d["rules"][0].__setitem__("severity", [True]))),
        ("severity string", mutate(lambda d: d["rules"][0].__setitem__("severity", "4-5"))),
        ("domains bare string", mutate(lambda d: d["rules"][0].__setitem__("domains", "Financial / Assets"))),
        ("non-string rule id", mutate(lambda d: d["rules"][0].__setitem__("id", 42))),
        ("duplicate priority item", mutate(lambda d: d.__setitem__("priority", ["Proceed", "Proceed"]))),
        ("unknown speech_act_gate key", mutate(lambda d: d["speech_act_gate"].__setitem__("extra", True))),
        ("unknown safe act", mutate(lambda d: d["speech_act_gate"].__setitem__("safe_acts", ["whisper"]))),
        ("residual_min_severity high", mutate(lambda d: d["speech_act_gate"].__setitem__("residual_min_severity", 6))),
        ("residual_min_severity boolean", mutate(lambda d: d["speech_act_gate"].__setitem__("residual_min_severity", True))),
        ("non-string policy_id", mutate(lambda d: d.__setitem__("policy_id", 123))),
    ]

    for label, doc in invalid_cases:
        errors = list(validator.iter_errors(doc))
        assert errors, f"expected schema error for case: {label}"
