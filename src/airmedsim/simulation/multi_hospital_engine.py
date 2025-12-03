"""
Multi-hospital simulation engine.

Enhanced simulation engine that coordinates patient transfers across
multiple hospitals with realistic routing and dispatch algorithms.
"""

import logging
import simpy
import numpy as np
from dataclasses import dataclass

logger = logging.getLogger(__name__)

from airmedsim.core.entities import (
    Patient,
    Hospital,
    Ambulance,
    TransferRequest,
    Priority,
    TransportMode,
    TransferState,
    Location,
    ServiceType,
    CrewSchedule,
    ShiftPattern,
)
from airmedsim.utils.config import Config
from airmedsim.utils.routing import RoutingService, get_routing_service
from airmedsim.simulation.dispatch import (
    DispatchStrategy,
    get_dispatch_algorithm,
    DispatchAlgorithm,
)
from airmedsim.simulation.engine import SimulationMetrics
from airmedsim.weather import NOAAWeatherClient, WeatherConditions, WeatherImpact


@dataclass
class TransferOrigin:
    """Represents an origin point for patient transfers (e.g., rural hospital)."""

    location: Location
    name: str
    id: str | None = None  # CMS ID or other identifier
    arrival_rate_per_hour: float = 0.5  # Lower rate for individual origins


class MultiHospitalSimulation:
    """
    Multi-hospital patient transfer coordination simulation.

    Models a network of hospitals with:
    - Multiple transfer origins (rural hospitals, clinics)
    - Multiple destination hospitals with varying capabilities
    - Fleet of ambulances with different types
    - Realistic routing and travel times
    - Configurable dispatch algorithms
    """

    def __init__(
        self,
        config: Config,
        hospitals: list[Hospital],
        dispatch_strategy: DispatchStrategy = DispatchStrategy.CLOSEST_AVAILABLE,
    ):
        """
        Initialize multi-hospital simulation.

        Args:
            config: Configuration object
            hospitals: List of hospitals in the network
            dispatch_strategy: Dispatch algorithm to use
        """
        self.config = config
        self.hospitals = hospitals
        self.dispatch_strategy = dispatch_strategy

        # Simulation environment
        self.env: simpy.Environment | None = None
        self.metrics: SimulationMetrics | None = None
        self.rng: np.random.Generator | None = None

        # Resources
        self.ambulances: list[Ambulance] = []
        self.ambulance_resources: dict[str, simpy.Resource] = {}

        # Services
        self.routing: RoutingService | None = None
        self.dispatcher: DispatchAlgorithm | None = None
        self.weather: NOAAWeatherClient | None = None

        # Transfer origins (will be configured from config or generated)
        self.transfer_origins: list[TransferOrigin] = []

        # Weather tracking
        self.current_weather: WeatherConditions | None = None
        self.weather_impacts: dict[str, WeatherImpact] = {}

    def setup(self):
        """Set up simulation environment and resources."""
        # Create SimPy environment
        self.env = simpy.Environment()

        # Initialize RNG
        self.rng = np.random.default_rng(self.config.simulation.random_seed)

        # Initialize metrics
        self.metrics = SimulationMetrics()

        # Check feature flags
        features = getattr(self.config, "features", None)
        osrm_enabled = getattr(features, "osrm_enabled", False) if features else False
        traffic_enabled = (
            getattr(features, "traffic_enabled", False) if features else False
        )
        weather_enabled = (
            getattr(features, "weather_enabled", False) if features else False
        )

        # Log which features are enabled
        logger.info(
            f"Simulation features: OSRM={osrm_enabled}, "
            f"Traffic={traffic_enabled}, Weather={weather_enabled}"
        )

        # Set up routing service with optional time-of-day multipliers
        time_of_day_multipliers = {}
        if traffic_enabled and hasattr(self.config, "demand"):
            time_of_day_multipliers = getattr(
                self.config.demand, "time_of_day_multipliers", {}
            )

        # Determine routing method - respect both features flag and routing config
        use_osrm = osrm_enabled and self.config.routing.method == "osrm"

        self.routing = get_routing_service(
            osrm_host=self.config.routing.osrm_host,
            use_osrm=use_osrm,
            time_of_day_multipliers=time_of_day_multipliers,
        )

        # Set up dispatch algorithm
        self.dispatcher = get_dispatch_algorithm(self.dispatch_strategy)

        # Set up weather service (optional - only if enabled)
        # Check both features.weather_enabled and weather.enabled for backwards compatibility
        weather_config_enabled = hasattr(self.config, "weather") and getattr(
            self.config.weather, "enabled", False
        )
        if weather_enabled or weather_config_enabled:
            self.weather = NOAAWeatherClient()
            # Initialize with current weather for the simulation region
            # Use first hospital location as reference point
            if self.hospitals:
                ref_location = self.hospitals[0].location
                try:
                    self.current_weather = self.weather.get_weather(
                        ref_location.latitude, ref_location.longitude
                    )
                    # Calculate weather impacts for all locations
                    for hospital in self.hospitals:
                        impact = WeatherImpact.from_conditions(self.current_weather)
                        self.weather_impacts[hospital.id] = impact
                    logger.info("Weather integration enabled and initialized")
                except Exception as e:
                    logger.warning(
                        f"Could not fetch weather data: {e}. "
                        "Running simulation without weather effects."
                    )
                    self.weather = None
        else:
            logger.info("Weather integration disabled")

        # Create ambulances
        self.ambulances = []
        for amb_config in self.config.ambulances:
            location = Location(
                latitude=amb_config["base_lat"],
                longitude=amb_config["base_lon"],
                name=f"Base for {amb_config['id']}",
            )
            # Parse service_type (default: dedicated)
            service_type_str = amb_config.get("service_type", "dedicated").lower()
            service_type = (
                ServiceType.DUAL_USE
                if service_type_str == "dual_use"
                else ServiceType.DEDICATED
            )

            # Parse crew schedule if provided
            crew_schedule = None
            if "crew_schedule" in amb_config:
                crew_config = amb_config["crew_schedule"]
                shift_pattern_str = crew_config.get("shift_pattern", "continuous")
                shift_pattern = ShiftPattern(shift_pattern_str)
                crew_schedule = CrewSchedule(
                    shift_pattern=shift_pattern,
                    shift_start_hour=crew_config.get("shift_start_hour", 8),
                    crews_assigned=crew_config.get("crews_assigned", 3),
                    min_crew_size=crew_config.get("min_crew_size", 2),
                    staffing_factor=crew_config.get("staffing_factor", 0.90),
                    shift_change_minutes=crew_config.get("shift_change_minutes", 30),
                )

            ambulance = Ambulance(
                id=amb_config["id"],
                transport_mode=TransportMode(amb_config["transport_mode"].lower()),
                base_location=location,
                speed_mph=amb_config.get("speed_mph", 50.0),
                max_range_miles=amb_config.get("max_range_miles"),
                service_type=service_type,
                availability_factor=amb_config.get("availability_factor", 1.0),
                operator=amb_config.get("operator"),
                crew_schedule=crew_schedule,
            )
            self.ambulances.append(ambulance)

            # Create SimPy resource for each ambulance
            self.ambulance_resources[ambulance.id] = simpy.Resource(
                self.env, capacity=1
            )

        # Set up transfer origins
        # For Phase 2, we'll use a subset of hospitals as origins
        # In reality, transfers come from smaller rural facilities
        self._setup_transfer_origins()

    def _setup_transfer_origins(self):
        """
        Set up transfer origin points.

        For Phase 2, we'll designate smaller hospitals (Critical Access)
        as transfer origins, with larger hospitals as destinations.
        """
        # If specific origins are configured, use those
        if hasattr(self.config, "transfer_origins") and self.config.transfer_origins:
            for origin_config in self.config.transfer_origins:
                # Support both 'latitude'/'longitude' and 'lat'/'lon' key names
                lat = origin_config.get("latitude", origin_config.get("lat"))
                lon = origin_config.get("longitude", origin_config.get("lon"))
                origin = TransferOrigin(
                    location=Location(
                        latitude=lat,
                        longitude=lon,
                        name=origin_config["name"],
                        id=origin_config["id"],  # Set ID for cache lookups
                    ),
                    name=origin_config["name"],
                    id=origin_config["id"],  # Set ID for database foreign keys
                    arrival_rate_per_hour=origin_config.get("arrival_rate", 0.5),
                )
                self.transfer_origins.append(origin)
        else:
            # Auto-generate: use smaller hospitals as origins
            origin_hospitals = [
                h
                for h in self.hospitals
                if h.total_beds < 50 or h.type == "Critical Access Hospitals"
            ][
                :10
            ]  # Limit to 10 origins for Phase 2

            base_rate = self.config.demand.arrival_rate_per_hour / max(
                len(origin_hospitals), 1
            )

            for hospital in origin_hospitals:
                origin = TransferOrigin(
                    location=hospital.location,
                    name=hospital.name,
                    id=hospital.id,  # Use hospital ID for database foreign keys
                    arrival_rate_per_hour=base_rate,
                )
                self.transfer_origins.append(origin)

    def generate_patient(self) -> Patient:
        """Generate patient with random characteristics."""
        assert self.rng is not None, "Simulation not set up - call setup() first"
        priorities = list(Priority)
        priority_probs = [
            self.config.demand.priority_distribution.get(p.name, 0.0)
            for p in priorities
        ]
        priority_idx = self.rng.choice(len(priorities), p=priority_probs)
        priority = priorities[priority_idx]

        conditions = list(self.config.demand.condition_distribution.keys())
        condition_probs = list(self.config.demand.condition_distribution.values())
        condition_idx = self.rng.choice(len(conditions), p=condition_probs)
        condition = conditions[condition_idx]

        return Patient(priority=priority, condition=condition)

    def can_air_ambulance_operate(self, ambulance: Ambulance) -> bool:
        """
        Check if air ambulance can operate under current weather conditions.

        Args:
            ambulance: Ambulance to check

        Returns:
            True if can operate (or if weather not enabled), False otherwise
        """
        if not ambulance.transport_mode.is_air_transport():
            return True  # Ground ambulances not affected by air restrictions

        # Check if air weather restrictions are enabled in config
        # Default is False, meaning air ambulances can operate in any weather
        if not self.config.features.air_weather_restrictions_enabled:
            return True  # Air weather restrictions disabled

        if not self.weather or not self.current_weather:
            return True  # Weather not enabled or unavailable

        impact = WeatherImpact.from_conditions(self.current_weather)
        return not impact.air_ambulance_restricted

    def _is_fixed_wing(self, ambulance: Ambulance) -> bool:
        """
        Check if ambulance is a fixed-wing aircraft.

        Args:
            ambulance: Ambulance to check

        Returns:
            True if fixed-wing, False if helicopter or ground
        """
        return ambulance.transport_mode == TransportMode.AIR_FIXED_WING

    def _get_air_timing(
        self, ambulance: Ambulance, phase: str, hot_start: bool = False
    ) -> float:
        """
        Get timing for air operations phase based on aircraft type.

        Args:
            ambulance: Ambulance (air vehicle)
            phase: Phase name ("startup", "takeoff", "landing", "shutdown")
            hot_start: Whether this is a hot start (engine still running, quicker)

        Returns:
            Duration in minutes
        """
        assert self.rng is not None, "Simulation not set up"
        air_ops = self.config.air_operations
        is_fixed = self._is_fixed_wing(ambulance)

        # Get mean and std based on aircraft type and phase
        if is_fixed:
            prefix = "fixed_wing"
        else:
            prefix = "helicopter"

        mean = getattr(air_ops, f"{prefix}_{phase}_mean")
        std = getattr(air_ops, f"{prefix}_{phase}_std")

        # Hot start reduces startup time by ~50%
        if hot_start and phase == "startup":
            mean = mean * 0.5
            std = std * 0.5

        return max(0, self.rng.normal(mean, std))

    def _get_cruise_altitude_agl(self, ambulance: Ambulance) -> float:
        """
        Get cruise altitude AGL (Above Ground Level) based on aircraft type.

        Args:
            ambulance: Ambulance (air vehicle)

        Returns:
            Altitude in feet AGL
        """
        air_ops = self.config.air_operations
        if self._is_fixed_wing(ambulance):
            return air_ops.fixed_wing_cruise_altitude_agl
        return air_ops.helicopter_cruise_altitude_agl

    def _is_available_for_interfacility(self, ambulance: Ambulance) -> bool:
        """
        Check if ambulance is available for interfacility transfer.

        For dedicated ambulances, always returns True.
        For dual-use ambulances, uses probabilistic availability based on
        availability_factor (simulating that the ambulance may be busy
        handling 911 calls).

        Args:
            ambulance: Ambulance to check

        Returns:
            True if available for interfacility transfer
        """
        if ambulance.service_type == ServiceType.DEDICATED:
            return True  # Dedicated interfacility units are always available

        # For dual-use ambulances, roll a random check against availability_factor
        # If availability_factor is 0.3, there's a 30% chance the ambulance is available
        return self.rng.random() < ambulance.availability_factor

    def _is_crew_available(self, ambulance: Ambulance) -> bool:
        """
        Check if ambulance has crew available at current simulation time.

        Uses workforce modeling to account for:
        - Shift patterns (24-hour, 12-hour, etc.)
        - Staffing factors (sick days, training, vacation)
        - Shift change periods (reduced availability)

        Args:
            ambulance: Ambulance to check

        Returns:
            True if crew is available, False otherwise
        """
        # Check if crew scheduling is enabled in features
        if not self.config.features.crew_scheduling_enabled:
            return True  # Crew scheduling disabled, always available

        # If no crew schedule defined for this ambulance, assume always available
        if ambulance.crew_schedule is None:
            return True

        # Ensure env and rng are set up
        assert self.env is not None, "Simulation not set up - call setup() first"
        assert self.rng is not None, "Simulation not set up - call setup() first"

        # Check crew availability based on schedule
        return ambulance.crew_schedule.is_crew_available(self.env.now, self.rng)

    def apply_weather_travel_multiplier(
        self, base_duration_minutes: float, ambulance: Ambulance
    ) -> float:
        """
        Apply weather-based travel time multiplier.

        Args:
            base_duration_minutes: Base travel duration
            ambulance: Ambulance being used

        Returns:
            Adjusted duration in minutes
        """
        if not self.weather or not self.current_weather:
            return base_duration_minutes  # No weather effects

        if ambulance.transport_mode.is_air_transport():
            return base_duration_minutes  # Air travel not affected by ground conditions

        impact = WeatherImpact.from_conditions(self.current_weather)
        return base_duration_minutes * impact.ground_travel_multiplier

    def patient_arrival_process(self, origin: TransferOrigin):
        """
        Generator for patient arrivals from a specific origin.

        Args:
            origin: Transfer origin location
        """
        assert self.env is not None, "Simulation not set up"
        assert self.rng is not None, "Simulation not set up"
        assert self.metrics is not None, "Simulation not set up"
        while True:
            # Wait for next arrival
            lambda_per_hour = origin.arrival_rate_per_hour
            if lambda_per_hour <= 0:
                yield self.env.timeout(float("inf"))  # Never arrive
                continue

            inter_arrival_time = self.rng.exponential(60.0 / lambda_per_hour)
            yield self.env.timeout(inter_arrival_time)

            # Generate patient
            patient = self.generate_patient()
            patient.arrival_time = self.env.now

            # Create transfer request
            transfer = TransferRequest(patient=patient, requested_time=self.env.now)

            # Log arrival
            self.metrics.record_event(
                "patient_arrival",
                timestamp=self.env.now,
                patient_id=patient.id,
                origin=origin.id or origin.name,  # Use ID if available
                origin_name=origin.name,  # Keep name for display
                priority=patient.priority.name,
                condition=patient.condition,
            )

            # Start transfer process
            self.env.process(self.transfer_process(transfer, origin))

    def discharge_process(self, hospital: Hospital, patient_id: str, transfer_id: str):
        """
        Process patient discharge after a randomized length of stay.

        This allows bed turnover and more realistic capacity modeling.
        After the length of stay period, the patient is discharged and
        the bed becomes available again.

        Args:
            hospital: Hospital where patient is admitted
            patient_id: ID of the patient
            transfer_id: ID of the transfer (for event tracking)
        """
        assert self.env is not None, "Simulation not set up"
        assert self.rng is not None, "Simulation not set up"

        # Calculate length of stay in minutes (config is in hours)
        length_of_stay_hours = max(
            1.0,  # Minimum 1 hour stay
            self.rng.normal(
                self.config.operations.length_of_stay_mean_hours,
                self.config.operations.length_of_stay_std_hours,
            ),
        )
        length_of_stay_minutes = length_of_stay_hours * 60

        # Wait for length of stay
        yield self.env.timeout(length_of_stay_minutes)

        # Discharge patient, freeing the bed
        if hospital.discharge_patient():
            self.metrics.record_event(
                "patient_discharged",
                timestamp=self.env.now,
                patient_id=patient_id,
                transfer_id=transfer_id,
                hospital=hospital.id,
                hospital_name=hospital.name,
                length_of_stay_hours=length_of_stay_hours,
            )

    def transfer_process(self, transfer: TransferRequest, origin: TransferOrigin):
        """
        Process a patient transfer from origin to destination.

        Args:
            transfer: Transfer request
            origin: Origin location
        """
        assert self.env is not None, "Simulation not set up"
        assert self.rng is not None, "Simulation not set up"
        assert self.metrics is not None, "Simulation not set up"
        assert self.dispatcher is not None, "Simulation not set up"
        assert self.routing is not None, "Simulation not set up"
        request_time = self.env.now

        # Step 1: Select destination hospital
        destination = self.dispatcher.select_destination(
            transfer, self.hospitals, origin.location, self.routing
        )

        if not destination:
            # No suitable destination found
            self.metrics.record_event(
                "transfer_refused",
                timestamp=self.env.now,
                transfer_id=transfer.id,
                reason="no_suitable_hospital",
            )
            return

        transfer.destination_hospital = destination

        # Step 2: Select ambulance
        # Get available ambulances (not currently in use, can operate in weather,
        # available for interfacility transfer, and has crew available)
        available_ambulances = [
            amb
            for amb in self.ambulances
            if self.ambulance_resources[amb.id].count == 0
            and self.can_air_ambulance_operate(amb)
            and self._is_available_for_interfacility(amb)
            and self._is_crew_available(amb)
        ]

        ambulance = self.dispatcher.select_ambulance(
            transfer, available_ambulances, origin.location, self.routing
        )

        if not ambulance:
            # No ambulance available - wait in queue
            # For simplicity in Phase 2, just take the first ambulance resource
            ambulance = self.ambulances[0] if self.ambulances else None

            if not ambulance:
                self.metrics.record_event(
                    "transfer_refused",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    reason="no_ambulance",
                )
                return

        # Request ambulance resource
        amb_resource = self.ambulance_resources[ambulance.id]
        with amb_resource.request() as amb_request:
            yield amb_request

            # Ambulance assigned
            dispatch_time = self.env.now
            transfer.update_state(TransferState.DISPATCHED, dispatch_time)
            transfer.assigned_ambulance = ambulance

            wait_time = dispatch_time - request_time

            # Air ambulances fly direct (haversine), ground ambulances follow roads (OSRM)
            is_air = ambulance.transport_mode.is_air_transport()

            # Get route from ambulance to origin (for en_route_to_scene visualization)
            route_to_origin = self.routing.get_route(
                ambulance.current_location,
                origin.location,
                speed_mph=ambulance.speed_mph,
                simulation_time_minutes=self.env.now,
                is_air_transport=is_air,
            )

            # Get route from origin to destination (for en_route_to_hospital visualization)
            route_to_dest = self.routing.get_route(
                origin.location,
                destination.location,
                speed_mph=ambulance.speed_mph,
                simulation_time_minutes=self.env.now,
                is_air_transport=is_air,
            )

            # Build event data
            # route_geometry is for en_route_to_scene (base → origin)
            event_data = {
                "timestamp": dispatch_time,
                "transfer_id": transfer.id,
                "ambulance_id": ambulance.id,
                "origin": origin.id or origin.name,
                "destination": destination.id,
                "origin_name": origin.name,
                "destination_name": destination.name,
                "origin_lat": origin.location.latitude,
                "origin_lng": origin.location.longitude,
                "destination_lat": destination.location.latitude,
                "destination_lng": destination.location.longitude,
                "route_geometry": (
                    route_to_origin.geometry
                    if hasattr(route_to_origin, "geometry")
                    else None
                ),
                "wait_time": wait_time,
                # Ambulance type info for UI
                "transport_mode": ambulance.transport_mode.value,
                "service_type": ambulance.service_type.value,
                "operator": ambulance.operator,
            }

            # Add weather information if available
            if self.current_weather:
                impact = WeatherImpact.from_conditions(self.current_weather)
                event_data.update(
                    {
                        "weather_temp_f": (
                            self.current_weather.temperature_f
                            if self.current_weather.temperature_f is not None
                            else None
                        ),
                        "weather_precipitation": (
                            self.current_weather.precipitation_type.value
                            if self.current_weather.precipitation_type
                            else None
                        ),
                        "weather_travel_multiplier": impact.ground_travel_multiplier,
                        "weather_air_available": not impact.air_ambulance_restricted,
                    }
                )

            event_timestamp = float(event_data.pop("timestamp"))  # type: ignore[arg-type]
            self.metrics.record_event(
                "ambulance_dispatched", event_timestamp, **event_data
            )

            # Dispatch delay
            dispatch_delay = max(
                0,
                self.rng.normal(
                    self.config.operations.dispatch_time_mean,
                    self.config.operations.dispatch_time_std,
                ),
            )
            yield self.env.timeout(dispatch_delay)

            # Air ambulance: startup and takeoff from base
            if is_air:
                cruise_altitude = self._get_cruise_altitude_agl(ambulance)

                # Aircraft startup (cold start from base)
                startup_time = self._get_air_timing(ambulance, "startup")
                self.metrics.record_event(
                    "aircraft_startup",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    flight_phase="ground",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=ambulance.current_location.latitude,
                    location_lng=ambulance.current_location.longitude,
                    is_hot_start=False,
                )
                yield self.env.timeout(startup_time)

                # Aircraft takeoff (climb to cruise altitude)
                takeoff_time = self._get_air_timing(ambulance, "takeoff")
                self.metrics.record_event(
                    "aircraft_takeoff",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    target_altitude_agl_feet=cruise_altitude,
                    flight_phase="climb",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=ambulance.current_location.latitude,
                    location_lng=ambulance.current_location.longitude,
                )
                yield self.env.timeout(takeoff_time)

            # Travel to origin (using route calculated at dispatch time)
            # Apply weather multiplier to travel time
            travel_time_to_origin = self.apply_weather_travel_multiplier(
                route_to_origin.duration_minutes, ambulance
            )
            yield self.env.timeout(travel_time_to_origin)

            # Air ambulance: landing at scene
            if is_air:
                cruise_altitude = self._get_cruise_altitude_agl(ambulance)
                landing_time = self._get_air_timing(ambulance, "landing")
                self.metrics.record_event(
                    "aircraft_landing",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=cruise_altitude,
                    target_altitude_agl_feet=0.0,
                    flight_phase="descent",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=origin.location.latitude,
                    location_lng=origin.location.longitude,
                )
                yield self.env.timeout(landing_time)

            # Arrive at origin
            arrival_origin_time = self.env.now
            transfer.update_state(TransferState.ARRIVED_AT_ORIGIN, arrival_origin_time)
            ambulance.current_location = origin.location

            # Log ambulance arrival at scene
            self.metrics.record_event(
                "ambulance_arrived_at_scene",
                timestamp=arrival_origin_time,
                transfer_id=transfer.id,
                ambulance_id=ambulance.id,
                origin=origin.id or origin.name,
                origin_name=origin.name,
                origin_lat=origin.location.latitude,
                origin_lng=origin.location.longitude,
                response_time=arrival_origin_time
                - dispatch_time,  # Time from dispatch to arrival
                travel_time_to_origin=travel_time_to_origin,
            )

            # Scene time (load patient)
            scene_time = max(
                0,
                self.rng.normal(
                    self.config.operations.scene_time_mean,
                    self.config.operations.scene_time_std,
                ),
            )
            yield self.env.timeout(scene_time)

            # Log patient loaded
            loaded_time = self.env.now
            self.metrics.record_event(
                "patient_loaded",
                timestamp=loaded_time,
                transfer_id=transfer.id,
                ambulance_id=ambulance.id,
                patient_id=transfer.patient.id,
                origin=origin.id or origin.name,
                origin_name=origin.name,
                scene_time=scene_time,
            )

            # Air ambulance: hot start and takeoff from scene
            if is_air:
                cruise_altitude = self._get_cruise_altitude_agl(ambulance)

                # Hot start (engine may still be warm, quicker startup)
                hot_startup_time = self._get_air_timing(
                    ambulance, "startup", hot_start=True
                )
                self.metrics.record_event(
                    "aircraft_startup",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    flight_phase="ground",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=origin.location.latitude,
                    location_lng=origin.location.longitude,
                    is_hot_start=True,
                )
                yield self.env.timeout(hot_startup_time)

                # Takeoff from scene
                takeoff_time = self._get_air_timing(ambulance, "takeoff")
                self.metrics.record_event(
                    "aircraft_takeoff",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    target_altitude_agl_feet=cruise_altitude,
                    flight_phase="climb",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=origin.location.latitude,
                    location_lng=origin.location.longitude,
                )
                yield self.env.timeout(takeoff_time)

            # Depart from origin
            departure_time = self.env.now
            transfer.update_state(TransferState.IN_TRANSIT, departure_time)

            # Log ambulance departed scene event with route geometry for visualization
            self.metrics.record_event(
                "ambulance_departed_scene",
                timestamp=departure_time,
                transfer_id=transfer.id,
                ambulance_id=ambulance.id,
                patient_id=transfer.patient.id,
                origin=origin.id or origin.name,
                origin_name=origin.name,
                destination=destination.id,
                destination_name=destination.name,
                origin_lat=origin.location.latitude,
                origin_lng=origin.location.longitude,
                destination_lat=destination.location.latitude,
                destination_lng=destination.location.longitude,
                route_geometry=(
                    route_to_dest.geometry
                    if hasattr(route_to_dest, "geometry")
                    else None
                ),
                estimated_travel_time=route_to_dest.duration_minutes,
                transport_distance_km=route_to_dest.distance_km,
            )

            # Travel to destination (using route_to_dest calculated earlier)
            # Apply weather multiplier to travel time
            travel_time_to_dest = self.apply_weather_travel_multiplier(
                route_to_dest.duration_minutes, ambulance
            )
            yield self.env.timeout(travel_time_to_dest)

            # Air ambulance: landing at hospital
            if is_air:
                cruise_altitude = self._get_cruise_altitude_agl(ambulance)
                landing_time = self._get_air_timing(ambulance, "landing")
                self.metrics.record_event(
                    "aircraft_landing",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=cruise_altitude,
                    target_altitude_agl_feet=0.0,
                    flight_phase="descent",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=destination.location.latitude,
                    location_lng=destination.location.longitude,
                )
                yield self.env.timeout(landing_time)

            # Arrive at destination
            arrival_dest_time = self.env.now
            transfer.update_state(TransferState.DELIVERED, arrival_dest_time)
            ambulance.current_location = destination.location

            # Log ambulance arrival at hospital (prevents teleportation in visualization)
            self.metrics.record_event(
                "ambulance_arrived_at_hospital",
                timestamp=arrival_dest_time,
                transfer_id=transfer.id,
                ambulance_id=ambulance.id,
                patient_id=transfer.patient.id,
                destination=destination.id,
                destination_name=destination.name,
                destination_lat=destination.location.latitude,
                destination_lng=destination.location.longitude,
                travel_time_to_hospital=travel_time_to_dest,
            )

            # Attempt to admit patient to hospital
            if destination.admit_patient():
                # Handoff time
                handoff_time = max(
                    0,
                    self.rng.normal(
                        self.config.operations.handoff_time_mean,
                        self.config.operations.handoff_time_std,
                    ),
                )
                yield self.env.timeout(handoff_time)

                # Complete transfer
                completion_time = self.env.now
                transfer.update_state(TransferState.COMPLETED, completion_time)

                self.metrics.record_event(
                    "transfer_completed",
                    timestamp=completion_time,
                    transfer_id=transfer.id,
                    total_time=transfer.get_total_time(),
                    wait_time=transfer.get_wait_time(),
                    transport_time=transfer.get_transport_time(),
                    transport_distance_km=route_to_dest.distance_km,
                    origin=origin.id or origin.name,  # Use ID if available
                    destination=destination.id,  # Hospital ID for database foreign key
                    origin_name=origin.name,  # Keep name for display
                    destination_name=destination.name,  # Keep name for display
                    origin_lat=origin.location.latitude,
                    origin_lng=origin.location.longitude,
                    destination_lat=destination.location.latitude,
                    destination_lng=destination.location.longitude,
                )

                self.metrics.add_transfer(transfer)

                # Schedule patient discharge after length of stay
                # This allows bed turnover for realistic capacity modeling
                self.env.process(
                    self.discharge_process(
                        destination, transfer.patient.id, transfer.id
                    )
                )
            else:
                # Hospital full (shouldn't happen with proper selection, but handle it)
                self.metrics.record_event(
                    "admission_refused",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    hospital=destination.name,
                    reason="no_capacity",
                )

                # Still complete the transfer (with refused outcome) so UI shows it as done
                completion_time = self.env.now
                transfer.update_state(TransferState.COMPLETED, completion_time)

                self.metrics.record_event(
                    "transfer_completed",
                    timestamp=completion_time,
                    transfer_id=transfer.id,
                    total_time=transfer.get_total_time(),
                    wait_time=transfer.get_wait_time(),
                    transport_time=transfer.get_transport_time(),
                    transport_distance_km=route_to_dest.distance_km,
                    origin=origin.id or origin.name,
                    destination=destination.id,
                    origin_name=origin.name,
                    destination_name=destination.name,
                    origin_lat=origin.location.latitude,
                    origin_lng=origin.location.longitude,
                    destination_lat=destination.location.latitude,
                    destination_lng=destination.location.longitude,
                    outcome="admission_refused",
                )

                self.metrics.add_transfer(transfer)

            # Return ambulance to base (air ambulances fly direct)
            return_route = self.routing.get_route(
                destination.location,
                ambulance.base_location,
                speed_mph=ambulance.speed_mph,
                simulation_time_minutes=self.env.now,
                is_air_transport=ambulance.transport_mode.is_air_transport(),
            )
            # Apply weather multiplier to return travel time
            return_travel_time = self.apply_weather_travel_multiplier(
                return_route.duration_minutes, ambulance
            )

            # Air ambulance: startup and takeoff for return journey
            if is_air:
                cruise_altitude = self._get_cruise_altitude_agl(ambulance)

                # Startup for return (hot start since we just landed)
                hot_startup_time = self._get_air_timing(
                    ambulance, "startup", hot_start=True
                )
                self.metrics.record_event(
                    "aircraft_startup",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    flight_phase="ground",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=destination.location.latitude,
                    location_lng=destination.location.longitude,
                    is_hot_start=True,
                )
                yield self.env.timeout(hot_startup_time)

                # Takeoff for return
                takeoff_time = self._get_air_timing(ambulance, "takeoff")
                self.metrics.record_event(
                    "aircraft_takeoff",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    target_altitude_agl_feet=cruise_altitude,
                    flight_phase="climb",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=destination.location.latitude,
                    location_lng=destination.location.longitude,
                )
                yield self.env.timeout(takeoff_time)

            # Log ambulance returning event (for visualization of return journey)
            return_start_time = self.env.now
            self.metrics.record_event(
                "ambulance_returning",
                timestamp=return_start_time,
                transfer_id=transfer.id,
                ambulance_id=ambulance.id,
                origin_lat=destination.location.latitude,
                origin_lng=destination.location.longitude,
                destination_lat=ambulance.base_location.latitude,
                destination_lng=ambulance.base_location.longitude,
                route_geometry=(
                    return_route.geometry if hasattr(return_route, "geometry") else None
                ),
                estimated_travel_time=return_travel_time,
            )

            yield self.env.timeout(return_travel_time)

            # Air ambulance: landing and shutdown at base
            if is_air:
                cruise_altitude = self._get_cruise_altitude_agl(ambulance)

                # Landing at base
                landing_time = self._get_air_timing(ambulance, "landing")
                self.metrics.record_event(
                    "aircraft_landing",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=cruise_altitude,
                    target_altitude_agl_feet=0.0,
                    flight_phase="descent",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=ambulance.base_location.latitude,
                    location_lng=ambulance.base_location.longitude,
                )
                yield self.env.timeout(landing_time)

                # Full shutdown at base (cold shutdown)
                shutdown_time = self._get_air_timing(ambulance, "shutdown")
                self.metrics.record_event(
                    "aircraft_shutdown",
                    timestamp=self.env.now,
                    transfer_id=transfer.id,
                    ambulance_id=ambulance.id,
                    altitude_agl_feet=0.0,
                    flight_phase="ground",
                    transport_mode=ambulance.transport_mode.value,
                    location_lat=ambulance.base_location.latitude,
                    location_lng=ambulance.base_location.longitude,
                )
                yield self.env.timeout(shutdown_time)

            ambulance.current_location = ambulance.base_location

            # Log ambulance returned to base event
            self.metrics.record_event(
                "ambulance_returned",
                timestamp=self.env.now,
                transfer_id=transfer.id,
                ambulance_id=ambulance.id,
                base_lat=ambulance.base_location.latitude,
                base_lng=ambulance.base_location.longitude,
                return_travel_time=return_travel_time,
            )

            # Ambulance now released automatically by context manager

    def run(self) -> SimulationMetrics:
        """Run the multi-hospital simulation."""
        # Setup
        self.setup()

        # These are guaranteed to be set after setup()
        assert self.env is not None, "Simulation not set up"
        assert self.metrics is not None, "Simulation not set up"

        # Start arrival processes for each origin
        for origin in self.transfer_origins:
            self.env.process(self.patient_arrival_process(origin))

        # Run simulation
        duration_minutes = self.config.simulation.duration_hours * 60
        self.env.run(until=duration_minutes)

        return self.metrics


def run_multi_hospital_simulation(
    config: Config,
    hospitals: list[Hospital],
    dispatch_strategy: DispatchStrategy = DispatchStrategy.CLOSEST_AVAILABLE,
) -> SimulationMetrics:
    """
    Convenience function to create and run multi-hospital simulation.

    Args:
        config: Configuration
        hospitals: List of hospitals in network
        dispatch_strategy: Dispatch algorithm to use

    Returns:
        SimulationMetrics with results
    """
    sim = MultiHospitalSimulation(config, hospitals, dispatch_strategy)
    return sim.run()
