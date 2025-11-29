/**
 * Tests for TransfersPanel component
 * Tests transfer grouping, state building, and display
 */

import { describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { TransfersPanel } from "./TransfersPanel";
import type { SimulationEvent } from "../types";

const createTransferRequestEvent = (
  transferId: string,
  timestamp: number,
  overrides: Partial<SimulationEvent> = {},
): SimulationEvent => ({
  event_type: "transfer_requested",
  timestamp,
  transfer_id: transferId,
  origin_hospital: "Origin Hospital",
  priority: "URGENT",
  condition: "sepsis",
  ...overrides,
});

const createDispatchEvent = (
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB-001",
): SimulationEvent => ({
  event_type: "ambulance_dispatched",
  timestamp,
  transfer_id: transferId,
  ambulance_id: ambulanceId,
  destination_hospital: "Destination Hospital",
});

const createCompletedEvent = (
  transferId: string,
  timestamp: number,
  waitTime: number = 0.5,
  totalTime: number = 2.0,
): SimulationEvent => ({
  event_type: "transfer_completed",
  timestamp,
  transfer_id: transferId,
  wait_time: waitTime,
  total_time: totalTime,
});

describe("TransfersPanel", () => {
  it("renders transfers panel with header", () => {
    render(<TransfersPanel events={[]} currentTime={0} />);

    expect(screen.getByTestId("transfers-panel")).toBeInTheDocument();
    expect(screen.getByText("Transfers")).toBeInTheDocument();
  });

  it("displays no active transfers message when empty", () => {
    render(<TransfersPanel events={[]} currentTime={0} />);

    expect(screen.getByText("No active transfers")).toBeInTheDocument();
  });

  it("displays active transfer count", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1),
      createTransferRequestEvent("T2", 2),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText("2 active")).toBeInTheDocument();
  });

  it("displays completed transfer count", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1),
      createDispatchEvent("T1", 2),
      createCompletedEvent("T1", 5),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText("1 done")).toBeInTheDocument();
  });

  it("shows active transfers with transfer ID", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("transfer-123456", 1),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    // Shows last 6 chars of ID
    expect(screen.getByText("#...123456")).toBeInTheDocument();
  });

  it("shows priority badge for urgent transfers", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1, { priority: "URGENT" }),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText("URGENT")).toBeInTheDocument();
  });

  it("shows priority badge for critical transfers", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1, { priority: "CRITICAL" }),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText("CRITICAL")).toBeInTheDocument();
  });

  it("shows route information", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1, { origin_hospital: "Hospital A" }),
      createDispatchEvent("T1", 2),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText(/Hospital A/)).toBeInTheDocument();
  });

  it("filters events by current time", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 5),
      createTransferRequestEvent("T2", 15), // Future event
    ];
    // Current time is 10, so T2 should not be visible
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText("1 active")).toBeInTheDocument();
  });

  it("shows completed section when there are completed transfers", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1),
      createDispatchEvent("T1", 2),
      createCompletedEvent("T1", 5),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText(/Completed/)).toBeInTheDocument();
  });

  it("toggles completed section visibility", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1),
      createDispatchEvent("T1", 2),
      createCompletedEvent("T1", 5),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    const toggleButton = screen.getByRole("button", {
      name: /expand completed transfers/i,
    });
    expect(toggleButton).toHaveAttribute("aria-expanded", "false");

    fireEvent.click(toggleButton);
    expect(toggleButton).toHaveAttribute("aria-expanded", "true");

    fireEvent.click(toggleButton);
    expect(toggleButton).toHaveAttribute("aria-expanded", "false");
  });

  it("calculates wait time from request to dispatch", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1),
      createDispatchEvent("T1", 2), // 1 hour wait
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    // Wait time of 1 hour = 60m
    expect(screen.getByText(/Wait:/)).toBeInTheDocument();
  });

  it("tracks ambulance assignment", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("T1", 1),
      createDispatchEvent("T1", 2, "AMBULANCE-42"),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    expect(screen.getByText("AMBULANCE-42")).toBeInTheDocument();
  });

  it("limits active transfers to 50", () => {
    const events: SimulationEvent[] = [];
    for (let i = 0; i < 60; i++) {
      events.push(createTransferRequestEvent(`T${i}`, i + 1));
    }
    render(<TransfersPanel events={events} currentTime={100} />);

    // Component limits display to 50 active transfers
    expect(screen.getByText("50 active")).toBeInTheDocument();
  });

  it("sorts active transfers by most recently requested first", () => {
    const events: SimulationEvent[] = [
      createTransferRequestEvent("transfer-OLDEST", 1),
      createTransferRequestEvent("transfer-NEWEST", 5),
      createTransferRequestEvent("transfer-MIDDLE", 3),
    ];
    render(<TransfersPanel events={events} currentTime={10} />);

    // Get all transfer IDs in order (IDs > 8 chars show with "..." prefix, last 6 chars)
    const cards = screen.getAllByText(/^#\.\.\./);
    expect(cards[0]).toHaveTextContent("NEWEST");
    expect(cards[1]).toHaveTextContent("MIDDLE");
    expect(cards[2]).toHaveTextContent("OLDEST");
  });

  describe("highlightActive prop", () => {
    it("applies attention animation to header when highlightActive is true", () => {
      const events: SimulationEvent[] = [createTransferRequestEvent("T1", 1)];
      render(
        <TransfersPanel
          events={events}
          currentTime={10}
          highlightActive={true}
        />,
      );

      const header = screen.getByText("Transfers");
      expect(header).toHaveClass("animate-header-attention");
    });

    it("applies shimmer animation to first transfer card when highlightActive is true", () => {
      const events: SimulationEvent[] = [
        createTransferRequestEvent("T1", 1),
        createTransferRequestEvent("T2", 2),
      ];
      const { container } = render(
        <TransfersPanel
          events={events}
          currentTime={10}
          highlightActive={true}
        />,
      );

      // First card should have the shimmer animation class
      const firstCardWrapper = container.querySelector(
        ".animate-shimmer-border",
      );
      expect(firstCardWrapper).toBeInTheDocument();
    });

    it("does not apply animations when highlightActive is false", () => {
      const events: SimulationEvent[] = [createTransferRequestEvent("T1", 1)];
      const { container } = render(
        <TransfersPanel
          events={events}
          currentTime={10}
          highlightActive={false}
        />,
      );

      const header = screen.getByText("Transfers");
      expect(header).not.toHaveClass("animate-header-attention");

      const shimmerElement = container.querySelector(".animate-shimmer-border");
      expect(shimmerElement).not.toBeInTheDocument();
    });

    it("defaults to no animation when highlightActive is not provided", () => {
      const events: SimulationEvent[] = [createTransferRequestEvent("T1", 1)];
      const { container } = render(
        <TransfersPanel events={events} currentTime={10} />,
      );

      const header = screen.getByText("Transfers");
      expect(header).not.toHaveClass("animate-header-attention");

      const shimmerElement = container.querySelector(".animate-shimmer-border");
      expect(shimmerElement).not.toBeInTheDocument();
    });
  });
});
