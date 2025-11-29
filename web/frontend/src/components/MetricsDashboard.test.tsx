/**
 * Tests for MetricsDashboard component
 * Tests compact metrics display with sparklines
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MetricsDashboard } from "./MetricsDashboard";
import type { SimulationMetrics } from "../types";

// Mock recharts to avoid rendering issues in tests
vi.mock("recharts", () => ({
  LineChart: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="line-chart">{children}</div>
  ),
  Line: () => <div data-testid="line" />,
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="responsive-container">{children}</div>
  ),
}));

const createMockMetrics = (
  overrides: Partial<SimulationMetrics> = {},
): SimulationMetrics => ({
  activeTransfers: 5,
  completedTransfers: 25,
  averageWaitTime: 0.5,
  averageTransportTime: 1.25,
  waitTimeSeries: [],
  transportTimeSeries: [],
  hospitalUtilization: new Map(),
  ...overrides,
});

describe("MetricsDashboard", () => {
  it("renders metrics dashboard with correct test id", () => {
    const metrics = createMockMetrics();
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByTestId("metrics-dashboard")).toBeInTheDocument();
  });

  it("displays current time", () => {
    const metrics = createMockMetrics();
    render(<MetricsDashboard metrics={metrics} currentTime={24} />);

    expect(screen.getByTestId("current-time")).toHaveTextContent("Time: 24h");
  });

  it("displays metrics header", () => {
    const metrics = createMockMetrics();
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByText("Metrics")).toBeInTheDocument();
  });

  it("displays active transfers count", () => {
    const metrics = createMockMetrics({ activeTransfers: 8 });
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByTestId("metric-active-transfers")).toBeInTheDocument();
    expect(screen.getByTestId("metric-active-transfers")).toHaveTextContent(
      "8",
    );
  });

  it("displays completed transfers count", () => {
    const metrics = createMockMetrics({ completedTransfers: 42 });
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByTestId("metric-completed")).toBeInTheDocument();
    expect(screen.getByTestId("metric-completed")).toHaveTextContent("42");
  });

  it("displays formatted wait time", () => {
    const metrics = createMockMetrics({ averageWaitTime: 0.5 }); // 30 minutes
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByTestId("metric-wait-time")).toBeInTheDocument();
    expect(screen.getByTestId("metric-wait-time")).toHaveTextContent("30m");
  });

  it("displays formatted transport time", () => {
    const metrics = createMockMetrics({ averageTransportTime: 1.5 }); // 1h 30m
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByTestId("metric-transport-time")).toBeInTheDocument();
    expect(screen.getByTestId("metric-transport-time")).toHaveTextContent(
      "1h 30m",
    );
  });

  it("displays metrics grid with all 4 metrics", () => {
    const metrics = createMockMetrics();
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    expect(screen.getByTestId("metrics-grid")).toBeInTheDocument();
    expect(screen.getByTestId("metric-active-transfers")).toBeInTheDocument();
    expect(screen.getByTestId("metric-completed")).toBeInTheDocument();
    expect(screen.getByTestId("metric-wait-time")).toBeInTheDocument();
    expect(screen.getByTestId("metric-transport-time")).toBeInTheDocument();
  });

  it("always displays both sparklines to prevent layout shift", () => {
    const metrics = createMockMetrics({
      waitTimeSeries: [],
      transportTimeSeries: [],
    });
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    // Both sparklines are always rendered even with empty data
    const charts = screen.getAllByTestId("responsive-container");
    expect(charts.length).toBe(2);
  });

  it("displays sparklines with correct labels", () => {
    const metrics = createMockMetrics({
      waitTimeSeries: [
        { time: 0, value: 0.2 },
        { time: 1, value: 0.3 },
      ],
      transportTimeSeries: [
        { time: 0, value: 0.8 },
        { time: 1, value: 1.0 },
      ],
    });
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    // Sparkline labels are "Avg Wait" and "Avg Transport"
    // Note: Metric cards also have similar labels, so we check for presence, not count
    expect(screen.getByText("Avg Wait")).toBeInTheDocument();
    // "Avg Transport" appears twice - once in metric card (title) and once in sparkline
    expect(screen.getAllByText("Avg Transport").length).toBeGreaterThanOrEqual(
      1,
    );
  });

  it("displays sparklines with data values below chart", () => {
    const metrics = createMockMetrics({
      waitTimeSeries: [{ time: 0, value: 0.25 }], // 15 minutes (unique value)
      transportTimeSeries: [{ time: 0, value: 2.5 }], // 2h 30m (unique value)
    });
    render(<MetricsDashboard metrics={metrics} currentTime={12} />);

    // Values are displayed below the chart - using unique values to avoid duplicates with metric cards
    expect(screen.getByText("15m")).toBeInTheDocument();
    expect(screen.getByText("2h 30m")).toBeInTheDocument();
  });

  it("handles zero values gracefully", () => {
    const metrics = createMockMetrics({
      activeTransfers: 0,
      completedTransfers: 0,
      averageWaitTime: 0,
      averageTransportTime: 0,
    });
    render(<MetricsDashboard metrics={metrics} currentTime={0} />);

    expect(screen.getByTestId("metric-active-transfers")).toHaveTextContent(
      "0",
    );
    expect(screen.getByTestId("metric-completed")).toHaveTextContent("0");
    expect(screen.getByTestId("current-time")).toHaveTextContent("Time: 0h");
  });
});
