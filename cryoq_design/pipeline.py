"""
CryoQ-Design — Phase 1 pipeline entry point.

Chains electrical_model() -> thermal_model() into one function.
This is the black-box objective function the AI optimizer (Phase 4)
will call: config in, {energy, latency, cooling} out.
"""

from dataclasses import asdict

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.electrical.cryoq_phase1_analytical_models import electrical_model
from cryoq_design.thermal.thermal_model import thermal_model


def evaluate_design(cfg: DesignConfig) -> dict:
    elec = electrical_model(cfg)
    therm = thermal_model(cfg, elec["p_total_W"])
    return {
        "config": asdict(cfg),
        "electrical": elec,
        "thermal": therm,
    }


if __name__ == "__main__":
    cfg = DesignConfig(
        supply_voltage=1.0,
        load_capacitance=50e-15,
        num_stages=3,
        fanout=3.0,
        switching_freq=100e6,
        activity_factor=0.2,
        stage_temp_K=4.0,
    )

    result = evaluate_design(cfg)

    print("=== CryoQ-Design Phase 1 — Analytical Evaluation ===")
    print(f"Config: {result['config']}")
    print()
    print("Electrical:")
    for k, v in result["electrical"].items():
        print(f"  {k}: {v:.4e}")
    print()
    print("Thermal:")
    for k, v in result["thermal"].items():
        print(f"  {k}: {v}")