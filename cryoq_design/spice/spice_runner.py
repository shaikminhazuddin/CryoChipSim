"""
CryoQ-Design — Phase 2: SPICE runner + result parser
=====================================================

Generates a netlist, runs ngspice in batch mode, and parses
the .measure results (tpd, i_avg).

Requires ngspice to be installed and available on PATH.
Verify with:

    ngspice -v
"""

import re
import subprocess
from pathlib import Path

from cryoq_design.config.design_config import DesignConfig
from cryoq_design.spice.netlist_generator import generate_inverter_chain_netlist


# Directory for debugging files
DEBUG_DIR = Path(__file__).parent / "_debug"


# Matches lines such as:
# tpd    =  2.73350e-10
# i_avg  = -1.50096e-05
_MEASURE_RE = re.compile(
    r"^\s*(\w+)\s*=\s*([-\d.eE+]+)",
    re.MULTILINE,
)


def parse_ngspice_output(output_text: str) -> dict:
    """
    Extract .measure results from ngspice output.

    Returns:
        {
            "tpd": 2.7335e-10,
            "i_avg": -1.50096e-05
        }
    """

    results = {}

    for match in _MEASURE_RE.finditer(output_text):
        name, value_str = match.groups()

        try:
            results[name] = float(value_str)
        except ValueError:
            continue

    return results


def run_spice_simulation(
    cfg: DesignConfig,
    ngspice_path: str = "ngspice",
) -> dict:
    """
    Generate the SPICE netlist, run ngspice, and return
    parsed propagation delay and power.

    Returns:
        {
            "tpd_s": ...,
            "p_total_W": ...,
            "raw_measures": ...
        }
    """

    # ---------------------------------------------------------
    # 1. Generate netlist
    # ---------------------------------------------------------

    netlist_text = generate_inverter_chain_netlist(cfg)

    DEBUG_DIR.mkdir(parents=True, exist_ok=True)

    netlist_path = DEBUG_DIR / "netlist.cir"
    log_path = DEBUG_DIR / "ngspice_output.log"

    netlist_path.write_text(
        netlist_text,
        encoding="utf-8",
    )

    # ---------------------------------------------------------
    # 2. Run ngspice
    # ---------------------------------------------------------

    try:
        proc = subprocess.run(
            [
                ngspice_path,
                "-b",
                "-o",
                str(log_path),
                str(netlist_path),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

    except FileNotFoundError as exc:
        raise FileNotFoundError(
            "ngspice was not found on PATH.\n"
            "Run `ngspice -v` in the terminal to verify "
            "your installation."
        ) from exc

    # ---------------------------------------------------------
    # 3. Read ngspice output
    # ---------------------------------------------------------

    log_text = ""

    if log_path.exists():
        log_text = log_path.read_text(
            encoding="utf-8",
            errors="ignore",
        )

    combined_output = (
        log_text
        + "\n"
        + proc.stdout
        + "\n"
        + proc.stderr
    )

    # ---------------------------------------------------------
    # 4. Parse measurements
    # ---------------------------------------------------------

    parsed = parse_ngspice_output(combined_output)

    # ---------------------------------------------------------
    # 5. Validate measurements
    # ---------------------------------------------------------

    if "tphl" not in parsed or "tplh" not in parsed or "i_avg" not in parsed:

        raise RuntimeError(
            "ngspice ran, but tpd/i_avg were not found.\n\n"
            f"ngspice exit code: {proc.returncode}\n"
            f"Debug directory: {DEBUG_DIR}\n"
            f"Netlist: {netlist_path}\n"
            f"Output log: {log_path}\n\n"
            "----- ngspice output -----\n"
            + combined_output
        )

    # ---------------------------------------------------------
    # 6. Convert measurements
    # ---------------------------------------------------------

    # Propagation delay
    tphl_s = abs(parsed["tphl"])
    tplh_s = abs(parsed["tplh"])

    # Average propagation delay:
    # tPHL = output high-to-low transition
    # tPLH = output low-to-high transition
    tpd_s = (tphl_s + tplh_s) / 2.0

    # NGSpice current through the supply voltage source can
    # be negative because of its sign convention.
    # For power consumption we use the magnitude.
    i_avg_A = abs(parsed["i_avg"])

    # P = V × I
    p_total_W = cfg.supply_voltage * i_avg_A

    # ---------------------------------------------------------
    # 7. Return results
    # ---------------------------------------------------------

    return {
        "tphl_s": tphl_s,
        "tplh_s": tplh_s,
        "tpd_s": tpd_s,
        "p_total_W": p_total_W,
        "raw_measures": parsed,
    }

# -------------------------------------------------------------
# Standalone test
# -------------------------------------------------------------

if __name__ == "__main__":

    cfg = DesignConfig()

    result = run_spice_simulation(cfg)

    print()
    print("=== CryoQ-Design Phase 2 — SPICE Result ===")
    print()

    print(
        f"Propagation delay : "
        f"{result['tpd_s']:.6e} s"
    )

    print(
        f"SPICE power       : "
        f"{result['p_total_W']:.6e} W"
    )

    print(
        f"Raw measurements  : "
        f"{result['raw_measures']}"
    )