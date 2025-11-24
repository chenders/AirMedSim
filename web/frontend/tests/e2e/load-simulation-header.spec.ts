/**
 * E2E tests for Load Simulation button placement in header
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 */

import { test, expect } from "@playwright/test";

test.describe("Load Simulation Button in Header", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the application
    await page.goto("/");
    await page.waitForTimeout(500);
  });

  test("should display Load Simulation button in header", async ({ page }) => {
    // Wait for hospitals to load
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });

    // Button should be in the header element
    const header = page.locator("header");
    await expect(header).toBeVisible();

    // Button should be a descendant of header
    const buttonInHeader = header.locator(
      '[data-testid="load-simulation-button"]',
    );
    await expect(buttonInHeader).toBeVisible();
  });

  test("should not display Load Simulation button in right sidebar", async ({
    page,
  }) => {
    // Wait for page to load
    await page.waitForLoadState("networkidle");

    // Check that the old simulation section is not present in the sidebar
    const infoPanel = page.locator('[data-testid="info-panel"]');
    const oldSimSection = infoPanel.locator(
      '[data-testid="simulation-section"]',
    );

    // The old simulation section should not exist
    await expect(oldSimSection).not.toBeVisible();
  });

  test("should position button to the right of the header title", async ({
    page,
  }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });

    const header = page.locator("header");
    await expect(header).toBeVisible();

    // Get bounding boxes
    const headerBox = await header.boundingBox();
    const buttonBox = await loadButton.boundingBox();

    expect(headerBox).not.toBeNull();
    expect(buttonBox).not.toBeNull();

    if (headerBox && buttonBox) {
      // Button should be within header vertically
      expect(buttonBox.y).toBeGreaterThanOrEqual(headerBox.y);
      expect(buttonBox.y + buttonBox.height).toBeLessThanOrEqual(
        headerBox.y + headerBox.height,
      );

      // Button should be on the right side of the header
      // (closer to right edge than left edge)
      const buttonCenterX = buttonBox.x + buttonBox.width / 2;
      const headerCenterX = headerBox.x + headerBox.width / 2;
      expect(buttonCenterX).toBeGreaterThan(headerCenterX);
    }
  });

  test("should show hint text in sidebar about header button", async ({
    page,
  }) => {
    await page.waitForLoadState("networkidle");

    // Look for hint text in the info panel
    const infoPanel = page.locator('[data-testid="info-panel"]');
    const hintText = infoPanel.getByText(/Load Simulation.*button.*header/i);

    await expect(hintText).toBeVisible();
  });

  test("should maintain button styling with primary-600 background on gradient", async ({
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

  test("should show error messages in header area when simulation fails", async ({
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

    // Error should be visible near the button in header
    const header = page.locator("header");
    const errorInHeader = header.locator('[data-testid="simulation-error"]');

    await expect(errorInHeader).toBeVisible();
  });
});
