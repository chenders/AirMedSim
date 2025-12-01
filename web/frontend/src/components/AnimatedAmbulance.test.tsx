import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { AnimatedAmbulance } from "./AnimatedAmbulance";
import type { AmbulanceState } from "../types";

// Mock the Google Maps API
vi.mock("@react-google-maps/api", () => ({
  OverlayView: ({
    children,
    position,
  }: {
    children: React.ReactNode;
    position: { lat: number; lng: number };
  }) => (
    <div
      data-testid="overlay-view"
      data-lat={position.lat}
      data-lng={position.lng}
    >
      {children}
    </div>
  ),
}));

// Mock the useSmoothedPosition hook to return values directly (no animation)
vi.mock("../hooks/useSmoothedPosition", () => ({
  useSmoothedPosition: (
    position: { lat: number; lng: number },
    rotation: number,
  ) => ({
    position,
    rotation,
  }),
}));

describe("AnimatedAmbulance", () => {
  const createAmbulanceState = (
    overrides: Partial<AmbulanceState> = {},
  ): AmbulanceState => ({
    id: "AMB-001",
    status: "idle",
    position: { lat: 46.5, lng: -111.0 },
    progress: 0,
    path: [],
    vehicle_type: "ground_als",
    operator: "Test Operator",
    service_type: "dedicated",
    ...overrides,
  });

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("Vehicle Icon Rendering", () => {
    it("should render helicopter icon for air vehicle type", () => {
      const state = createAmbulanceState({ vehicle_type: "air" });
      render(<AnimatedAmbulance ambulanceState={state} />);

      const container = screen.getByTestId("overlay-view");
      const svg = container.querySelector("svg");
      expect(svg).toBeTruthy();
      // Helicopter is 60x60
      expect(svg?.getAttribute("width")).toBe("60");
      expect(svg?.getAttribute("height")).toBe("60");
    });

    it("should render fixed-wing icon for air_fixed_wing vehicle type", () => {
      const state = createAmbulanceState({ vehicle_type: "air_fixed_wing" });
      render(<AnimatedAmbulance ambulanceState={state} />);

      const container = screen.getByTestId("overlay-view");
      const svg = container.querySelector("svg");
      expect(svg).toBeTruthy();
      // Fixed-wing is 60x60
      expect(svg?.getAttribute("width")).toBe("60");
    });

    it("should render ambulance icon for ground_als vehicle type", () => {
      const state = createAmbulanceState({ vehicle_type: "ground_als" });
      render(<AnimatedAmbulance ambulanceState={state} />);

      const container = screen.getByTestId("overlay-view");
      const svg = container.querySelector("svg");
      expect(svg).toBeTruthy();
      // Ambulance is 50x50
      expect(svg?.getAttribute("width")).toBe("50");
    });

    it("should render van icon for ground_bls vehicle type", () => {
      const state = createAmbulanceState({ vehicle_type: "ground_bls" });
      render(<AnimatedAmbulance ambulanceState={state} />);

      const container = screen.getByTestId("overlay-view");
      const svg = container.querySelector("svg");
      expect(svg).toBeTruthy();
      // Van is 45x45
      expect(svg?.getAttribute("width")).toBe("45");
    });
  });

  describe("Status Colors", () => {
    it("should use blue color for idle status", () => {
      const state = createAmbulanceState({ status: "idle" });
      const { container } = render(
        <AnimatedAmbulance ambulanceState={state} />,
      );

      // Check that the SVG contains blue fill
      const svg = container.querySelector("svg");
      const fillElements = svg?.querySelectorAll('[fill="#64B5F6"]');
      expect(fillElements?.length).toBeGreaterThan(0);
    });

    it("should use amber color for en_route_to_scene status", () => {
      const state = createAmbulanceState({
        status: "en_route_to_scene",
        path: [
          { lat: 46.5, lng: -111.0 },
          { lat: 46.6, lng: -111.0 },
        ],
      });
      const { container } = render(
        <AnimatedAmbulance ambulanceState={state} />,
      );

      const svg = container.querySelector("svg");
      const fillElements = svg?.querySelectorAll('[fill="#FFC107"]');
      expect(fillElements?.length).toBeGreaterThan(0);
    });

    it("should use red color for en_route_to_hospital status", () => {
      const state = createAmbulanceState({
        status: "en_route_to_hospital",
        path: [
          { lat: 46.5, lng: -111.0 },
          { lat: 46.6, lng: -111.0 },
        ],
      });
      const { container } = render(
        <AnimatedAmbulance ambulanceState={state} />,
      );

      const svg = container.querySelector("svg");
      const fillElements = svg?.querySelectorAll('[fill="#F44336"]');
      expect(fillElements?.length).toBeGreaterThan(0);
    });
  });

  describe("Tooltip", () => {
    it("should include vehicle ID in tooltip", () => {
      const state = createAmbulanceState({ id: "HELO-123" });
      const { container } = render(
        <AnimatedAmbulance ambulanceState={state} />,
      );

      const vehicleDiv = container.querySelector('[title*="HELO-123"]');
      expect(vehicleDiv).toBeTruthy();
    });

    it("should include operator in tooltip", () => {
      const state = createAmbulanceState({ operator: "Air Methods" });
      const { container } = render(
        <AnimatedAmbulance ambulanceState={state} />,
      );

      const vehicleDiv = container.querySelector('[title*="Air Methods"]');
      expect(vehicleDiv).toBeTruthy();
    });

    it("should show dual-use indicator in tooltip", () => {
      const state = createAmbulanceState({ service_type: "dual_use" });
      const { container } = render(
        <AnimatedAmbulance ambulanceState={state} />,
      );

      const vehicleDiv = container.querySelector('[title*="Dual-Use"]');
      expect(vehicleDiv).toBeTruthy();
    });
  });

  describe("Dual-Use Badge", () => {
    it("should render 911 badge for dual-use ambulances", () => {
      const state = createAmbulanceState({ service_type: "dual_use" });
      render(<AnimatedAmbulance ambulanceState={state} />);

      const badge = screen.getByTestId("dual-use-badge");
      expect(badge).toBeTruthy();
      expect(badge.textContent).toBe("911");
    });

    it("should NOT render 911 badge for dedicated ambulances", () => {
      const state = createAmbulanceState({ service_type: "dedicated" });
      render(<AnimatedAmbulance ambulanceState={state} />);

      const badge = screen.queryByTestId("dual-use-badge");
      expect(badge).toBeNull();
    });

    it("should NOT render 911 badge when service_type is undefined", () => {
      const state = createAmbulanceState();
      // Explicitly remove service_type
      delete (state as Partial<AmbulanceState>).service_type;
      render(<AnimatedAmbulance ambulanceState={state} />);

      const badge = screen.queryByTestId("dual-use-badge");
      expect(badge).toBeNull();
    });
  });
});
