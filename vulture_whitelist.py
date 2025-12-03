# Vulture whitelist - these are intentionally unused or false positives
# See: https://github.com/jendrikseipp/vulture

# =============================================================================
# Function parameters intentionally unused for API design/future use
# These parameters are documented and part of the public API signature
# =============================================================================

# cost_benefit.py - parameters for future effectiveness metric calculations
effectiveness_metric  # noqa: F821 - IncrementalCostEffectiveness.calculate_incremental_analysis parameter
num_ambulances_ground  # noqa: F821 - calculate_policy_costs parameter for future vehicle cost modeling
num_ambulances_air  # noqa: F821 - calculate_policy_costs parameter for future vehicle cost modeling

# optimal_positioning.py - parameter for optimization algorithm
utilization_forecasts  # noqa: F821 - optimize_allocation parameter for future utilization-based positioning

# routing.py - parameter used in distance matrix lookup
tolerance  # noqa: F821 - _find_hospital_id_by_coords parameter for coordinate matching

# =============================================================================
# Repository pattern public methods
# Public API methods that may not be called internally but are part of the interface
# =============================================================================

_.upsert_hospitals  # HospitalRepository public API
_.get_hospitals  # HospitalRepository public API
_.get_hospital_count  # HospitalRepository public API
_.create_simulation_run  # SimulationRepository public API
_.complete_simulation_run  # SimulationRepository public API
_.get_simulation_results  # SimulationRepository public API
_.create_simulation_config  # SimulationRepository public API
_.get_simulation_config  # SimulationRepository public API
_.list_simulation_configs  # SimulationRepository public API
_.update_simulation_config  # SimulationRepository public API
_.delete_simulation_config  # SimulationRepository public API
_.save_transfer_events  # TransferRepository public API
_.get_transfer_events  # TransferRepository public API
_.save_transfer_state_transition  # TransferRepository public API
_.get_transfer_states  # TransferRepository public API
_.upsert_distance_matrix  # RoutingRepository public API
_.get_distance  # RoutingRepository public API
_.get_all_distances  # RoutingRepository public API
_.get_distance_matrix_count  # RoutingRepository public API
_.upsert_ambulance_provider  # AmbulanceRepository public API
_.get_ambulance_providers  # AmbulanceRepository public API

# =============================================================================
# Database facade public methods
# =============================================================================

_.close  # AirMedSimDatabase cleanup method

# =============================================================================
# FastAPI endpoint handlers (called by framework)
# =============================================================================

_.run_simulation  # API endpoint
_.health_check  # API endpoint
_.get_configs  # API endpoint

# =============================================================================
# Pydantic model fields (used for serialization)
# =============================================================================

_.model_config  # Pydantic configuration

# =============================================================================
# Test fixtures (used via pytest dependency injection)
# =============================================================================

_.mock_engine  # Test fixture

# =============================================================================
# Simulation engine public interface
# =============================================================================

_.run  # SimulationEngine entry point
_.get_metrics  # SimulationEngine public method

# =============================================================================
# Dataclass fields that may appear unused
# =============================================================================

_.timestamp  # Event timestamp field
_.metadata  # Event metadata field
