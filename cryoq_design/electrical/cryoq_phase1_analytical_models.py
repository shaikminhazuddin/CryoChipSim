"""
CryoQ-Design — Phase 1: Analytical Electrical Model
=====================================================

Closed-form electrical model for a CMOS inverter-chain driver stage
(stand-in for a qubit-control line driver — simple on purpose).

This is a SIMULATION/ANALYTICAL prototype, not a hardware model.
Constants are textbook-typical for 28nm-class bulk CMOS — order of
magnitude realism, not foundry-accurate. Document this in your report.

Next step (Phase 2): validate this against an ngspice netlist of the
same circuit.
"""

from cryoq_design.config.design_config import DesignConfig


def electrical_model(cfg: DesignConfig) -> dict:
    """
    Returns dynamic power, static (leakage) power, total power,
    and propagation delay for the driver chain.

    Dynamic power:  P_dyn = k * alpha * C_L * V^2 * f
    Leakage power:  scaled down from a 300K reference using an empirical
                    exponential suppression with temperature.
    Delay (Elmore-style estimate): t_pd ~ 0.69 * R_eq * C_L per stage.
    """
    V = cfg.supply_voltage
    C = cfg.load_capacitance
    f = cfg.switching_freq
    alpha = cfg.activity_factor
    n = cfg.num_stages

    # --- Dynamic power ---
    p_dyn_per_stage = cfg.k_dyn * alpha * C * V**2 * f
    p_dyn_total = p_dyn_per_stage * n

    # --- Static / leakage power ---
    area_um2 = n * 1.0  # placeholder ~1 um^2 active area per stage
    temp_ratio = max(cfg.stage_temp_K / 300.0, 1e-6)
    leakage_suppression = temp_ratio ** cfg.leakage_temp_exponent
    p_leak_total = cfg.leakage_ref_W_per_um2 * area_um2 * leakage_suppression

    p_total = p_dyn_total + p_leak_total

        # --- Propagation delay ---
    # Physics-informed separate NMOS/PMOS effective-resistance model.
    #
    # For a MOSFET operating approximately in the linear region:
    #
    #     R_on ≈ 1 / (KP * (W/L) * (VGS - VTH))
    #
    # This gives the delay model explicit dependence on supply voltage,
    # threshold voltage, transistor drive strength, and sizing.

    V_TH_NMOS = 0.4
    V_TH_PMOS = 0.4

    # These match the educational MOSFET models in netlist_generator.py.
    KP_NMOS = 200e-6
    KP_PMOS = 100e-6

    # These match the transistor dimensions in the SPICE netlist.
    W_NMOS = 1.0
    W_PMOS = 2.0
    L_NMOS = 0.18
    L_PMOS = 0.18

    # Effective resistance scale.
    # This is a compact analytical approximation, not a foundry parameter.
    R_SCALE = 1.0

    nmos_overdrive = max(V - V_TH_NMOS, 1e-3)
    pmos_overdrive = max(V - V_TH_PMOS, 1e-3)

    # NMOS pull-down resistance.
    r_nmos = R_SCALE / (
        KP_NMOS * (W_NMOS / L_NMOS) * nmos_overdrive
    )

    # PMOS pull-up resistance.
    r_pmos = R_SCALE / (
        KP_PMOS * (W_PMOS / L_PMOS) * pmos_overdrive
    )

    # Fanout increases the effective delay.
    fanout_factor = 1 + 0.1 * (cfg.fanout - 1)

    r_nmos *= fanout_factor
    r_pmos *= fanout_factor

    # Input rising → NMOS discharges output.
    t_phl_per_stage = 0.69 * r_nmos * C

    # Input falling → PMOS charges output.
    t_plh_per_stage = 0.69 * r_pmos * C

    # Average rise/fall propagation delay.
    t_pd_per_stage = (
        t_phl_per_stage + t_plh_per_stage
    ) / 2.0

    t_pd_total = t_pd_per_stage * n
    return {
        "p_dynamic_W": p_dyn_total,
        "p_leakage_W": p_leak_total,
        "p_total_W": p_total,
        "propagation_delay_s": t_pd_total,
        "latency_s": t_pd_total,
    }


if __name__ == "__main__":
    cfg = DesignConfig()
    result = electrical_model(cfg)
    print("=== Electrical model demo ===")
    for k, v in result.items():
        print(f"  {k}: {v:.4e}")