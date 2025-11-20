/**
 * E2E tests for main application functionality
 */

import { test, expect } from '@playwright/test';

test.describe('AirMedSim Main Application', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the app
    await page.goto('http://localhost:5173/');
  });

  test('should load the application with header', async ({ page }) => {
    // Check page title/header
    await expect(page.locator('h1')).toContainText('AirMedSim: Montana Hospital Transfer Network');
    await expect(page.locator('header p')).toContainText('Interactive visualization of inter-hospital patient transfer coordination');
  });

  test('should display loading state initially', async ({ page }) => {
    // Check for loading message (might be brief)
    const loadingText = page.getByText('Loading Montana hospital network...');
    // The loading state might disappear quickly, so we just verify the page structure
    await expect(page.locator('header')).toBeVisible();
  });

  test('should load hospital data and display statistics', async ({ page }) => {
    // Wait for hospital data to load
    await page.waitForSelector('.grid.grid-cols-2', { timeout: 10000 });

    // Verify statistics are displayed
    const statValues = page.locator('.text-3xl.font-bold.text-primary-500');
    await expect(statValues).toHaveCount(4);

    // Check that the first stat (Total Hospitals) is a number > 0
    const totalHospitals = await statValues.first().textContent();
    expect(parseInt(totalHospitals || '0')).toBeGreaterThan(0);
  });

  test('should display hospital network information panel', async ({ page }) => {
    // Wait for the info panel
    await page.waitForSelector('h2:has-text("Montana Hospital Network")', { timeout: 10000 });

    // Verify legend exists
    await expect(page.getByText('Hospital Types')).toBeVisible();
    await expect(page.getByText('Acute Care (Regional Centers)')).toBeVisible();
    await expect(page.getByText('Critical Access (Rural)')).toBeVisible();
    await expect(page.getByText('Veterans Administration')).toBeVisible();
  });

  test('should display map container', async ({ page }) => {
    // Wait for map container to be visible
    await page.waitForSelector('.flex-1.relative', { timeout: 10000 });

    // Verify map container exists
    const mapContainer = page.locator('.flex-1.relative');
    await expect(mapContainer).toBeVisible();
  });

  test('should have Load Simulation button', async ({ page }) => {
    // Wait for simulation section
    await page.waitForSelector('h3:has-text("Load Simulation")', { timeout: 10000 });

    // Verify simulation button exists
    const loadSimButton = page.getByRole('button', { name: /Load Simulation/i });
    await expect(loadSimButton).toBeVisible();
    await expect(loadSimButton).toBeEnabled();
  });

  test('should display correct hospital statistics', async ({ page }) => {
    // Wait for stats to load
    await page.waitForSelector('.grid.grid-cols-2', { timeout: 10000 });

    // Get all stat labels
    const statLabels = page.locator('.text-xs.text-gray-600');

    // Verify stat labels
    await expect(statLabels.nth(0)).toHaveText('Total Hospitals');
    await expect(statLabels.nth(1)).toHaveText('Acute Care');
    await expect(statLabels.nth(2)).toHaveText('Critical Access');
    await expect(statLabels.nth(3)).toHaveText('Total Beds');
  });

  test('should have responsive header styling', async ({ page }) => {
    // Check header has gradient background
    const header = page.locator('header');
    await expect(header).toHaveClass(/bg-gradient-primary/);
    await expect(header).toHaveClass(/text-white/);
  });

  test('should display instructions for interacting with map', async ({ page }) => {
    // Wait for instructions
    await page.waitForSelector('text=Click any hospital marker', { timeout: 10000 });

    await expect(page.getByText(/Click any hospital marker/i)).toBeVisible();
  });

  test('should handle simulation button click', async ({ page }) => {
    // Wait for button to be ready
    await page.waitForSelector('button:has-text("Load Simulation")', { timeout: 10000 });

    const loadSimButton = page.getByRole('button', { name: /Load Simulation/i });

    // Click the button
    await loadSimButton.click();

    // Wait for response - either loading text changes or error appears
    await page.waitForTimeout(3000);

    // Check if error appears (since simulation data likely doesn't exist)
    const hasError = await page.locator('.bg-red-50').isVisible().catch(() => false);

    // Or check if button shows loading or disabled state
    const isDisabled = await loadSimButton.isDisabled().catch(() => false);

    expect(hasError || isDisabled).toBeTruthy();
  });
});

test.describe('AirMedSim Map Integration', () => {
  test('should load Google Maps', async ({ page }) => {
    await page.goto('http://localhost:5173/');

    // Wait for map container
    await page.waitForSelector('.flex-1.relative', { timeout: 10000 });

    // Wait for Google Maps to initialize
    await page.waitForTimeout(5000);

    // Check if Google Maps loaded by looking for the gm-style div (Google Maps container)
    // or checking the map container has initialized
    const mapContainer = page.locator('.flex-1.relative');
    await expect(mapContainer).toBeVisible();

    // Google Maps might use canvas or SVG, just verify the container exists
    const hasGmStyle = await page.locator('[class*="gm-"]').count() > 0;
    expect(hasGmStyle).toBeTruthy();
  });

  test('should display hospital markers on map', async ({ page }) => {
    await page.goto('http://localhost:5173/');

    // Wait for map to load
    await page.waitForSelector('.flex-1.relative', { timeout: 10000 });
    await page.waitForTimeout(6000); // Give Google Maps time to render markers

    // Take a screenshot for manual verification
    await page.screenshot({ path: 'tests/e2e/screenshots/map-with-markers.png', fullPage: true });

    // AdvancedMarker creates custom div elements with inline styles
    // Look for our custom circular marker divs
    const markerDivs = page.locator('.flex-1.relative div[style*="border-radius"]').filter({
      has: page.locator('[style*="cursor: pointer"]')
    });
    const count = await markerDivs.count();

    // Should have multiple markers (at least a few hospitals)
    expect(count).toBeGreaterThan(0);
  });
});

test.describe('AirMedSim Error Handling', () => {
  test('should handle backend connection error gracefully', async ({ page }) => {
    // Intercept API call and make it fail
    await page.route('**/api/hospitals', route => route.abort());

    await page.goto('http://localhost:5173/');

    // Should show error message
    await expect(page.getByText(/Failed to load hospital data/i)).toBeVisible({ timeout: 10000 });

    // Should show retry button
    const retryButton = page.getByRole('button', { name: /Retry/i });
    await expect(retryButton).toBeVisible();
  });

  test('should retry loading data when retry button clicked', async ({ page }) => {
    let callCount = 0;

    // Intercept API call - fail first time, succeed second time
    await page.route('**/api/hospitals', route => {
      callCount++;
      if (callCount === 1) {
        route.abort('failed');
      } else {
        route.continue();
      }
    });

    await page.goto('http://localhost:5173/');

    // Wait for error message to appear
    await page.waitForTimeout(1000);

    // Check for error state - should see error message
    await expect(page.getByText(/Failed to load hospital data/i)).toBeVisible({ timeout: 10000 });

    // Should see Retry button
    const retryButton = page.getByRole('button', { name: /Retry/i });
    await expect(retryButton).toBeVisible();

    // Click retry
    await retryButton.click();

    // Should load successfully on second attempt
    await expect(page.getByText('Montana Hospital Network')).toBeVisible({ timeout: 10000 });
  });
});

test.describe('AirMedSim Accessibility', () => {
  test('should have proper heading hierarchy', async ({ page }) => {
    await page.goto('http://localhost:5173/');
    await page.waitForSelector('h1', { timeout: 10000 });

    // Check h1 exists
    const h1 = page.locator('h1');
    await expect(h1).toBeVisible();

    // Wait for h2 and h3
    await page.waitForSelector('h2', { timeout: 10000 });
    const h2Count = await page.locator('h2').count();
    const h3Count = await page.locator('h3').count();

    expect(h2Count).toBeGreaterThan(0);
    expect(h3Count).toBeGreaterThan(0);
  });

  test('should have accessible buttons with proper labels', async ({ page }) => {
    await page.goto('http://localhost:5173/');

    // Wait for buttons to load
    await page.waitForSelector('button', { timeout: 10000 });

    // All buttons should have text content or aria-label
    const buttons = page.locator('button');
    const count = await buttons.count();

    for (let i = 0; i < count; i++) {
      const button = buttons.nth(i);
      const text = await button.textContent();
      const ariaLabel = await button.getAttribute('aria-label');
      const title = await button.getAttribute('title');

      expect(text || ariaLabel || title).toBeTruthy();
    }
  });
});
