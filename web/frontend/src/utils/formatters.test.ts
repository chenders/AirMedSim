/**
 * Tests for formatter utility functions
 */

import { describe, it, expect } from "vitest";
import { formatDuration, formatTime } from "./formatters";

describe("formatDuration", () => {
  it("returns dash for undefined", () => {
    expect(formatDuration(undefined)).toBe("-");
  });

  it("returns dash for null", () => {
    expect(formatDuration(null)).toBe("-");
  });

  it("returns <1m for very short durations", () => {
    expect(formatDuration(0.01)).toBe("<1m"); // 0.01 hours = 0.6 minutes
    expect(formatDuration(0.001)).toBe("<1m");
  });

  it("formats minutes correctly", () => {
    expect(formatDuration(0.5)).toBe("30m"); // 30 minutes
    expect(formatDuration(0.25)).toBe("15m"); // 15 minutes
    expect(formatDuration(0.75)).toBe("45m"); // 45 minutes
  });

  it("formats hours correctly", () => {
    expect(formatDuration(1)).toBe("1h"); // 1 hour exactly
    expect(formatDuration(2)).toBe("2h"); // 2 hours exactly
    expect(formatDuration(5)).toBe("5h"); // 5 hours exactly
  });

  it("formats hours and minutes correctly", () => {
    expect(formatDuration(1.5)).toBe("1h 30m"); // 1 hour 30 minutes
    expect(formatDuration(2.25)).toBe("2h 15m"); // 2 hours 15 minutes
    expect(formatDuration(3.75)).toBe("3h 45m"); // 3 hours 45 minutes
  });

  it("handles edge cases", () => {
    expect(formatDuration(0)).toBe("<1m"); // 0 hours
    expect(formatDuration(0.0166667)).toBe("1m"); // ~1 minute
  });

  it("rounds to nearest minute", () => {
    expect(formatDuration(0.508)).toBe("30m"); // 30.48 minutes -> 30m
    expect(formatDuration(0.517)).toBe("31m"); // 31.02 minutes -> 31m
  });
});

describe("formatTime", () => {
  it("formats whole hours", () => {
    expect(formatTime(0)).toBe("0h");
    expect(formatTime(1)).toBe("1h");
    expect(formatTime(24)).toBe("24h");
    expect(formatTime(100)).toBe("100h");
  });

  it("floors fractional hours", () => {
    expect(formatTime(1.5)).toBe("1h");
    expect(formatTime(2.9)).toBe("2h");
    expect(formatTime(23.99)).toBe("23h");
  });

  it("handles large values", () => {
    expect(formatTime(168)).toBe("168h"); // 1 week
    expect(formatTime(720)).toBe("720h"); // 30 days
  });
});
