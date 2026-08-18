from cryoq_design.config.design_config import DesignConfig
from cryoq_design.spice.spice_runner import run_spice_simulation
from cryoq_design.electrical.cryoq_phase1_analytical_models import electrical_model


# These configurations were NOT used during calibration.
UNSEEN_CONFIGS = [
    DesignConfig(
        supply_voltage=1.1,
        load_capacitance=60e-15,
        num_stages=3,
    ),
    DesignConfig(
        supply_voltage=1.3,
        load_capacitance=80e-15,
        num_stages=4,
    ),
    DesignConfig(
        supply_voltage=1.4,
        load_capacitance=60e-15,
        num_stages=5,
    ),
]


print("=== Multi-Configuration Unseen Validation ===")
print()

for i, cfg in enumerate(UNSEEN_CONFIGS, 1):

    analytical = electrical_model(cfg)
    spice = run_spice_simulation(cfg)

    analytical_delay = analytical["propagation_delay_s"]
    spice_delay = spice["tpd_s"]

    analytical_power = analytical["p_total_W"]
    spice_power = spice["p_total_W"]

    delay_error = (
        abs(analytical_delay - spice_delay)
        / spice_delay
        * 100
    )

    power_error = (
        abs(analytical_power - spice_power)
        / spice_power
        * 100
    )

    print(f"--- Test {i} ---")
    print(
        f"V={cfg.supply_voltage} V, "
        f"C={cfg.load_capacitance:.2e} F, "
        f"stages={cfg.num_stages}"
    )

    print(f"Analytical delay : {analytical_delay:.6e} s")
    print(f"SPICE delay      : {spice_delay:.6e} s")
    print(f"Delay error      : {delay_error:.2f}%")

    print(f"Analytical power : {analytical_power:.6e} W")
    print(f"SPICE power      : {spice_power:.6e} W")
    print(f"Power error      : {power_error:.2f}%")
    print()

print("=== Validation complete ===")