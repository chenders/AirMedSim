/**
 * E2E tests for Load Simulation button placement in side panel
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 */

import { test, expect } from "@playwright/test";

test.describe("Load Simulation Button in Side Panel", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the application
    await page.goto("/");
    await page.waitForTimeout(500);
  });

  test("should display Load Simulation button in side panel", async ({
    page,
  }) => {
    // Wait for hospitals to load
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });

    // Button should be in the info panel element (side panel)
    const infoPanel = page.locator('[data-testid="info-panel"]');
    await expect(infoPanel).toBeVisible();

    // Button should be a descendant of info panel
    const buttonInPanel = infoPanel.locator(
      '[data-testid="load-simulation-button"]',
    );
    await expect(buttonInPanel).toBeVisible();
  });

  test("should not display Load Simulation button in header", async ({
    page,
  }) => {
    // Wait for page to load
    await page.waitForLoadState("networkidle");

    // Check that the simulation button is not in the header
    const header = page.locator("header");
    const buttonInHeader = header.locator(
      '[data-testid="load-simulation-button"]',
    );

    // The button should not be in the header
    await expect(buttonInHeader).not.toBeVisible();
  });

  test("should position button within the side panel", async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });

    const infoPanel = page.locator('[data-testid="info-panel"]');
    await expect(infoPanel).toBeVisible();

    // Get bounding boxes
    const panelBox = await infoPanel.boundingBox();
    const buttonBox = await loadButton.boundingBox();

    expect(panelBox).not.toBeNull();
    expect(buttonBox).not.toBeNull();

    if (panelBox && buttonBox) {
      // Button should be within panel vertically
      expect(buttonBox.y).toBeGreaterThanOrEqual(panelBox.y);
      expect(buttonBox.y + buttonBox.height).toBeLessThanOrEqual(
        panelBox.y + panelBox.height,
      );

      // Button should be within panel horizontally
      expect(buttonBox.x).toBeGreaterThanOrEqual(panelBox.x);
      expect(buttonBox.x + buttonBox.width).toBeLessThanOrEqual(
        panelBox.x + panelBox.width,
      );
    }
  });

  test("should maintain button styling with primary-600 background", async ({
    page,
  }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });

    // Check that button has appropriate styling
    const backgroundColor = await loadButton.evaluate((el) => {
      return window.getComputedStyle(el).backgroundColor;
    });

    // Should have primary-600 background (rgb(85, 104, 211) or similar blue)
    // Allowing some tolerance for different browsers/rendering
    expect(backgroundColor).toMatch(
      /rgb\((7[0-9]|8[0-9]|9[0-9]|10[0-9]),\s*(9[0-9]|10[0-9]|11[0-9]),\s*(19[0-9]|20[0-9]|21[0-9]|22[0-9])\)/,
    );
  });

  test("should show error messages in side panel when simulation fails", async ({
    page,
  }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });

    // Mock a failed simulation response
    await page.route("**/api/simulation/run*", (route) => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({ detail: "Test error" }),
      });
    });

    await loadButton.click();
    await page.waitForTimeout(1000);

    // Error should be visible near the button in side panel
    const infoPanel = page.locator('[data-testid="info-panel"]');
    const errorInPanel = infoPanel.locator('[data-testid="simulation-error"]');

    await expect(errorInPanel).toBeVisible();
  });
});
