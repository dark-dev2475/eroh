"""
Configuration parameters for the renewable energy optimization system (P90 and tightened params)
"""
# Regions and horizon
REGIONS = ['North', 'South', 'East', 'West', 'Central']
TIME_HORIZON = 24  # hours

# Capacity (MW) per region (12 GW total: 60% wind = 7200 MW, 40% solar = 4800 MW)
CAPACITY_PER_REGION = {
    'North': {'wind': 1440, 'solar': 960},   # 2400 MW
    'South': {'wind': 1440, 'solar': 960},   # 2400 MW
    'East': {'wind': 1440, 'solar': 960},    # 2400 MW
    'West': {'wind': 1440, 'solar': 960},    # 2400 MW
    'Central': {'wind': 1440, 'solar': 960}  # 2400 MW
}

# Storage Parameters (per-region) - FINAL OPTIMIZATION for 97% reliability
STORAGE_CONFIG = {
    'North': {'type': 'battery', 'capacity_mwh': 1400, 'power_mw': 550, 'eff_charge': 0.95, 'eff_discharge': 0.95},
    'South': {'type': 'pumped_hydro', 'capacity_mwh': 3200, 'power_mw': 750, 'eff_charge': 0.85, 'eff_discharge': 0.87},
    'East': {'type': 'battery', 'capacity_mwh': 1400, 'power_mw': 550, 'eff_charge': 0.95, 'eff_discharge': 0.95},
    'West': {'type': 'battery', 'capacity_mwh': 1400, 'power_mw': 550, 'eff_charge': 0.95, 'eff_discharge': 0.95},
    'Central': {'type': 'pumped_hydro', 'capacity_mwh': 2600, 'power_mw': 650, 'eff_charge': 0.85, 'eff_discharge': 0.87}
}

# Transmission network (example directed edges with capacity MW)
TRANSMISSION_CAPACITY = {
    ('North', 'Central'): 800,
    ('North', 'West'): 600,
    ('South', 'Central'): 700,
    ('South', 'East'): 650,
    ('East', 'Central'): 750,
    ('West', 'Central'): 850,
    ('Central', 'North'): 800,
    ('Central', 'South'): 700,
    ('Central', 'East'): 750,
    ('Central', 'West'): 850,
    ('West', 'North'): 600,
    ('East', 'South'): 650
}

TRANSMISSION_LOSS = {k: (0.03 if v<=500 else 0.05) for k,v in TRANSMISSION_CAPACITY.items()}  # simple rule

# Weather risk params
SOLAR_CV = 0.15
WIND_CV = 0.25
P90_K = 1.28  # use mu - 1.28*sigma for P90
USE_MEAN_FOR_CAPACITY = True  # Set True to use mean instead of P90 in generation capacity constraints (P90 used only for reserve)

# Market (INR/MWh) - typical ranges used for synthetic price generation
PRICE_RANGES = {
    'off_peak': (2500, 3500),
    'morning_peak': (4500, 6000),
    'afternoon': (3800, 5200),
    'evening_peak': (5500, 7500)
}
PRICE_VOLATILITY = 0.20

# Cost params (updated realistic ranges)
COST_STORAGE = 50.0        # INR/MWh (battery degradation + O&M)
COST_WHEELING = 100.0      # INR/MWh (POC/wheeling)
COST_CURTAILMENT = 500.0   # INR/MWh
COST_VOLL = 100000.0       # INR/MWh (EXTREMELY high to force 97% reliability)

# Operational constraints
RESERVE_REQUIREMENT = 0.02  # Base reserve (adaptive in tight hours)
INITIAL_SOC_FRACTION = 0.90  # START with 90% charge (maximum readiness)
TERMINAL_SOC_MIN_FRACTION = 0.35  # Allow deeper discharge for peak coverage

# Baseline metrics
BASELINE_LOSS_FRAC = 0.11
LOSS_TARGET_FRAC = 0.8 * BASELINE_LOSS_FRAC  # 20% reduction

# KPI target (explicit reliability constraint)
RELIABILITY_TARGET = 0.97  # STRICT: enforce 97% overall reliability

# Solver options
SOLVER_TIME_LIMIT = 30  # seconds (small horizon fast solve)
