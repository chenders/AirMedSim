import { describe, it, expect } from "vitest";
import {
  calculateGroundSpeed,
  calculateETA,
  isAirVehicle,
  formatAltitude,
  getAltitudeArrow,
} from "./aircraftUtils";
import { createAmbulanceState } from "../test/factories";

describe("aircraftUtils", () => {
  describe("calculateGroundSpeed", () => {
    it("should return 140 knots for helicopter at cruise", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air",
        flight_phase: "cruise",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(140);
    });

    it("should return 250 knots for fixed-wing at cruise", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air_fixed_wing",
        flight_phase: "cruise",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(250);
    });

    it("should return reduced speed during climb (70% of cruise)", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air",
        flight_phase: "climb",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(98); // 140 * 0.7 = 98
    });

    it("should return reduced speed during descent (70% of cruise)", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air_fixed_wing",
        flight_phase: "descent",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(175); // 250 * 0.7 = 175
    });

    it("should return 0 for ground phase", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air",
        flight_phase: "ground",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(0);
    });

    it("should return 0 for hover phase", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air",
        flight_phase: "hover",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(0);
    });

    it("should return 0 for ground vehicle types", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "ground_als",
        flight_phase: "ground",
      });
      expect(calculateGroundSpeed(ambulance)).toBe(0);
    });
  });

  describe("calculateETA", () => {
    it("should return 0 when not airborne", () => {
      const ambulance = createAmbulanceState({
        is_airborne: false,
        progress: 0.5,
      });
      expect(calculateETA(ambulance)).toBe(0);
    });

    it("should return 0 when on ground phase", () => {
      const ambulance = createAmbulanceState({
        is_airborne: true,
        flight_phase: "ground",
        progress: 0.5,
      });
      expect(calculateETA(ambulance)).toBe(0);
    });

    it("should calculate ETA based on remaining progress", () => {
      const ambulance = createAmbulanceState({
        is_airborne: true,
        flight_phase: "cruise",
        progress: 0.5, // 50% complete
      });
      // Default leg time is 15 min, 50% remaining = 7.5 min, rounded to 8
      expect(calculateETA(ambulance)).toBe(8);
    });

    it("should return 0 when progress is 100%", () => {
      const ambulance = createAmbulanceState({
        is_airborne: true,
        flight_phase: "cruise",
        progress: 1.0, // 100% complete
      });
      expect(calculateETA(ambulance)).toBe(0);
    });

    it("should return full leg time when progress is 0%", () => {
      const ambulance = createAmbulanceState({
        is_airborne: true,
        flight_phase: "cruise",
        progress: 0, // 0% complete
      });
      expect(calculateETA(ambulance)).toBe(15); // Default leg time
    });

    it("should use custom leg time if provided", () => {
      const ambulance = createAmbulanceState({
        is_airborne: true,
        flight_phase: "cruise",
        progress: 0.5,
      });
      expect(calculateETA(ambulance, 30)).toBe(15); // 30 * 0.5 = 15
    });
  });

  describe("isAirVehicle", () => {
    it("should return true for helicopter", () => {
      const ambulance = createAmbulanceState({ vehicle_type: "air" });
      expect(isAirVehicle(ambulance)).toBe(true);
    });

    it("should return true for fixed-wing", () => {
      const ambulance = createAmbulanceState({
        vehicle_type: "air_fixed_wing",
      });
      expect(isAirVehicle(ambulance)).toBe(true);
    });

    it("should return false for ground_als", () => {
      const ambulance = createAmbulanceState({ vehicle_type: "ground_als" });
      expect(isAirVehicle(ambulance)).toBe(false);
    });

    it("should return false for ground_bls", () => {
      const ambulance = createAmbulanceState({ vehicle_type: "ground_bls" });
      expect(isAirVehicle(ambulance)).toBe(false);
    });

    it("should return false for ground_cct", () => {
      const ambulance = createAmbulanceState({ vehicle_type: "ground_cct" });
      expect(isAirVehicle(ambulance)).toBe(false);
    });
  });

  describe("formatAltitude", () => {
    it("should format altitude below 1000 as whole number", () => {
      expect(formatAltitude(500)).toBe("500");
      expect(formatAltitude(750)).toBe("750");
      expect(formatAltitude(999)).toBe("999");
    });

    it("should format altitude at or above 1000 with K notation", () => {
      expect(formatAltitude(1000)).toBe("1.0K");
      expect(formatAltitude(1500)).toBe("1.5K");
      expect(formatAltitude(8000)).toBe("8.0K");
    });

    it("should round decimal values", () => {
      expect(formatAltitude(1234)).toBe("1.2K");
      expect(formatAltitude(1567)).toBe("1.6K");
    });

    it("should handle 0 altitude", () => {
      expect(formatAltitude(0)).toBe("0");
    });
  });

  describe("getAltitudeArrow", () => {
    it("should return up arrow for climb phase", () => {
      expect(getAltitudeArrow("climb")).toBe("↑");
    });

    it("should return down arrow for descent phase", () => {
      expect(getAltitudeArrow("descent")).toBe("↓");
    });

    it("should return empty string for cruise phase", () => {
      expect(getAltitudeArrow("cruise")).toBe("");
    });

    it("should return empty string for ground phase", () => {
      expect(getAltitudeArrow("ground")).toBe("");
    });

    it("should return empty string for hover phase", () => {
      expect(getAltitudeArrow("hover")).toBe("");
    });

    it("should return empty string for undefined phase", () => {
      expect(getAltitudeArrow(undefined)).toBe("");
    });
  });
});
