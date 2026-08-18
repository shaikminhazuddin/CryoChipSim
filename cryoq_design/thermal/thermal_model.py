"""
CryoQ-Design — Phase 1: Thermal Model
=======================================

Lumped, steady-state model mapping dissipated electrical power at a
given stage temperature to cooling-budget usage and wall-plug cooling
cost. No transient RC dynamics yet — that's a fair Phase-2/3 upgrade,
not required for the MVP objective function.
"""

from cryoq_design.config.design_config import DesignConfig

# Approximate cooling capacity per standard cryostat stage, and a rough
# "cost to remove 1W" multiplier (crude Carnot-derived proxy — replace
# with your actual cryostat's datasheet numbers if you have access).
CRYOSTAT_STAGES = {
    "300K": {"temp_K": 300.0, "cooling_capacity_W": 1000.0, "watts_per_watt_removed": 1.0},
    "40K":  {"temp_K": 40.0,  "cooling_capacity_W": 1.5,    "watts_per_watt_removed": 20.0},
    "4K":   {"temp_K": 4.0,   "cooling_capacity_W": 0.05,   "watts_per_watt_removed": 200.0},
    "1K":   {"temp_K": 1.0,   "cooling_capacity_W": 0.01,   "watts_per_watt_removed": 1000.0},
    "mK":   {"temp_K": 0.015, "cooling_capacity_W": 1e-5,   "watts_per_watt_removed": 50000.0},
}


def _nearest_stage(temp_K: float) -> str:
    return min(CRYOSTAT_STAGES, key=lambda k: abs(CRYOSTAT_STAGES[k]["temp_K"] - temp_K))


def thermal_model(cfg: DesignConfig, p_total_W: float) -> dict:
    """
    Given total dissipated power and the config's stage temperature,
    returns cooling-budget usage at the nearest standard cryostat stage.
    """
    stage_key = _nearest_stage(cfg.stage_temp_K)
    stage = CRYOSTAT_STAGES[stage_key]

    budget_fraction = p_total_W / stage["cooling_capacity_W"]
    wallplug_cost_W = p_total_W * stage["watts_per_watt_removed"]

    return {
        "nearest_stage": stage_key,
        "stage_temp_K": stage["temp_K"],
        "cooling_budget_fraction_used": budget_fraction,
        "wallplug_cooling_cost_W": wallplug_cost_W,
        "exceeds_stage_budget": budget_fraction > 1.0,
    }