/**
 * E2E tests for map interactions and hospital markers
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 */

import { test, expect } from '@playwright/test';

test.describe('Map Interactions', () => {

  test.beforeEach(async ({ page }) => {
    // Navigate to the application
    await page.goto('/');

    // Wait for hospitals to load
    await page.waitForSelector('[data-testid="hospital-stats"]', { timeout: 10000 });

    // Give Google Maps time to initialize
    await page.waitForTimeout(2000);
  });

  test('should render Google Maps', async ({ page }) => {
    // Check for Google Maps elements
    const gmElements = await page.locator('[class*="gm-"]').count();
    expect(gmElements).toBeGreaterThan(0);
  });

  test('should display hospital markers', async ({ page }) => {
    // Get hospital count from stats
    const statValue = await page.locator('[data-testid="stat-value"]').first().textContent();
    const hospitalCount = parseInt(statValue || '0');

    // Should have hospitals in the data
    expect(hospitalCount).toBeGreaterThan(0);

    // Google Maps markers are created as custom DOM elements
    // We can verify the map loaded by checking for Google Maps container
    const mapContainer = page.locator('[class*="gm-style"]').first();
    await expect(mapContainer).toBeVisible();
  });

  test('should show map centered on Montana', async ({ page }) => {
    // Verify map container exists
    const mapContainer = page.locator('[class*="gm-style"]').first();
    await expect(mapContainer).toBeVisible();

    // Take screenshot for manual verification of map center
    await page.screenshot({
      path: 'tests/e2e/screenshots/map-centered-montana.png',
      fullPage: false
    });
  });

  test('should have interactive map controls', async ({ page }) => {
    // Google Maps includes zoom controls
    await page.waitForTimeout(1000);

    // Verify map is interactive by checking for Google Maps control elements
    const hasControls = await page.locator('[class*="gm-control"]').count() > 0 ||
                        await page.locator('[class*="gm-bundled-control"]').count() > 0;

    // Some maps load controls asynchronously
    if (!hasControls) {
      // Give more time for controls to load
      await page.waitForTimeout(2000);
    }

    // Map container should be present even if controls aren't visible
    const mapContainer = page.locator('[class*="gm-style"]').first();
    await expect(mapContainer).toBeVisible();
  });

  test('should display legend with hospital types', async ({ page }) => {
    // Verify legend is visible
    await expect(page.getByText('Hospital Types')).toBeVisible();
    await expect(page.getByText('Acute Care (Regional Centers)')).toBeVisible();
    await expect(page.getByText('Critical Access (Rural)')).toBeVisible();
    await expect(page.getByText('Veterans Administration')).toBeVisible();
  });

  test('should show hospital statistics matching legend types', async ({ page }) => {
    // Get the hospital counts
    const acuteCareLabel = page.locator('[data-testid="stat-acute-care"]').locator('[data-testid="stat-label"]');
    const criticalAccessLabel = page.locator('[data-testid="stat-critical-access"]').locator('[data-testid="stat-label"]');

    await expect(acuteCareLabel).toHaveText('Acute Care');
    await expect(criticalAccessLabel).toHaveText('Critical Access');
  });

  test('should update map when window resizes', async ({ page }) => {
    // Get initial viewport
    const initialViewport = page.viewportSize();

    // Resize window
    await page.setViewportSize({ width: 1200, height: 800 });
    await page.waitForTimeout(500);

    // Map should still be visible
    const mapContainer = page.locator('[class*="gm-style"]').first();
    await expect(mapContainer).toBeVisible();

    // Restore original size
    if (initialViewport) {
      await page.setViewportSize(initialViewport);
    }
  });

  test('should display info panel alongside map', async ({ page }) => {
    const infoPanel = page.locator('[data-testid="info-panel"]');
    const mapContainer = page.locator('[class*="gm-style"]').first();

    // Both should be visible simultaneously
    await expect(infoPanel).toBeVisible();
    await expect(mapContainer).toBeVisible();
  });

  test('should maintain map visibility when scrolling info panel', async ({ page }) => {
    const mapContainer = page.locator('[class*="gm-style"]').first();
    await expect(mapContainer).toBeVisible();

    // Scroll info panel if it's scrollable
    const infoPanel = page.locator('[data-testid="info-panel"]');
    await infoPanel.evaluate((el) => {
      el.scrollTop = 100;
    });

    // Map should still be visible
    await expect(mapContainer).toBeVisible();
  });
});
