"""
CryoQ-Design — shared configuration schema.

Every module (electrical, thermal, quantum, ai_optimizer) imports
DesignConfig from here. Keep this the single source of truth so the
whole pipeline stays wired together as it grows.
"""

from dataclasses import dataclass


@dataclass
class DesignConfig:
    # --- Circuit parameters ---
    supply_voltage: float = 1.0        # V, classical control electronics supply
    load_capacitance: float = 50e-15   # F, output load per stage (~50 fF typical)
    num_stages: int = 3                # number of inverter/driver stages
    fanout: float = 3.0                # electrical fanout per stage (sizing ratio)
    switching_freq: float = 100e6      # Hz, clock/pulse repetition rate
    activity_factor: float = 0.2       # fraction of cycles that actually switch

    # --- Temperature stage ---
    stage_temp_K: float = 4.0          # operating temp of this electronics stage (K)
                                        # typical cryostat stages: 300K, 40K, 4K, 1K, ~15mK

    # --- Process constants (28nm-class bulk CMOS, order-of-magnitude) ---
    process_node_nm: float = 28.0
    k_dyn: float = 1.0                 # dynamic power fitting constant (calibrate in Phase 2)
    leakage_ref_W_per_um2: float = 5e-9  # leakage power density at 300K reference
    leakage_temp_exponent: float = 1.5   # empirical cryo leakage suppression exponent