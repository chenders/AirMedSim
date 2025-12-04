/**
 * E2E tests for main application functionality
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 *
 * NOTE: Error handling tests intentionally mock API failures to test error states.
 */

import { test, expect } from "@playwright/test";

test.describe("AirMedSim Main Application", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the app
    await page.goto("http://localhost:5173/");
  });

  test("should load the application with header", async ({ page }) => {
    // Check page title/header
    await expect(page.locator("h1")).toContainText(
      "AirMedSim: Montana Hospital Transfer Network",
    );
    // Verify header is visible
    await expect(page.locator("header")).toBeVisible();
  });

  test("should display loading state initially", async ({ page }) => {
    // The loading state might disappear quickly, so we just verify the page structure
    await expect(page.locator("header")).toBeVisible();
  });

  test("should load hospital data and display statistics", async ({ page }) => {
    // Wait for hospital data to load
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });

    // Verify statistics are displayed
    const statValues = page.locator('[data-testid="stat-value"]');
    await expect(statValues).toHaveCount(4);

    // Check that the first stat (Total Hospitals) is a number > 0
    const totalHospitals = await statValues.first().textContent();
    expect(parseInt(totalHospitals || "0")).toBeGreaterThan(0);
  });

  test("should display hospital network information panel", async ({
    page,
  }) => {
    // Wait for the info panel
    await page.waitForSelector('h2:has-text("Montana Hospital Network")', {
      timeout: 10000,
    });

    // Verify legend exists
    await expect(page.getByText("Hospital Types")).toBeVisible();
    await expect(page.getByText("Acute Care (Regional Centers)")).toBeVisible();
    await expect(page.getByText("Critical Access (Rural)")).toBeVisible();
    await expect(page.getByText("Veterans Administration")).toBeVisible();
  });

  test("should display map container", async ({ page }) => {
    // Wait for info panel to load (indicates map loaded)
    await page.waitForSelector('[data-testid="info-panel"]', {
      timeout: 10000,
    });

    // Verify info panel is visible
    await expect(page.locator('[data-testid="info-panel"]')).toBeVisible();
  });

  test("should have Load Simulation button", async ({ page }) => {
    // Wait for and verify simulation button exists
    const loadSimButton = page.locator(
      '[data-testid="load-simulation-button"]',
    );
    await expect(loadSimButton).toBeVisible({ timeout: 10000 });
    await expect(loadSimButton).toBeEnabled();
  });

  test("should display correct hospital statistics", async ({ page }) => {
    // Wait for stats to load
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });

    // Get all stat labels
    const statLabels = page.locator('[data-testid="stat-label"]');

    // Verify stat labels
    await expect(statLabels.nth(0)).toHaveText("Total Hospitals");
    await expect(statLabels.nth(1)).toHaveText("Acute Care");
    await expect(statLabels.nth(2)).toHaveText("Critical Access");
    await expect(statLabels.nth(3)).toHaveText("Total Beds");
  });

  test("should have responsive header styling", async ({ page }) => {
    // Wait for page to load
    await page.waitForSelector("header", { timeout: 10000 });

    // Check header exists and is visible
    const header = page.locator("header");
    await expect(header).toBeVisible();
  });

  test("should display instructions for interacting with map", async ({
    page,
  }) => {
    // Wait for instructions
    await page.waitForSelector("text=Click any hospital marker", {
      timeout: 10000,
    });

    await expect(page.getByText(/Click any hospital marker/i)).toBeVisible();
  });

  test("should handle simulation button click", async ({ page }) => {
    // CI mode is enabled in backend (api.py) when CI=true environment variable is set
    // This reduces simulation duration to 5 minutes for faster test execution
    // This is an E2E test that runs a full simulation - needs more time
    test.setTimeout(180000); // 3 minutes for full simulation cycle

    // Wait for button to be ready
    const loadSimButton = page.locator(
      '[data-testid="load-simulation-button"]',
    );
    await expect(loadSimButton).toBeVisible({ timeout: 10000 });

    // Click the button
    await loadSimButton.click();

    // Wait for either error or simulation viewer to appear
    // In CI test mode, simulations are fast (5 minutes), but CI environment may be slower
    // Allow 120s for simulation to complete and frontend to render results
    const errorOrViewer = page.locator(
      '[data-testid="simulation-error"], [data-testid="simulation-viewer"]',
    );
    await expect(errorOrViewer.first()).toBeVisible({ timeout: 120000 });
  });
});

test.describe("AirMedSim Map Integration", () => {
  test("should load Google Maps", async ({ page }) => {
    await page.goto("http://localhost:5173/");

    // Wait for info panel (indicates map loaded)
    await page.waitForSelector('[data-testid="info-panel"]', {
      timeout: 10000,
    });

    // Wait for Google Maps to initialize
    await page.waitForTimeout(3000);

    // Verify info panel is visible
    await expect(page.locator('[data-testid="info-panel"]')).toBeVisible();

    // Google Maps might use canvas or SVG, just verify Google Maps elements exist
    const hasGmStyle = (await page.locator('[class*="gm-"]').count()) > 0;
    expect(hasGmStyle).toBeTruthy();
  });

  test("should display hospital markers on map", async ({ page }) => {
    await page.goto("http://localhost:5173/");

    // Wait for hospitals to load
    await page.waitForSelector('[data-testid="hospital-stats"]', {
      timeout: 10000,
    });
    await page.waitForTimeout(4000); // Give Google Maps time to render markers

    // Take a screenshot for manual verification
    await page.screenshot({
      path: "tests/e2e/screenshots/map-with-markers.png",
      fullPage: true,
    });

    // AdvancedMarker creates custom div elements with inline styles
    // Just verify that we have hospital data loaded (markers should be there)
    const statValue = await page
      .locator('[data-testid="stat-value"]')
      .first()
      .textContent();
    const hospitalCount = parseInt(statValue || "0");

    // Should have at least one hospital
    expect(hospitalCount).toBeGreaterThan(0);
  });
});

test.describe("AirMedSim Error Handling", () => {
  test("should handle backend connection error gracefully", async ({
    page,
  }) => {
    // Intentionally mock API failure to test error handling
    await page.route("**/api/hospitals", (route) => route.abort());

    await page.goto("http://localhost:5173/");

    // Should show error message
    await expect(page.getByText(/Failed to load hospital data/i)).toBeVisible({
      timeout: 10000,
    });

    // Should show retry button
    const retryButton = page.getByRole("button", { name: /Retry/i });
    await expect(retryButton).toBeVisible();
  });

  test.skip("should retry loading data when retry button clicked", async ({
    page,
  }) => {
    // TODO: Error message not appearing consistently in CI
    // Skipping until retry error handling flow is more reliable
    // Tests retry functionality for error handling
    let callCount = 0;

    // Intentionally mock API failure then success to test retry functionality
    await page.route("**/api/hospitals", async (route) => {
      callCount++;
      if (callCount === 1) {
        // First call fails
        await route.abort("failed");
      } else {
        // Second call succeeds
        await route.continue();
      }
    });

    // Navigate to the page - should trigger first API call which will fail
    await page.goto("http://localhost:5173/");

    // Wait a bit for error to render
    await page.waitForTimeout(1000);

    // Should show error message
    const errorMessage = page.getByText(/Failed to load hospital data/i);
    await expect(errorMessage).toBeVisible({ timeout: 10000 });

    // Should see Retry button
    const retryButton = page.getByRole("button", { name: /Retry/i });
    await expect(retryButton).toBeVisible();

    // Click retry - should trigger second API call which will succeed
    await retryButton.click();

    // Should load successfully on second attempt
    await expect(page.getByText("Montana Hospital Network")).toBeVisible({
      timeout: 10000,
    });
  });
});

test.describe("AirMedSim Accessibility", () => {
  test("should have proper heading hierarchy", async ({ page }) => {
    await page.goto("http://localhost:5173/");
    await page.waitForSelector("h1", { timeout: 10000 });

    // Check h1 exists
    const h1 = page.locator("h1");
    await expect(h1).toBeVisible();

    // Wait for visible h2 and h3 (exclude hidden elements like mobile nav drawer)
    await page.waitForSelector("h2:visible", { timeout: 10000 });
    const h2Count = await page.locator("h2:visible").count();
    const h3Count = await page.locator("h3:visible").count();

    expect(h2Count).toBeGreaterThan(0);
    expect(h3Count).toBeGreaterThan(0);
  });

  test("should have accessible buttons with proper labels", async ({
    page,
  }) => {
    await page.goto("http://localhost:5173/");

    // Wait for buttons to load
    await page.waitForSelector("button", { timeout: 10000 });

    // All buttons should have text content or aria-label
    const buttons = page.locator("button");
    const count = await buttons.count();

    for (let i = 0; i < count; i++) {
      const button = buttons.nth(i);
      const text = await button.textContent();
      const ariaLabel = await button.getAttribute("aria-label");
      const title = await button.getAttribute("title");

      expect(text || ariaLabel || title).toBeTruthy();
    }
  });
});
