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

  it("renders all ambulance status colors (expanded by default)", () => {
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

  it("renders vehicle types section header (collapsed by default)", () => {
    render(<MapLegend />);
    expect(screen.getByText("Vehicle Types")).toBeInTheDocument();
  });

  it("renders vehicle type content when expanded", () => {
    render(<MapLegend />);

    // Vehicle Types is collapsed by default, so expand it
    fireEvent.click(screen.getByText("Vehicle Types"));

    expect(screen.getByText("Helicopter")).toBeInTheDocument();
    expect(screen.getByText("Fixed Wing")).toBeInTheDocument();
    expect(screen.getByText("CCT/ALS")).toBeInTheDocument();
    expect(screen.getByText("BLS")).toBeInTheDocument();
  });

  it("renders vehicle type descriptions when expanded", () => {
    render(<MapLegend />);

    // Vehicle Types is collapsed by default, so expand it
    fireEvent.click(screen.getByText("Vehicle Types"));

    expect(screen.getByText("Rotor-wing (135 mph)")).toBeInTheDocument();
    expect(screen.getByText("King Air (280 mph)")).toBeInTheDocument();
    expect(screen.getByText("Critical Care / Advanced")).toBeInTheDocument();
    expect(screen.getByText("Basic Life Support")).toBeInTheDocument();
  });

  it("renders hospital markers section header (collapsed by default)", () => {
    render(<MapLegend />);
    expect(screen.getByText("Hospital Markers")).toBeInTheDocument();
  });

  it("renders hospital marker content when expanded", () => {
    render(<MapLegend />);

    // Hospital Markers is collapsed by default, so expand it
    fireEvent.click(screen.getByText("Hospital Markers"));

    expect(screen.getByText("Acute Care")).toBeInTheDocument();
    expect(screen.getByText("Critical Access")).toBeInTheDocument();
    expect(screen.getByText("Veterans")).toBeInTheDocument();
    expect(screen.getByText("Other")).toBeInTheDocument();
  });

  it("can collapse and expand the main legend", () => {
    render(<MapLegend />);

    // Initially expanded - section headers should be visible
    expect(screen.getByText("Ambulance Status")).toBeInTheDocument();
    expect(screen.getByText("Vehicle Types")).toBeInTheDocument();
    expect(screen.getByText("Hospital Markers")).toBeInTheDocument();

    // Click to collapse main legend
    fireEvent.click(screen.getByText("🗺️ Map Legend"));

    // Section headers should be hidden
    expect(screen.queryByText("Ambulance Status")).not.toBeInTheDocument();
    expect(screen.queryByText("Vehicle Types")).not.toBeInTheDocument();
    expect(screen.queryByText("Hospital Markers")).not.toBeInTheDocument();

    // Click to expand again
    fireEvent.click(screen.getByText("🗺️ Map Legend"));

    // Section headers should be visible again
    expect(screen.getByText("Ambulance Status")).toBeInTheDocument();
  });

  it("can expand and collapse individual sections", () => {
    render(<MapLegend />);

    // Ambulance Status is expanded by default
    expect(screen.getByText("Idle")).toBeInTheDocument();

    // Vehicle Types is collapsed by default - content not visible
    expect(screen.queryByText("Helicopter")).not.toBeInTheDocument();

    // Expand Vehicle Types
    fireEvent.click(screen.getByText("Vehicle Types"));
    expect(screen.getByText("Helicopter")).toBeInTheDocument();

    // Collapse Vehicle Types
    fireEvent.click(screen.getByText("Vehicle Types"));
    expect(screen.queryByText("Helicopter")).not.toBeInTheDocument();
  });

  it("renders vehicle icons when section is expanded", () => {
    const { container } = render(<MapLegend />);

    // Vehicle Types is collapsed by default, so expand it
    fireEvent.click(screen.getByText("Vehicle Types"));

    // Check for SVG vehicle icons (4 vehicle types: helicopter, fixed-wing, ambulance, van)
    const svgElements = container.querySelectorAll("svg");
    expect(svgElements.length).toBeGreaterThanOrEqual(4);

    // Check that vehicle type labels are present
    expect(screen.getByText("Helicopter")).toBeInTheDocument();
    expect(screen.getByText("Fixed Wing")).toBeInTheDocument();
    expect(screen.getByText("CCT/ALS")).toBeInTheDocument();
    expect(screen.getByText("BLS")).toBeInTheDocument();
  });

  it("renders 911 dual-use badge in Vehicle Types section", () => {
    render(<MapLegend />);

    // Vehicle Types is collapsed by default, so expand it
    fireEvent.click(screen.getByText("Vehicle Types"));

    // Check for 911 badge and dual-use indicator
    expect(screen.getByText("911")).toBeInTheDocument();
    expect(screen.getByText("Dual-Use")).toBeInTheDocument();
    expect(screen.getByText("Also responds to 911")).toBeInTheDocument();
  });

  it("renders ambulance status colors as rectangles (not squares)", () => {
    const { container } = render(<MapLegend />);

    // Ambulance Status is expanded by default
    // Check that status colors are rendered as rectangles (w-6 h-3)
    const statusColorBoxes = container.querySelectorAll(".w-6.h-3.rounded-sm");
    expect(statusColorBoxes.length).toBe(6); // 6 statuses: idle, en_route, at_scene, transporting, at_hospital, returning
  });
});
