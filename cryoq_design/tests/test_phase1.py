import pytest

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.electrical.cryoq_phase1_analytical_models import electrical_model
from cryoq_design.thermal.thermal_model import thermal_model
from cryoq_design.pipeline import evaluate_design


def test_electrical_model_positive_power():
    cfg = DesignConfig()
    result = electrical_model(cfg)
    assert result["p_dynamic_W"] > 0
    assert result["p_leakage_W"] > 0
    assert result["p_total_W"] > 0
    assert result["propagation_delay_s"] > 0


def test_leakage_drops_at_lower_temperature():
    cfg_warm = DesignConfig(stage_temp_K=40.0)
    cfg_cold = DesignConfig(stage_temp_K=4.0)
    p_warm = electrical_model(cfg_warm)["p_leakage_W"]
    p_cold = electrical_model(cfg_cold)["p_leakage_W"]
    assert p_cold < p_warm  # colder stage should leak less


def test_thermal_model_nearest_stage():
    cfg = DesignConfig(stage_temp_K=4.0)
    elec = electrical_model(cfg)
    therm = thermal_model(cfg, elec["p_total_W"])
    assert therm["nearest_stage"] == "4K"
    assert therm["cooling_budget_fraction_used"] >= 0


def test_evaluate_design_end_to_end():
    cfg = DesignConfig()
    result = evaluate_design(cfg)
    assert "electrical" in result
    assert "thermal" in result
    assert result["electrical"]["p_total_W"] > 0