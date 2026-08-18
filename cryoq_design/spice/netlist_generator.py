"""
CryoQ-Design — Phase 2: SPICE netlist generator
==================================================

Builds an ngspice netlist for an N-stage CMOS inverter chain that
mirrors the SAME parameters used in the Phase 1 analytical model
(supply voltage, load capacitance, num_stages, switching frequency),
so the two can be compared apples-to-apples.

IMPORTANT — scope/honesty note for your report:
  The MOSFET model parameters below (VTO, KP, LAMBDA) are GENERIC
  educational LEVEL=1 SPICE parameters, not a real foundry PDK and
  not cryo-characterized. Real MOSFET behavior changes significantly
  at cryogenic temperatures (threshold voltage shift, mobility
  increase, kink effect) — this generic model does NOT capture that.
  This netlist validates your Phase-1 ELECTRICAL equations at a
  room-temperature-equivalent operating point; it does not itself
  add cryo-physics. Say this explicitly in your report — it's a
  legitimate and common simplification for a student MVP, but only
  if you're upfront about it.
"""

from cryoq_design.config.design_config import DesignConfig


# Generic educational LEVEL=1 MOSFET parameters (order-of-magnitude,
# loosely 180nm-class). Not derived from any real foundry PDK.
NMOS_MODEL = "LEVEL=1 VTO=0.4 KP=200e-6 LAMBDA=0.01"
PMOS_MODEL = "LEVEL=1 VTO=-0.4 KP=100e-6 LAMBDA=0.01"

# Transistor sizing (W/L in um). PMOS sized ~2x NMOS to balance
# rise/fall drive strength (compensates for lower hole mobility).
NMOS_WL = "W=1u L=0.18u"
PMOS_WL = "W=2u L=0.18u"


def generate_inverter_chain_netlist(cfg: DesignConfig) -> str:
    """
    Returns the full ngspice netlist text (as a string) for an
    N-stage inverter chain, ready to write to a .cir file.
    """
    V = cfg.supply_voltage
    C = cfg.load_capacitance
    n = cfg.num_stages
    f = cfg.switching_freq
    period = 1.0 / f
    rise_fall = period * 0.05  # 5% of period for input edge rate

    lines = []
    lines.append("* CryoQ-Design Phase 2 -- N-stage CMOS inverter chain")
    lines.append(f"* Auto-generated from DesignConfig: V={V}, C={C}, n={n}, f={f}")
    lines.append("")
    lines.append(f".model NMOS_MODEL NMOS ({NMOS_MODEL})")
    lines.append(f".model PMOS_MODEL PMOS ({PMOS_MODEL})")
    lines.append("")

    # Set the SPICE simulation temperature from DesignConfig.
    lines.append(f".temp {cfg.stage_temp_K}")
    lines.append("")

    lines.append(f"Vvdd VDD 0 DC {V}")

    lines.append(
        f"Vin in 0 PULSE(0 {V} 0 {rise_fall:.3e} {rise_fall:.3e} "
        f"{period/2:.3e} {period:.3e})"
    )
    lines.append("")

    # Build the inverter chain: node "in" -> n1 -> n2 -> ... -> nN
    prev_node = "in"
    for i in range(1, n + 1):
        out_node = f"n{i}"
        lines.append(f"* --- Stage {i} ---")
        lines.append(f"M{i}p {out_node} {prev_node} VDD VDD PMOS_MODEL {PMOS_WL}")
        lines.append(f"M{i}n {out_node} {prev_node} 0 0 NMOS_MODEL {NMOS_WL}")
        lines.append(f"Cload{i} {out_node} 0 {C}")
        lines.append("")
        prev_node = out_node

    total_time = period * 5  # simulate 5 clock periods
    timestep = period / 200  # fine enough resolution for delay measurement

    lines.append(f".tran {timestep:.3e} {total_time:.3e}")
    lines.append("")

    # Propagation delay: input 50% rise -> first stage output 50% fall
# Falling output: input rises -> NMOS pulls n1 down
    lines.append(
        f".measure tran tphl trig v(in) val={V/2:.4f} rise=2 "
        f"targ v(n1) val={V/2:.4f} fall=2"
    )

    # Rising output: input falls -> PMOS pulls n1 up
    lines.append(
        f".measure tran tplh trig v(in) val={V/2:.4f} fall=2 "
        f"targ v(n1) val={V/2:.4f} rise=2"
    )
    # Average supply current over the last 2 periods (steady-state window)
    t_start = total_time - 2 * period
    lines.append(
        f".measure tran i_avg avg i(vvdd) from={t_start:.3e} to={total_time:.3e}"
    )
    lines.append("")
    # No .control block: in ngspice batch mode (-b), .measure statements
    # in the netlist print their results automatically once the .tran
    # analysis finishes. A .control block with its own "run" command can
    # interfere with this on some ngspice builds (notably Windows) and
    # produce no printed output at all -- keep this section simple.
    lines.append(".end")

    return "\n".join(lines)


if __name__ == "__main__":
    cfg = DesignConfig()
    netlist_text = generate_inverter_chain_netlist(cfg)
    print(netlist_text)