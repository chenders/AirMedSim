import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MapLegend } from "./MapLegend";

describe("MapLegend", () => {
  it("renders the Map Legend header", () => {
    render(<MapLegend />);
    expect(screen.getByText("🗺️ Map Legend")).toBeInTheDocument();
  });

  it("renders ambulance status section", () => {
    render(<MapLegend />);
    expect(screen.getByText("Ambulance Status")).toBeInTheDocument();
  });

  it("renders all ambulance status colors", () => {
    render(<MapLegend />);

    expect(screen.getByText("Idle")).toBeInTheDocument();
    expect(screen.getByText("En Route")).toBeInTheDocument();
    expect(screen.getByText("At Scene")).toBeInTheDocument();
    expect(screen.getByText("Transporting")).toBeInTheDocument();
    expect(screen.getByText("At Hospital")).toBeInTheDocument();
    expect(screen.getByText("Returning")).toBeInTheDocument();
  });

  it("renders ambulance status descriptions", () => {
    render(<MapLegend />);

    expect(screen.getByText("At base, available")).toBeInTheDocument();
    expect(screen.getByText("Traveling to patient")).toBeInTheDocument();
    expect(screen.getByText("Loading patient")).toBeInTheDocument();
    expect(screen.getByText("Patient in vehicle")).toBeInTheDocument();
    expect(screen.getByText("Delivering patient")).toBeInTheDocument();
    expect(screen.getByText("Back to base")).toBeInTheDocument();
  });

  it("renders vehicle types section", () => {
    render(<MapLegend />);
    expect(screen.getByText("Vehicle Types")).toBeInTheDocument();
  });

  it("renders all vehicle type icons and labels", () => {
    render(<MapLegend />);

    expect(screen.getByText("Helicopter")).toBeInTheDocument();
    expect(screen.getByText("Fixed Wing")).toBeInTheDocument();
    expect(screen.getByText("CCT/ALS")).toBeInTheDocument();
    expect(screen.getByText("BLS")).toBeInTheDocument();
  });

  it("renders vehicle type descriptions", () => {
    render(<MapLegend />);

    expect(screen.getByText("Rotor-wing (135 mph)")).toBeInTheDocument();
    expect(screen.getByText("King Air (280 mph)")).toBeInTheDocument();
    expect(screen.getByText("Critical Care / Advanced")).toBeInTheDocument();
    expect(screen.getByText("Basic Life Support")).toBeInTheDocument();
  });

  it("renders hospital markers section", () => {
    render(<MapLegend />);
    expect(screen.getByText("Hospital Markers")).toBeInTheDocument();
  });

  it("renders all hospital marker types", () => {
    render(<MapLegend />);

    expect(screen.getByText("Acute Care")).toBeInTheDocument();
    expect(screen.getByText("Critical Access")).toBeInTheDocument();
    expect(screen.getByText("Veterans")).toBeInTheDocument();
    expect(screen.getByText("Other")).toBeInTheDocument();
  });

  it("can collapse and expand the legend", () => {
    render(<MapLegend />);

    // Initially expanded - sections should be visible
    expect(screen.getByText("Ambulance Status")).toBeInTheDocument();
    expect(screen.getByText("Vehicle Types")).toBeInTheDocument();
    expect(screen.getByText("Hospital Markers")).toBeInTheDocument();

    // Click to collapse
    fireEvent.click(screen.getByText("🗺️ Map Legend"));

    // Sections should be hidden
    expect(screen.queryByText("Ambulance Status")).not.toBeInTheDocument();
    expect(screen.queryByText("Vehicle Types")).not.toBeInTheDocument();
    expect(screen.queryByText("Hospital Markers")).not.toBeInTheDocument();

    // Click to expand again
    fireEvent.click(screen.getByText("🗺️ Map Legend"));

    // Sections should be visible again
    expect(screen.getByText("Ambulance Status")).toBeInTheDocument();
  });

  it("renders vehicle icons", () => {
    const { container } = render(<MapLegend />);

    // Check for SVG vehicle icons (4 vehicle types: helicopter, fixed-wing, ambulance, van)
    const svgElements = container.querySelectorAll("svg");
    expect(svgElements.length).toBeGreaterThanOrEqual(4);

    // Check that vehicle type labels are present
    expect(screen.getByText("Helicopter")).toBeInTheDocument();
    expect(screen.getByText("Fixed Wing")).toBeInTheDocument();
    expect(screen.getByText("CCT/ALS")).toBeInTheDocument();
    expect(screen.getByText("BLS")).toBeInTheDocument();
  });
});
