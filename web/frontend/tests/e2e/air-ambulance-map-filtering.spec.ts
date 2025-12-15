/**
 * E2E tests for Air Ambulance map-based filtering
 *
 * Tests that stats and operator chart update when zooming/searching the map.
 */

import { test, expect } from "@playwright/test";

test.describe("Air Ambulance Map-Based Filtering", () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the Air Ambulance tab
    await page.goto("/rural-healthcare/air-ambulance");

    // Wait for the tab to load
    await page.waitForSelector('[data-testid="air-ambulance-tab"]', {
      timeout: 15000,
    });

    // Wait for data to load (stats should appear)
    await page.waitForTimeout(2000);
  });

  test("should show initial unfiltered stats", async ({ page }) => {
    // Verify stats are visible
    const statsSection = page.locator('[data-testid="air-ambulance-tab"]');
    await expect(statsSection).toBeVisible();

    // Check that we have "Total Aircraft" label (not "Aircraft in View")
    await expect(page.getByText("Total Aircraft")).toBeVisible();

    // Get initial aircraft count text
    const initialStats = await page.locator(".text-lg.font-bold").first().textContent();
    console.log("Initial aircraft count:", initialStats);
  });

  test("should filter stats when searching for a location", async ({ page }) => {
    // Get initial stats text
    const initialAircraftText = await page.locator(".text-lg.font-bold.text-primary-400").first().textContent();
    console.log("Initial aircraft count:", initialAircraftText);

    // Find the search box
    const searchBox = page.locator('[data-testid="location-search"]');
    await expect(searchBox).toBeVisible();

    // Search for Tuba City, AZ - use keyboard navigation
    await searchBox.click();
    await searchBox.fill("Tuba City, AZ");
    await page.waitForTimeout(1500);

    // Use keyboard to select first autocomplete result
    await searchBox.press("ArrowDown");
    await page.waitForTimeout(200);
    await searchBox.press("Enter");

    // Wait for map to zoom and idle event to fire
    await page.waitForTimeout(2500);

    // Take a screenshot for debugging
    await page.screenshot({
      path: "test-results/tuba-city-search.png",
      fullPage: true,
    });

    // Check if stats label changed to "Aircraft in View"
    const aircraftLabel = page.getByText("Aircraft in View");
    const hasFilteredLabel = await aircraftLabel.isVisible({ timeout: 2000 }).catch(() => false);
    console.log("Has 'Aircraft in View' label:", hasFilteredLabel);

    // Get the current stats
    const currentAircraftText = await page.locator(".text-lg.font-bold.text-primary-400").first().textContent();
    console.log("After search aircraft count:", currentAircraftText);

    // Check the chart title for filtering indication
    const chartTitle = await page.locator("h3").filter({ hasText: "Top Operators" }).textContent();
    console.log("Chart title:", chartTitle);

    // When zoomed in, should show filtered stats
    expect(hasFilteredLabel || chartTitle?.includes("in View")).toBe(true);
  });

  test("should filter when selecting a state from dropdown", async ({ page }) => {
    // Select Arizona from state dropdown
    const stateFilter = page.locator('[data-testid="state-filter"]');
    await stateFilter.selectOption("AZ");

    // Wait for filter to apply
    await page.waitForTimeout(1500);

    // Check chart title updates
    const chartTitle = await page.locator("h3").filter({ hasText: "Top Operators" }).textContent();
    console.log("Chart title after state filter:", chartTitle);

    // Should show "in AZ"
    expect(chartTitle).toContain("in AZ");
  });

  test("should show 'in View' label when zoomed in on map", async ({ page }) => {
    // Manually zoom the map by using double-click - need to zoom a lot from level 4 to reach 7+
    const mapContainer = page.locator('[data-testid="air-ambulance-tab"]').locator(".h-\\[500px\\]").first();

    // Double click to zoom in multiple times (each double-click increases zoom by ~1)
    for (let i = 0; i < 5; i++) {
      await mapContainer.dblclick();
      await page.waitForTimeout(500);
    }
    await page.waitForTimeout(1500);

    // Take screenshot
    await page.screenshot({
      path: "test-results/manual-zoom.png",
      fullPage: true,
    });

    // Check if stats update after zooming - should show "Aircraft in View" or "in View" in chart
    const aircraftLabel = page.getByText("Aircraft in View");
    const hasFilteredLabel = await aircraftLabel.isVisible({ timeout: 2000 }).catch(() => false);

    const chartTitle = await page.locator("h3").filter({ hasText: "Top Operators" }).textContent();
    console.log("Chart title after manual zoom:", chartTitle);
    console.log("Has 'Aircraft in View' label:", hasFilteredLabel);

    // Either stat label or chart title should indicate filtered view
    expect(hasFilteredLabel || chartTitle?.includes("in View")).toBe(true);
  });

  test("should reset map and filters when clicking reset button", async ({ page }) => {
    // First, apply some filters
    const stateFilter = page.locator('[data-testid="state-filter"]');
    await stateFilter.selectOption("AZ");
    await page.waitForTimeout(1000);

    // Verify filter is applied
    let chartTitle = await page.locator("h3").filter({ hasText: "Top Operators" }).textContent();
    expect(chartTitle).toContain("in AZ");

    // Uncheck coverage circles
    const coverageCheckbox = page.locator('[data-testid="coverage-circles-checkbox"]');
    await coverageCheckbox.click();
    await expect(coverageCheckbox).not.toBeChecked();

    // Toggle off Air Ambulance filter
    const airAmbulanceFilter = page.locator('[data-testid="filter-air-ambulance"]');
    await airAmbulanceFilter.click();
    await page.waitForTimeout(500);

    // Click reset button
    const resetButton = page.locator('[data-testid="reset-map-button"]');
    await expect(resetButton).toBeVisible();
    await resetButton.click();
    await page.waitForTimeout(1000);

    // Verify state filter is cleared
    await expect(stateFilter).toHaveValue("");

    // Verify coverage circles checkbox is checked again
    await expect(coverageCheckbox).toBeChecked();

    // Verify chart title no longer shows state filter
    chartTitle = await page.locator("h3").filter({ hasText: "Top Operators" }).textContent();
    expect(chartTitle).not.toContain("in AZ");
    expect(chartTitle).not.toContain("in View");

    // Verify stats show "Total Aircraft" (not filtered)
    await expect(page.getByText("Total Aircraft")).toBeVisible();
  });

  test("should have all facility filter buttons active by default", async ({ page }) => {
    // All three filter buttons should be active (highlighted) by default
    const airAmbulanceFilter = page.locator('[data-testid="filter-air-ambulance"]');
    const ihsFilter = page.locator('[data-testid="filter-ihs"]');
    const ruralFilter = page.locator('[data-testid="filter-rural"]');

    // Check buttons are visible
    await expect(airAmbulanceFilter).toBeVisible();
    await expect(ihsFilter).toBeVisible();
    await expect(ruralFilter).toBeVisible();

    // Check they have the active class (bg-cyan-600, bg-purple-600, bg-red-600)
    await expect(airAmbulanceFilter).toHaveClass(/bg-cyan-600/);
    await expect(ihsFilter).toHaveClass(/bg-purple-600/);
    await expect(ruralFilter).toHaveClass(/bg-red-600/);
  });

  test("should toggle facility types when clicking filter buttons", async ({ page }) => {
    const ihsFilter = page.locator('[data-testid="filter-ihs"]');

    // IHS should be active by default
    await expect(ihsFilter).toHaveClass(/bg-purple-600/);

    // Click to deactivate
    await ihsFilter.click();
    await page.waitForTimeout(300);

    // Should now be inactive (no bg-purple-600 class)
    await expect(ihsFilter).not.toHaveClass(/bg-purple-600/);

    // Click to reactivate
    await ihsFilter.click();
    await page.waitForTimeout(300);

    // Should be active again
    await expect(ihsFilter).toHaveClass(/bg-purple-600/);
  });

  test("debug: verify filtering works with coverage overlap", async ({ page }) => {
    // Search for a location that should be within coverage but not have a base directly
    const searchBox = page.locator('[data-testid="location-search"]');
    await searchBox.click();
    await searchBox.fill("Flagstaff, AZ");
    await page.waitForTimeout(1500);
    await searchBox.press("ArrowDown");
    await page.waitForTimeout(200);
    await searchBox.press("Enter");
    await page.waitForTimeout(2500);

    await page.screenshot({
      path: "test-results/flagstaff-coverage.png",
      fullPage: true,
    });

    // Get all stat values
    const statLabels = page.locator('[data-testid="air-ambulance-tab"] .text-\\[10px\\].text-gray-400');
    const labelCount = await statLabels.count();
    console.log("Stat labels found:", labelCount);
    for (let i = 0; i < Math.min(labelCount, 5); i++) {
      const label = await statLabels.nth(i).textContent();
      console.log(`Label ${i}:`, label);
    }

    const statValues = page.locator('[data-testid="air-ambulance-tab"] .text-lg.font-bold');
    const valueCount = await statValues.count();
    for (let i = 0; i < Math.min(valueCount, 5); i++) {
      const value = await statValues.nth(i).textContent();
      console.log(`Value ${i}:`, value);
    }

    // Chart title should indicate "in View"
    const chartTitle = await page.locator("h3").filter({ hasText: "Top Operators" }).textContent();
    console.log("Chart title:", chartTitle);
  });
});
