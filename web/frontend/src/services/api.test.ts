import { describe, it, expect } from "vitest";
import { computeApiBaseUrl } from "./apiUrl";

describe("computeApiBaseUrl", () => {
  describe("production (standard ports)", () => {
    it("uses same origin when port is empty (HTTPS default)", () => {
      const result = computeApiBaseUrl(
        "airmed.maxandbramble.org",
        "https:",
        "", // empty port = standard HTTPS
        "http://localhost:9000", // should be ignored in production
      );
      expect(result).toBe("https://airmed.maxandbramble.org");
    });

    it("uses same origin when port is 443", () => {
      const result = computeApiBaseUrl(
        "airmed.maxandbramble.org",
        "https:",
        "443",
        "http://localhost:9000",
      );
      expect(result).toBe("https://airmed.maxandbramble.org");
    });

    it("uses same origin when port is 80", () => {
      const result = computeApiBaseUrl(
        "example.com",
        "http:",
        "80",
        "http://localhost:9000",
      );
      expect(result).toBe("http://example.com");
    });

    it("ignores VITE_API_URL even if set to localhost", () => {
      // This is the key test - production should NEVER use localhost
      const result = computeApiBaseUrl(
        "airmed.maxandbramble.org",
        "https:",
        "",
        "http://localhost:9000",
      );
      expect(result).not.toContain("localhost");
      expect(result).toBe("https://airmed.maxandbramble.org");
    });
  });

  describe("local development (non-standard ports)", () => {
    it("uses VITE_API_URL when on non-standard port and env var is set", () => {
      const result = computeApiBaseUrl(
        "localhost",
        "http:",
        "5173", // Vite dev server port
        "http://localhost:9000",
      );
      expect(result).toBe("http://localhost:9000");
    });

    it("uses VITE_API_URL when on port 3000", () => {
      const result = computeApiBaseUrl(
        "localhost",
        "http:",
        "3000",
        "http://localhost:8000",
      );
      expect(result).toBe("http://localhost:8000");
    });

    it("falls back to port 9000 when no env var is set", () => {
      const result = computeApiBaseUrl(
        "localhost",
        "http:",
        "5173",
        undefined, // no VITE_API_URL
      );
      expect(result).toBe("http://localhost:9000");
    });

    it("falls back to port 9000 when env var is empty string", () => {
      const result = computeApiBaseUrl("localhost", "http:", "5173", "");
      expect(result).toBe("http://localhost:9000");
    });
  });

  describe("edge cases", () => {
    it("handles custom domain on non-standard port", () => {
      const result = computeApiBaseUrl(
        "dev.example.com",
        "http:",
        "8080",
        "http://api.example.com:8000",
      );
      expect(result).toBe("http://api.example.com:8000");
    });

    it("handles IP address in production", () => {
      const result = computeApiBaseUrl("192.168.1.100", "http:", "", undefined);
      expect(result).toBe("http://192.168.1.100");
    });
  });
});
