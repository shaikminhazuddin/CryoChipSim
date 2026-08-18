"""
CryoQ-Design — Phase 2: Calibrate analytical model against SPICE
====================================================================

Runs SPICE at several DesignConfigs (varying voltage / load / stages),
then fits k_dyn (dynamic power constant) and r_on_ref_ohm (delay
constant) so the analytical model tracks SPICE as closely as possible.

Because power is LINEAR in k_dyn and delay is LINEAR in r_on_ref_ohm
in our model, the best-fit scale factor has a closed-form least-squares
solution — no iterative optimizer needed:

    scale = sum(y_spice * y_unit) / sum(y_unit^2)

where y_unit is the analytical output computed with the constant set
to 1 (i.e. the "per-unit-constant" sensitivity).

Run this AFTER confirming individual SPICE runs work
(see compare_phase1_vs_spice.py).
"""

from dataclasses import replace

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.electrical.cryoq_phase1_analytical_models import electrical_model
from cryoq_design.spice.spice_runner import run_spice_simulation


# A handful of configs spanning different voltage/load/stage combos.
# More spread here = a calibration that generalizes better, not just
# fits one operating point.
CALIBRATION_CONFIGS = [
    DesignConfig(supply_voltage=1.0, load_capacitance=50e-15, num_stages=3),
    DesignConfig(supply_voltage=1.5, load_capacitance=50e-15, num_stages=3),
    DesignConfig(supply_voltage=1.0, load_capacitance=100e-15, num_stages=3),
    DesignConfig(supply_voltage=1.0, load_capacitance=50e-15, num_stages=5),
]


def _power_unit(cfg: DesignConfig) -> float:
    """Analytical dynamic power computed with k_dyn forced to 1."""
    unit_cfg = replace(cfg, k_dyn=1.0)
    return electrical_model(unit_cfg)["p_dynamic_W"]


def _delay_unit(cfg: DesignConfig) -> float:
    """
    Analytical delay is linear in r_on_ref_ohm through r_eq. We can't
    pass r_on_ref_ohm directly into electrical_model (it's a local
    constant there), so recompute the per-unit delay formula here
    directly, mirroring electrical_model()'s math with r_on_ref_ohm=1.
    """
    r_eq_unit = 1.0 * (1 + 0.1 * (cfg.fanout - 1))
    t_pd_per_stage_unit = 0.69 * r_eq_unit * cfg.load_capacitance
    return t_pd_per_stage_unit * cfg.num_stages


def calibrate(configs=None, ngspice_path: str = "ngspice") -> dict:
    if configs is None:
        configs = CALIBRATION_CONFIGS

    power_spice, power_unit = [], []
    delay_spice, delay_unit = [], []

    print("=== Running SPICE across calibration configs ===")
    for i, cfg in enumerate(configs, 1):
        print(f"  [{i}/{len(configs)}] V={cfg.supply_voltage} "
              f"C={cfg.load_capacitance:.0e} n={cfg.num_stages} ...")
        spice = run_spice_simulation(cfg, ngspice_path=ngspice_path)

        power_spice.append(spice["p_total_W"])
        power_unit.append(_power_unit(cfg))
        delay_spice.append(spice["tpd_s"])
        delay_unit.append(_delay_unit(cfg))

    # Closed-form least-squares scale factors
    k_dyn_fit = (
        sum(s * u for s, u in zip(power_spice, power_unit))
        / sum(u * u for u in power_unit)
    )
    r_on_ref_ohm_fit = (
        sum(s * u for s, u in zip(delay_spice, delay_unit))
        / sum(u * u for u in delay_unit)
    )

    return {
        "k_dyn_calibrated": k_dyn_fit,
        "r_on_ref_ohm_calibrated": r_on_ref_ohm_fit,
        "n_configs_used": len(configs),
        "raw": {
            "power_spice": power_spice,
            "power_unit": power_unit,
            "delay_spice": delay_spice,
            "delay_unit": delay_unit,
        },
    }


def verify_calibration(result: dict, configs=None) -> None:
    """Re-check error % after applying the calibrated constants."""
    if configs is None:
        configs = CALIBRATION_CONFIGS

    k_dyn = result["k_dyn_calibrated"]
    r_on_ref_ohm = result["r_on_ref_ohm_calibrated"]

    print()
    print("=== Post-calibration check ===")
    print(f"{'Config':30s}{'Delay err':>12s}{'Power err':>12s}")

    for cfg, p_spice, p_unit, d_spice, d_unit in zip(
        configs,
        result["raw"]["power_spice"], result["raw"]["power_unit"],
        result["raw"]["delay_spice"], result["raw"]["delay_unit"],
    ):
        p_analytical = k_dyn * p_unit
        d_analytical = r_on_ref_ohm * d_unit
        p_err = abs(p_analytical - p_spice) / p_spice * 100
        d_err = abs(d_analytical - d_spice) / d_spice * 100
        label = f"V={cfg.supply_voltage} C={cfg.load_capacitance:.0e} n={cfg.num_stages}"
        print(f"{label:30s}{d_err:11.1f}%{p_err:11.1f}%")


if __name__ == "__main__":
    result = calibrate()

    print()
    print("=== Calibrated constants ===")
    print(f"  k_dyn          = {result['k_dyn_calibrated']:.4f}")
    print(f"  r_on_ref_ohm   = {result['r_on_ref_ohm_calibrated']:.2f}")
    print()
    print("Paste these into DesignConfig defaults (config/design_config.py)")
    print("and into the r_on_ref_ohm constant inside electrical_model()")
    print("(cryoq_phase1_analytical_models.py) to lock in the calibration.")

    verify_calibration(result)