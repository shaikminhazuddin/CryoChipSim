"""
CryoQ-Design — Phase 2: Separate NMOS/PMOS delay calibration
"""

from dataclasses import replace

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.electrical.cryoq_phase1_analytical_models import electrical_model
from cryoq_design.spice.spice_runner import run_spice_simulation


CALIBRATION_CONFIGS = [
    DesignConfig(supply_voltage=1.0, load_capacitance=50e-15, num_stages=3),
    DesignConfig(supply_voltage=1.5, load_capacitance=50e-15, num_stages=3),
    DesignConfig(supply_voltage=1.0, load_capacitance=100e-15, num_stages=3),
    DesignConfig(supply_voltage=1.0, load_capacitance=50e-15, num_stages=5),
]


def _power_unit(cfg: DesignConfig) -> float:
    unit_cfg = replace(cfg, k_dyn=1.0)
    return electrical_model(unit_cfg)["p_dynamic_W"]


def _delay_unit(cfg: DesignConfig) -> float:
    """
    Delay sensitivity for one ohm of effective resistance.
    """
    fanout_factor = 1 + 0.1 * (cfg.fanout - 1)
    return 0.69 * fanout_factor * cfg.load_capacitance * cfg.num_stages


def calibrate(configs=None, ngspice_path: str = "ngspice") -> dict:
    if configs is None:
        configs = CALIBRATION_CONFIGS

    power_spice = []
    power_unit = []

    tphl_spice = []
    tplh_spice = []
    delay_unit = []

    print("=== Running SPICE across calibration configs ===")

    for i, cfg in enumerate(configs, 1):
        print(
            f"  [{i}/{len(configs)}] "
            f"V={cfg.supply_voltage} "
            f"C={cfg.load_capacitance:.0e} "
            f"n={cfg.num_stages} ..."
        )

        spice = run_spice_simulation(
            cfg,
            ngspice_path=ngspice_path,
        )

        power_spice.append(spice["p_total_W"])
        power_unit.append(_power_unit(cfg))

        tphl_spice.append(spice["tphl_s"])
        tplh_spice.append(spice["tplh_s"])
        delay_unit.append(_delay_unit(cfg))

    # Dynamic-power calibration
    k_dyn_fit = (
        sum(s * u for s, u in zip(power_spice, power_unit))
        / sum(u * u for u in power_unit)
    )

    # Separate NMOS and PMOS resistance calibration
    r_nmos_fit = (
        sum(s * u for s, u in zip(tphl_spice, delay_unit))
        / sum(u * u for u in delay_unit)
    )

    r_pmos_fit = (
        sum(s * u for s, u in zip(tplh_spice, delay_unit))
        / sum(u * u for u in delay_unit)
    )

    return {
        "k_dyn_calibrated": k_dyn_fit,
        "r_nmos_ref_ohm_calibrated": r_nmos_fit,
        "r_pmos_ref_ohm_calibrated": r_pmos_fit,
        "n_configs_used": len(configs),
        "raw": {
            "power_spice": power_spice,
            "power_unit": power_unit,
            "tphl_spice": tphl_spice,
            "tplh_spice": tplh_spice,
            "delay_unit": delay_unit,
        },
    }


def verify_calibration(result: dict, configs=None) -> None:
    if configs is None:
        configs = CALIBRATION_CONFIGS

    k_dyn = result["k_dyn_calibrated"]
    r_nmos = result["r_nmos_ref_ohm_calibrated"]
    r_pmos = result["r_pmos_ref_ohm_calibrated"]

    print()
    print("=== Post-calibration check ===")
    print(
        f"{'Config':30s}"
        f"{'tpHL err':>12s}"
        f"{'tpLH err':>12s}"
        f"{'Power err':>12s}"
    )

    for (
        cfg,
        p_spice,
        p_unit,
        tphl,
        tplh,
        d_unit,
    ) in zip(
        configs,
        result["raw"]["power_spice"],
        result["raw"]["power_unit"],
        result["raw"]["tphl_spice"],
        result["raw"]["tplh_spice"],
        result["raw"]["delay_unit"],
    ):
        p_analytical = k_dyn * p_unit
        tphl_analytical = r_nmos * d_unit
        tplh_analytical = r_pmos * d_unit

        p_err = abs(p_analytical - p_spice) / p_spice * 100
        tphl_err = abs(tphl_analytical - tphl) / tphl * 100
        tplh_err = abs(tplh_analytical - tplh) / tplh * 100

        label = (
            f"V={cfg.supply_voltage} "
            f"C={cfg.load_capacitance:.0e} "
            f"n={cfg.num_stages}"
        )

        print(
            f"{label:30s}"
            f"{tphl_err:11.1f}%"
            f"{tplh_err:11.1f}%"
            f"{p_err:11.1f}%"
        )


if __name__ == "__main__":
    result = calibrate()

    print()
    print("=== Calibrated constants ===")
    print(f"  k_dyn             = {result['k_dyn_calibrated']:.4f}")
    print(
        f"  r_nmos_ref_ohm    = "
        f"{result['r_nmos_ref_ohm_calibrated']:.2f}"
    )
    print(
        f"  r_pmos_ref_ohm    = "
        f"{result['r_pmos_ref_ohm_calibrated']:.2f}"
    )

    print()
    print("These are calibration results only.")
    print("Do NOT paste them into the analytical model yet.")

    verify_calibration(result)