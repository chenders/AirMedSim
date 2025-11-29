/**
 * E2E tests for Montana hospital map visualization
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 */

import { test, expect } from "@playwright/test";

test.describe("Hospital Map Visualization", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the application (calls real backend)
    await page.goto("/");

    // Wait a moment for React to initialize
    await page.waitForTimeout(100);
  });

  test("should load the application with header", async ({ page }) => {
    // Check for main heading (includes emoji)
    await expect(page.getByRole("heading", { level: 1 })).toContainText(
      "AirMedSim",
    );

    // Verify header is visible
    await expect(page.locator("header")).toBeVisible();
  });

  test("should display loading state initially then content", async ({
    page,
  }) => {
    // The loading state may flash by quickly, so we check that content eventually loads
    await page.waitForSelector('[data-testid="info-panel"]', {
      timeout: 10000,
    });

    // Verify we have the Montana Hospital Network heading
    await expect(
      page.getByRole("heading", { name: "Montana Hospital Network" }),
    ).toBeVisible();
  });

  test("should load and display hospital statistics", async ({ page }) => {
    // Wait for hospitals to load from real backend
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });

    // Verify stat labels exist (using testid to be specific)
    await expect(
      page.locator('[data-testid="stat-total-hospitals"]'),
    ).toBeVisible();
    await expect(page.locator('[data-testid="stat-acute-care"]')).toBeVisible();
    await expect(
      page.locator('[data-testid="stat-critical-access"]'),
    ).toBeVisible();
    await expect(page.locator('[data-testid="stat-total-beds"]')).toBeVisible();

    // Check for hospital count (should be > 0 from real backend)
    const statValues = page.locator('[data-testid="stat-value"]');
    const totalHospitals = await statValues.first().textContent();
    expect(parseInt(totalHospitals || "0")).toBeGreaterThan(0);
  });

  test("should display correct hospital type counts", async ({ page }) => {
    // Wait for stats to load from real backend
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });

    // Get all stat values
    const statValues = page.locator('[data-testid="stat-value"]');
    await expect(statValues).toHaveCount(4);

    // Verify all stats are numbers >= 0
    for (let i = 0; i < 4; i++) {
      const value = await statValues.nth(i).textContent();
      expect(parseInt(value || "0")).toBeGreaterThanOrEqual(0);
    }
  });

  test("should display the map container", async ({ page }) => {
    // Wait for map container (real backend)
    await page.waitForSelector('[data-testid="map-container"]', {
      timeout: 10000,
    });

    // Verify map container is visible
    await expect(page.locator('[data-testid="map-container"]')).toBeVisible();
  });

  test("should show legend with hospital types", async ({ page }) => {
    // Wait for data to load from real backend
    await page.waitForSelector('h2:has-text("Montana Hospital Network")', {
      timeout: 10000,
    });

    // Check legend items
    await expect(page.getByText("Hospital Types")).toBeVisible();
    await expect(page.getByText("Acute Care (Regional Centers)")).toBeVisible();
    await expect(page.getByText("Critical Access (Rural)")).toBeVisible();
    await expect(page.getByText("Veterans Administration")).toBeVisible();
  });

  test("should display instructions", async ({ page }) => {
    // Wait for content from real backend
    await page.waitForTimeout(2000);

    // Verify instructions are present
    await expect(page.getByText(/Click any hospital marker/i)).toBeVisible();
  });

  test("should have responsive layout", async ({ page }) => {
    // Wait for content to load from real backend
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });

    // Check that info panel is visible
    await expect(page.locator('[data-testid="info-panel"]')).toBeVisible();

    // Check header is visible
    await expect(page.locator("header")).toBeVisible();
  });

  test("should load without console errors", async ({ page }) => {
    const consoleErrors: string[] = [];

    page.on("console", (msg) => {
      if (msg.type() === "error") {
        // Filter out expected Google Maps errors
        const text = msg.text();
        if (!text.includes("Google Maps") && !text.includes("googleapis")) {
          consoleErrors.push(text);
        }
      }
    });

    // Wait for page to fully load from real backend
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });
    await page.waitForTimeout(2000); // Give time for any delayed errors

    // Check for unexpected console errors
    expect(consoleErrors).toHaveLength(0);
  });

  test("should display app correctly on mobile viewport", async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    // Wait for content from real backend
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });

    // Verify main elements are still visible
    await expect(page.locator("header")).toBeVisible();
  });
});
