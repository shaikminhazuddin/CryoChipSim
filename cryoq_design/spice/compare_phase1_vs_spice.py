"""
CryoQ-Design — Phase 2: Compare analytical model vs SPICE
=============================================================

Runs the same DesignConfig through both the Phase 1 analytical model
and the SPICE netlist, and reports the percentage error between them.

This is the actual "SPICE-based validation" deliverable from the
original project brief. Run this and paste the output table into
your report.
"""

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.electrical.cryoq_phase1_analytical_models import electrical_model
from cryoq_design.spice.spice_runner import run_spice_simulation


def percent_error(analytical: float, spice: float) -> float:
    if spice == 0:
        return float("inf")
    return abs(analytical - spice) / abs(spice) * 100.0


def compare(cfg: DesignConfig) -> dict:
    analytical = electrical_model(cfg)
    spice = run_spice_simulation(cfg)

    delay_error = percent_error(analytical["propagation_delay_s"], spice["tpd_s"])
    power_error = percent_error(analytical["p_total_W"], spice["p_total_W"])

    return {
        "config": cfg,
        "analytical": {
            "propagation_delay_s": analytical["propagation_delay_s"],
            "p_total_W": analytical["p_total_W"],
        },
        "spice": {
            "propagation_delay_s": spice["tpd_s"],
            "p_total_W": spice["p_total_W"],
        },
        "delay_error_pct": delay_error,
        "power_error_pct": power_error,
    }


def print_comparison(result: dict) -> None:
    print("=== Phase 1 analytical model vs SPICE ===")
    print(f"{'':20s}{'Analytical':>16s}{'SPICE':>16s}{'Error':>10s}")
    a, s = result["analytical"], result["spice"]
    print(
        f"{'Propagation delay':20s}"
        f"{a['propagation_delay_s']:16.4e}"
        f"{s['propagation_delay_s']:16.4e}"
        f"{result['delay_error_pct']:9.1f}%"
    )
    print(
        f"{'Total power':20s}"
        f"{a['p_total_W']:16.4e}"
        f"{s['p_total_W']:16.4e}"
        f"{result['power_error_pct']:9.1f}%"
    )
    print()
    if result["delay_error_pct"] > 30 or result["power_error_pct"] > 30:
        print(
            "Error exceeds 30% — this is expected on your first run with "
            "guessed constants (k_dyn, r_on_ref_ohm). Next step: adjust "
            "those constants in DesignConfig/electrical_model until the "
            "analytical numbers track SPICE more closely. This calibration "
            "step IS the point of Phase 2 — don't skip it."
        )
    else:
        print("Reasonable agreement (<30% error) for an MVP-level analytical model.")


if __name__ == "__main__":
    cfg = DesignConfig()
    result = compare(cfg)
    print_comparison(result)