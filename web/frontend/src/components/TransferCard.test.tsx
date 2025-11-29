/**
 * Tests for TransferCard component
 * Tests both compact and full views of transfer cards
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TransferCard } from "./TransferCard";
import type { TransferState } from "../types";

const createTransferState = (
  overrides: Partial<TransferState> = {},
): TransferState => ({
  transferId: "transfer-123456",
  stage: "requested",
  isActive: true,
  isCompleted: false,
  ...overrides,
});

describe("TransferCard", () => {
  describe("Full view (active transfers)", () => {
    it("displays transfer ID (shortened)", () => {
      const transfer = createTransferState({ transferId: "transfer-123456" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText("#...123456")).toBeInTheDocument();
    });

    it("displays short transfer ID without ellipsis", () => {
      const transfer = createTransferState({ transferId: "ABC123" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText("#ABC123")).toBeInTheDocument();
    });

    it("displays priority badge for critical", () => {
      const transfer = createTransferState({ priority: "CRITICAL" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      const badge = screen.getByTestId("priority-badge");
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveTextContent("CRITICAL");
      expect(badge).toHaveAttribute("data-priority", "critical");
    });

    it("displays priority badge for urgent", () => {
      const transfer = createTransferState({ priority: "URGENT" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      const badge = screen.getByTestId("priority-badge");
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveTextContent("URGENT");
      expect(badge).toHaveAttribute("data-priority", "urgent");
    });

    it("displays priority badge for stable", () => {
      const transfer = createTransferState({ priority: "STABLE" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      const badge = screen.getByTestId("priority-badge");
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveTextContent("STABLE");
      expect(badge).toHaveAttribute("data-priority", "stable");
    });

    it("displays route information", () => {
      const transfer = createTransferState({
        originHospital: "Hospital A",
        destinationHospital: "Hospital B",
      });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText(/Hospital A/)).toBeInTheDocument();
      expect(screen.getByText(/Hospital B/)).toBeInTheDocument();
    });

    it("displays default origin/destination when not provided", () => {
      const transfer = createTransferState();
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText(/Origin/)).toBeInTheDocument();
      expect(screen.getByText(/Destination/)).toBeInTheDocument();
    });

    it("displays wait time when available", () => {
      const transfer = createTransferState({ waitTime: 0.5 }); // 30 minutes
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText(/Wait:/)).toBeInTheDocument();
      expect(screen.getByText("30m")).toBeInTheDocument();
    });

    it("displays elapsed time for active transfers", () => {
      const transfer = createTransferState({
        requestedTime: 5,
        isCompleted: false,
      });
      render(<TransferCard transfer={transfer} currentTime={7} />);

      expect(screen.getByText(/Elapsed:/)).toBeInTheDocument();
    });

    it("displays total time for completed transfers", () => {
      const transfer = createTransferState({
        isCompleted: true,
        totalTime: 2.5, // 2h 30m
      });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText(/Total:/)).toBeInTheDocument();
      expect(screen.getByText("2h 30m")).toBeInTheDocument();
    });

    it("displays ambulance ID when available", () => {
      const transfer = createTransferState({ ambulanceId: "AMB-42" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      expect(screen.getByText("AMB-42")).toBeInTheDocument();
    });

    it("renders progress bar", () => {
      const transfer = createTransferState({ stage: "dispatched" });
      render(<TransferCard transfer={transfer} currentTime={10} />);

      // Progress bar labels should be visible
      expect(screen.getByText("Req")).toBeInTheDocument();
      expect(screen.getByText("Disp")).toBeInTheDocument();
    });
  });

  describe("Compact view (completed transfers)", () => {
    it("displays checkmark for completed transfers", () => {
      const transfer = createTransferState({ isCompleted: true });
      render(
        <TransferCard transfer={transfer} currentTime={10} compact={true} />,
      );

      // Checkmark is rendered as HTML entity ✓
      expect(screen.getByText("✓")).toBeInTheDocument();
    });

    it("displays shortened transfer ID in compact view", () => {
      const transfer = createTransferState({ transferId: "transfer-567890" });
      render(
        <TransferCard transfer={transfer} currentTime={10} compact={true} />,
      );

      expect(screen.getByText("...567890")).toBeInTheDocument();
    });

    it("displays route in compact view", () => {
      const transfer = createTransferState({
        originHospital: "Origin",
        destinationHospital: "Dest",
      });
      render(
        <TransferCard transfer={transfer} currentTime={10} compact={true} />,
      );

      expect(screen.getByText(/Origin/)).toBeInTheDocument();
      expect(screen.getByText(/Dest/)).toBeInTheDocument();
    });

    it("displays total time in compact view", () => {
      const transfer = createTransferState({
        isCompleted: true,
        totalTime: 1.5, // 1h 30m
      });
      render(
        <TransferCard transfer={transfer} currentTime={10} compact={true} />,
      );

      expect(screen.getByText("1h 30m")).toBeInTheDocument();
    });

    it("does not show progress bar in compact view", () => {
      const transfer = createTransferState({ isCompleted: true });
      render(
        <TransferCard transfer={transfer} currentTime={10} compact={true} />,
      );

      // Progress bar labels should not be visible
      expect(screen.queryByText("Req")).not.toBeInTheDocument();
      expect(screen.queryByText("Disp")).not.toBeInTheDocument();
    });
  });
});
