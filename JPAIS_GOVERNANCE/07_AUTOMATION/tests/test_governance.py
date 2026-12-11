"""Unit tests for JPAIS Delegation of Authority & RACI Governance Engine."""

import pathlib
import sys
import yaml

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "scripts"
CONFIG_DIR = pathlib.Path(__file__).resolve().parents[1] / "config"
sys.path.insert(0, str(SCRIPTS_DIR))

import validate_raci
import validate_delegation
import validate_financial_controls


def test_88_processes_present():
    data = yaml.safe_load((CONFIG_DIR / "raci_88.yaml").read_text(encoding="utf-8"))
    assert len(data["processes"]) == 88


def test_raci_validation_passes():
    res = validate_raci.validate_raci(CONFIG_DIR / "raci_88.yaml")
    assert res["status"] in ("PASS", "PASS WITH OBSERVATIONS")
    assert res["failure_count"] == 0


def test_delegation_validation_passes_with_no_fabricated_thresholds():
    res = validate_delegation.validate_delegation(
        CONFIG_DIR / "authority_categories.yaml",
        CONFIG_DIR / "doa_matrix.yaml",
        CONFIG_DIR / "financial_governance.yaml",
    )
    assert res["status"] in ("PASS", "PASS WITH OBSERVATIONS")
    assert res["failure_count"] == 0


def test_financial_controls_validation_passes():
    res = validate_financial_controls.validate_financial_controls(
        CONFIG_DIR / "financial_governance.yaml",
        CONFIG_DIR / "raci_88.yaml",
    )
    assert res["status"] in ("PASS", "PASS WITH OBSERVATIONS")
    assert res["failure_count"] == 0
