import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { AircraftTelemetryRow } from "./AircraftTelemetryRow";
import type { AircraftTelemetry } from "../types";

describe("AircraftTelemetryRow", () => {
  const baseTelemetry: AircraftTelemetry = {
    altitude_agl_feet: 1500,
    flight_phase: "cruise",
    ground_speed_knots: 140,
    eta_minutes: 8,
    is_airborne: true,
    vehicle_type: "air",
  };

  describe("Aircraft Icon", () => {
    it("should show helicopter icon for air vehicle type", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);
      const icon = screen.getByTestId("aircraft-icon");
      expect(icon.textContent).toContain("🚁");
    });

    it("should show airplane icon for fixed-wing vehicle type", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        vehicle_type: "air_fixed_wing",
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const icon = screen.getByTestId("aircraft-icon");
      expect(icon.textContent).toContain("✈️");
    });
  });

  describe("Flight Phase Badge", () => {
    it("should display CRUISE badge for cruise phase", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);
      const badge = screen.getByTestId("flight-phase-badge");
      expect(badge.textContent).toBe("CRUISE");
    });

    it("should display CLIMB badge for climb phase", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        flight_phase: "climb",
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const badge = screen.getByTestId("flight-phase-badge");
      expect(badge.textContent).toBe("CLIMB");
    });

    it("should display DESCENT badge for descent phase", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        flight_phase: "descent",
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const badge = screen.getByTestId("flight-phase-badge");
      expect(badge.textContent).toBe("DESCENT");
    });

    it("should display GROUND badge for ground phase", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        flight_phase: "ground",
        altitude_agl_feet: 0,
        ground_speed_knots: 0,
        is_airborne: false,
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const badge = screen.getByTestId("flight-phase-badge");
      expect(badge.textContent).toBe("GROUND");
    });

    it("should display HOVER badge for hover phase", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        flight_phase: "hover",
        ground_speed_knots: 0,
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const badge = screen.getByTestId("flight-phase-badge");
      expect(badge.textContent).toBe("HOVER");
    });
  });

  describe("Altitude Display", () => {
    it("should display altitude with K notation for 1000+ feet", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);
      const altitude = screen.getByTestId("altitude-display");
      expect(altitude.textContent).toContain("1.5K ft");
    });

    it("should display altitude as whole number below 1000 feet", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        altitude_agl_feet: 750,
        flight_phase: "climb",
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const altitude = screen.getByTestId("altitude-display");
      expect(altitude.textContent).toContain("750 ft");
    });

    it("should show up arrow during climb phase", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        flight_phase: "climb",
        altitude_agl_feet: 750,
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const altitude = screen.getByTestId("altitude-display");
      expect(altitude.textContent).toContain("↑");
    });

    it("should show down arrow during descent phase", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        flight_phase: "descent",
        altitude_agl_feet: 500,
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const altitude = screen.getByTestId("altitude-display");
      expect(altitude.textContent).toContain("↓");
    });

    it("should not show arrow during cruise phase", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);
      const altitude = screen.getByTestId("altitude-display");
      expect(altitude.textContent).not.toContain("↑");
      expect(altitude.textContent).not.toContain("↓");
    });
  });

  describe("Speed Display", () => {
    it("should display ground speed in knots", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);
      const speed = screen.getByTestId("speed-display");
      expect(speed.textContent).toBe("140 kt");
    });

    it("should display 0 kt when stationary", () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        ground_speed_knots: 0,
        flight_phase: "ground",
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const speed = screen.getByTestId("speed-display");
      expect(speed.textContent).toBe("0 kt");
    });
  });

  describe("ETA Display", () => {
    it("should display ETA in minutes when > 0", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);
      const eta = screen.getByTestId("eta-display");
      expect(eta.textContent).toBe("ETA: 8 min");
    });

    it('should display "--" when ETA is 0', () => {
      const telemetry: AircraftTelemetry = {
        ...baseTelemetry,
        eta_minutes: 0,
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);
      const eta = screen.getByTestId("eta-display");
      expect(eta.textContent).toBe("ETA: --");
    });
  });

  describe("Full Telemetry Row", () => {
    it("should render all elements in correct order", () => {
      render(<AircraftTelemetryRow telemetry={baseTelemetry} />);

      // Check that the row container exists
      const row = screen.getByTestId("aircraft-telemetry-row");
      expect(row).toBeDefined();

      // Check all elements are present
      expect(screen.getByTestId("aircraft-icon")).toBeDefined();
      expect(screen.getByTestId("flight-phase-badge")).toBeDefined();
      expect(screen.getByTestId("altitude-display")).toBeDefined();
      expect(screen.getByTestId("speed-display")).toBeDefined();
      expect(screen.getByTestId("eta-display")).toBeDefined();
    });

    it("should render fixed-wing at high altitude correctly", () => {
      const telemetry: AircraftTelemetry = {
        altitude_agl_feet: 8000,
        flight_phase: "cruise",
        ground_speed_knots: 250,
        eta_minutes: 12,
        is_airborne: true,
        vehicle_type: "air_fixed_wing",
      };
      render(<AircraftTelemetryRow telemetry={telemetry} />);

      expect(screen.getByTestId("aircraft-icon").textContent).toContain("✈️");
      expect(screen.getByTestId("flight-phase-badge").textContent).toBe(
        "CRUISE",
      );
      expect(screen.getByTestId("altitude-display").textContent).toContain(
        "8.0K ft",
      );
      expect(screen.getByTestId("speed-display").textContent).toBe("250 kt");
      expect(screen.getByTestId("eta-display").textContent).toBe("ETA: 12 min");
    });
  });
});
