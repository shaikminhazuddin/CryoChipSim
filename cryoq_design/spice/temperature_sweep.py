"""
CryoQ-Design — Phase 3A: SPICE temperature sweep

Runs the same CMOS inverter chain at several temperatures and
reports tpHL, tpLH, average delay, and power.

Some temperatures may fail to converge with the generic educational
LEVEL=1 MOSFET model. Those points are reported as FAILED rather than
stopping the entire sweep.
"""

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.spice.spice_runner import run_spice_simulation


TEMPERATURES_K = [4.0, 40.0, 77.0, 300.0]


def run_temperature_sweep():
    print("=== Phase 3A: SPICE Temperature Sweep ===")
    print()
    print(
        f"{'Temp (K)':>10}"
        f"{'tpHL (s)':>18}"
        f"{'tpLH (s)':>18}"
        f"{'Avg delay (s)':>20}"
        f"{'Power (W)':>18}"
        f"{'Status':>12}"
    )
    print("-" * 100)

    for temp_K in TEMPERATURES_K:
        cfg = DesignConfig(stage_temp_K=temp_K)

        try:
            result = run_spice_simulation(cfg)

            print(
                f"{temp_K:10.1f}"
                f"{result['tphl_s']:18.6e}"
                f"{result['tplh_s']:18.6e}"
                f"{result['tpd_s']:20.6e}"
                f"{result['p_total_W']:18.6e}"
                f"{'OK':>12}"
            )

        except RuntimeError as exc:
            print(
                f"{temp_K:10.1f}"
                f"{'--':>18}"
                f"{'--':>18}"
                f"{'--':>20}"
                f"{'--':>18}"
                f"{'FAILED':>12}"
            )

            print(f"             Reason: {str(exc).splitlines()[0]}")

    print()
    print("=== Temperature sweep complete ===")


if __name__ == "__main__":
    run_temperature_sweep()