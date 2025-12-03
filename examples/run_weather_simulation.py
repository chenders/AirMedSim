"""
Example: Weather Impact on Patient Transfers.

Demonstrates how weather conditions affect ambulance operations:
1. Ground ambulance travel time increases (rain, snow, ice)
2. Air ambulance availability based on conditions
3. Weather event tracking in simulation metrics
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.utils.config import load_config
from airmedsim.core.entities import Hospital, Location
from airmedsim.weather import NOAAWeatherClient


def load_hospitals_from_config(config):
    """Helper to load hospitals from config."""
    hospitals = []
    for hosp_config in config.hospitals:
        # Support both 'latitude'/'longitude' and 'lat'/'lon' key names
        lat = hosp_config.get("latitude", hosp_config.get("lat"))
        lon = hosp_config.get("longitude", hosp_config.get("lon"))
        location = Location(
            latitude=lat,
            longitude=lon,
            name=hosp_config["name"],
            id=hosp_config["id"],
        )
        hospital = Hospital(
            id=hosp_config["id"],
            name=hosp_config["name"],
            location=location,
            total_beds=hosp_config["total_beds"],
            available_beds=hosp_config["available_beds"],
            trauma_level=hosp_config.get("trauma_level"),
        )
        hospital.type = hosp_config.get("type", "Unknown")
        hospital.has_emergency = hosp_config.get("has_emergency", True)
        hospitals.append(hospital)
    return hospitals


def demonstrate_weather_effects():
    """
    Demonstrate weather impacts on patient transfers.

    Compares simulation results with and without weather effects enabled.
    """
    print("\n" + "=" * 70)
    print("WEATHER IMPACT DEMONSTRATION")
    print("=" * 70)

    # Load configuration
    config = load_config("configs/montana_region.yaml")
    hospitals = load_hospitals_from_config(config)

    # Set short simulation duration for demo
    config.simulation.duration_hours = 0.167  # 10 minutes

    print(f"\nSimulation setup:")
    print(f"  Region: Montana")
    print(f"  Hospitals: {len(hospitals)}")
    print(f"  Duration: {config.simulation.duration_hours * 60:.1f} minutes")
    print(f"  Ambulances: {len(config.ambulances)}")

    # Count air vs ground ambulances
    air_ambulances = [
        a for a in config.ambulances if a["transport_mode"].lower() == "air"
    ]
    ground_ambulances = [
        a
        for a in config.ambulances
        if a["transport_mode"].lower() in ["ground", "bls", "als"]
    ]
    print(f"    - Air: {len(air_ambulances)}")
    print(f"    - Ground: {len(ground_ambulances)}")

    # Run simulation WITHOUT weather
    print("\n" + "-" * 70)
    print("Running simulation WITHOUT weather effects...")
    print("-" * 70)

    # Ensure weather is disabled
    if hasattr(config, "weather"):
        config.weather.enabled = False
    else:
        from types import SimpleNamespace

        config.weather = SimpleNamespace(enabled=False)

    metrics_no_weather = run_multi_hospital_simulation(
        config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
    )

    # Run simulation WITH weather
    print("\n" + "-" * 70)
    print("Running simulation WITH weather effects...")
    print("-" * 70)

    # Enable weather
    config.weather.enabled = True

    try:
        # Get current weather for reference
        if hospitals:
            weather_client = NOAAWeatherClient()
            ref_location = hospitals[0].location
            current_weather = weather_client.get_current_weather(
                ref_location.latitude, ref_location.longitude
            )
            from airmedsim.weather import WeatherImpact

            impact = WeatherImpact.from_conditions(current_weather)

            print(f"\nCurrent weather conditions:")
            # Display weather conditions with None checks
            temp = current_weather.temperature_f
            temp_str = f"{temp:.1f}°F" if temp is not None else "N/A"
            print(f"  Temperature: {temp_str}")
            print(
                f"  Precipitation: {current_weather.precipitation_type.value if current_weather.precipitation_type else 'None'}"
            )
            wind = current_weather.wind_speed_mph
            wind_str = f"{wind:.1f} mph" if wind is not None else "N/A"
            print(f"  Wind: {wind_str}")
            visibility = current_weather.visibility_miles
            vis_str = f"{visibility:.1f} miles" if visibility is not None else "N/A"
            print(f"  Visibility: {vis_str}")
            print(f"\nWeather impacts:")
            print(f"  Ground travel multiplier: {impact.ground_travel_multiplier:.2f}x")
            print(f"  Air ambulance available: {not impact.air_ambulance_restricted}")

        metrics_with_weather = run_multi_hospital_simulation(
            config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
    except Exception as e:
        print(f"\nWarning: Could not fetch weather data: {e}")
        print("Running simulation without weather effects")
        config.weather.enabled = False
        metrics_with_weather = run_multi_hospital_simulation(
            config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )

    # Compare results
    print("\n" + "=" * 70)
    print("RESULTS COMPARISON")
    print("=" * 70)

    print("\nWithout Weather:")
    print(f"  Completed transfers: {len(metrics_no_weather.completed_transfers)}")
    if metrics_no_weather.completed_transfers:
        avg_time_no_weather = sum(
            t.get_total_time() for t in metrics_no_weather.completed_transfers
        ) / len(metrics_no_weather.completed_transfers)
        avg_transport_no_weather = sum(
            t.get_transport_time() for t in metrics_no_weather.completed_transfers
        ) / len(metrics_no_weather.completed_transfers)
        print(f"  Average total time: {avg_time_no_weather:.1f} minutes")
        print(f"  Average transport time: {avg_transport_no_weather:.1f} minutes")

    print("\nWith Weather:")
    print(f"  Completed transfers: {len(metrics_with_weather.completed_transfers)}")
    if metrics_with_weather.completed_transfers:
        avg_time_with_weather = sum(
            t.get_total_time() for t in metrics_with_weather.completed_transfers
        ) / len(metrics_with_weather.completed_transfers)
        avg_transport_with_weather = sum(
            t.get_transport_time() for t in metrics_with_weather.completed_transfers
        ) / len(metrics_with_weather.completed_transfers)
        print(f"  Average total time: {avg_time_with_weather:.1f} minutes")
        print(f"  Average transport time: {avg_transport_with_weather:.1f} minutes")

        if metrics_no_weather.completed_transfers:
            time_increase = avg_time_with_weather - avg_time_no_weather
            transport_increase = avg_transport_with_weather - avg_transport_no_weather
            print(f"\nWeather Impact:")
            print(
                f"  Total time increase: {time_increase:.1f} minutes ({time_increase / avg_time_no_weather * 100:.1f}%)"
            )
            print(
                f"  Transport time increase: {transport_increase:.1f} minutes ({transport_increase / avg_transport_no_weather * 100:.1f}%)"
            )

    # Check weather events in metrics
    weather_events = [
        e for e in metrics_with_weather.events if "weather_travel_multiplier" in e
    ]
    if weather_events:
        print(f"\nWeather events recorded: {len(weather_events)}")
        if weather_events:
            sample = weather_events[0]
            print(
                f"  Sample event: {sample.get('weather_temp_f', 'N/A')}°F, "
                f"multiplier: {sample.get('weather_travel_multiplier', 1.0):.2f}x"
            )

    print("\n" + "=" * 70)


if __name__ == "__main__":
    demonstrate_weather_effects()
