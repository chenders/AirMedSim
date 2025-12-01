/**
 * Tests for formatter utility functions
 */

import { describe, it, expect } from "vitest";
import {
  formatDuration,
  formatTime,
  formatTimeHMS,
  formatTimeHM,
  formatCurrency,
} from "./formatters";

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

describe("formatTimeHMS", () => {
  it("formats zero correctly", () => {
    expect(formatTimeHMS(0)).toBe("00:00:00");
  });

  it("formats whole hours", () => {
    expect(formatTimeHMS(1)).toBe("01:00:00");
    expect(formatTimeHMS(12)).toBe("12:00:00");
    expect(formatTimeHMS(100)).toBe("100:00:00");
  });

  it("formats hours and minutes", () => {
    expect(formatTimeHMS(1.5)).toBe("01:30:00"); // 1h 30m
    expect(formatTimeHMS(2.25)).toBe("02:15:00"); // 2h 15m
    expect(formatTimeHMS(2.75)).toBe("02:45:00"); // 2h 45m
  });

  it("formats hours, minutes, and seconds", () => {
    expect(formatTimeHMS(1.5 + 30 / 3600)).toBe("01:30:30"); // 1h 30m 30s
    expect(formatTimeHMS(2.5 + 15 / 3600)).toBe("02:30:15"); // 2h 30m 15s
  });

  it("pads single digits with zeros", () => {
    expect(formatTimeHMS(5 / 60)).toBe("00:05:00"); // 5 minutes
    expect(formatTimeHMS(1 / 60)).toBe("00:01:00"); // 1 minute
  });
});

describe("formatTimeHM", () => {
  it("formats zero correctly", () => {
    expect(formatTimeHM(0)).toBe("0h 0m");
  });

  it("formats whole hours", () => {
    expect(formatTimeHM(1)).toBe("1h 0m");
    expect(formatTimeHM(5)).toBe("5h 0m");
    expect(formatTimeHM(24)).toBe("24h 0m");
  });

  it("formats hours and minutes", () => {
    expect(formatTimeHM(1.5)).toBe("1h 30m");
    expect(formatTimeHM(2.25)).toBe("2h 15m");
    expect(formatTimeHM(3.75)).toBe("3h 45m");
  });

  it("floors fractional minutes", () => {
    expect(formatTimeHM(1.508)).toBe("1h 30m"); // 1h 30.48m -> 1h 30m
    expect(formatTimeHM(2.99)).toBe("2h 59m"); // 2h 59.4m -> 2h 59m
  });
});

describe("formatCurrency", () => {
  it("formats whole numbers", () => {
    expect(formatCurrency(100)).toBe("$100");
    expect(formatCurrency(1000)).toBe("$1,000");
    expect(formatCurrency(1000000)).toBe("$1,000,000");
  });

  it("rounds to nearest dollar", () => {
    expect(formatCurrency(100.49)).toBe("$100");
    expect(formatCurrency(100.99)).toBe("$101");
    expect(formatCurrency(12345.67)).toBe("$12,346");
  });

  it("formats zero", () => {
    expect(formatCurrency(0)).toBe("$0");
  });

  it("handles large values with commas", () => {
    expect(formatCurrency(999999999)).toBe("$999,999,999");
  });
});
