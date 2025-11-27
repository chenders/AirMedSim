import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { AmbulanceFilter, type AmbulanceType } from "./AmbulanceFilter";

describe("AmbulanceFilter", () => {
  const allTypes: Set<AmbulanceType> = new Set([
    "ground_bls",
    "ground_als",
    "ground_cct",
    "air",
    "air_fixed_wing",
  ]);

  it("renders all ambulance type checkboxes", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    expect(screen.getByText("Helicopter")).toBeInTheDocument();
    expect(screen.getByText("Fixed Wing")).toBeInTheDocument();
    expect(screen.getByText("CCT")).toBeInTheDocument();
    expect(screen.getByText("ALS")).toBeInTheDocument();
    expect(screen.getByText("BLS")).toBeInTheDocument();
  });

  it("shows checkboxes as checked when type is visible", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    const checkboxes = screen.getAllByRole("checkbox");
    checkboxes.forEach((checkbox) => {
      expect(checkbox).toBeChecked();
    });
  });

  it("shows checkboxes as unchecked when type is not visible", () => {
    const onToggle = vi.fn();
    const emptyTypes: Set<AmbulanceType> = new Set();
    render(<AmbulanceFilter visibleTypes={emptyTypes} onToggle={onToggle} />);

    const checkboxes = screen.getAllByRole("checkbox");
    checkboxes.forEach((checkbox) => {
      expect(checkbox).not.toBeChecked();
    });
  });

  it("calls onToggle with correct type when checkbox is clicked", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    // Find and click the Helicopter checkbox (first one)
    const checkboxes = screen.getAllByRole("checkbox");
    fireEvent.click(checkboxes[0]);

    expect(onToggle).toHaveBeenCalledWith("air");
  });

  it("renders Show All button", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    expect(screen.getByText("Show All")).toBeInTheDocument();
  });

  it("renders Hide All button", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    expect(screen.getByText("Hide All")).toBeInTheDocument();
  });

  it("calls onToggle for each hidden type when Show All is clicked", () => {
    const onToggle = vi.fn();
    const partialTypes: Set<AmbulanceType> = new Set(["air"]);
    render(<AmbulanceFilter visibleTypes={partialTypes} onToggle={onToggle} />);

    fireEvent.click(screen.getByText("Show All"));

    // Should be called for each type that's not currently visible
    expect(onToggle).toHaveBeenCalledWith("air_fixed_wing");
    expect(onToggle).toHaveBeenCalledWith("ground_cct");
    expect(onToggle).toHaveBeenCalledWith("ground_als");
    expect(onToggle).toHaveBeenCalledWith("ground_bls");
    expect(onToggle).toHaveBeenCalledTimes(4);
  });

  it("calls onToggle for each visible type when Hide All is clicked", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    fireEvent.click(screen.getByText("Hide All"));

    // Should be called for each visible type
    expect(onToggle).toHaveBeenCalledWith("air");
    expect(onToggle).toHaveBeenCalledWith("air_fixed_wing");
    expect(onToggle).toHaveBeenCalledWith("ground_cct");
    expect(onToggle).toHaveBeenCalledWith("ground_als");
    expect(onToggle).toHaveBeenCalledWith("ground_bls");
    expect(onToggle).toHaveBeenCalledTimes(5);
  });

  it("can collapse and expand the filter section", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    // Initially expanded - checkboxes should be visible
    expect(screen.getByText("Helicopter")).toBeInTheDocument();

    // Click to collapse
    fireEvent.click(screen.getByText("🚑 Ambulance Filters"));

    // Checkboxes should be hidden (the container is collapsed)
    // Note: The label text is still in the collapsed button
    expect(screen.queryByText("Show All")).not.toBeInTheDocument();
  });

  it("displays correct icons for each ambulance type", () => {
    const onToggle = vi.fn();
    render(<AmbulanceFilter visibleTypes={allTypes} onToggle={onToggle} />);

    // Check for emoji icons
    expect(screen.getByText("🚁")).toBeInTheDocument(); // Helicopter
    expect(screen.getByText("✈️")).toBeInTheDocument(); // Fixed Wing
    expect(screen.getAllByText("🚑")).toHaveLength(2); // CCT and ALS
    expect(screen.getByText("🚐")).toBeInTheDocument(); // BLS
  });
});
