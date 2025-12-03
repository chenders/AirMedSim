# Vulture whitelist file
# This file contains known false positives for vulture dead code detection
# Items listed here will be ignored by vulture

# Function parameters intentionally unused for API design/future use
# These parameters are documented and part of the public API signature

# cost_benefit.py - parameters for future effectiveness metric calculations
effectiveness_metric  # noqa: F821 - IncrementalCostEffectiveness.calculate_incremental_analysis parameter
num_ambulances_ground  # noqa: F821 - calculate_policy_costs parameter for future vehicle cost modeling
num_ambulances_air  # noqa: F821 - calculate_policy_costs parameter for future vehicle cost modeling

# optimal_positioning.py - parameter for optimization algorithm
utilization_forecasts  # noqa: F821 - optimize_allocation parameter for future utilization-based positioning

# routing.py - parameter used in distance matrix lookup
tolerance  # noqa: F821 - _find_hospital_id_by_coords parameter for coordinate matching
