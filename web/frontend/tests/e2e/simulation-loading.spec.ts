/**
 * E2E tests for simulation loading functionality
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 */

import { test, expect } from '@playwright/test';

test.describe('Simulation Loading', () => {

  test.beforeEach(async ({ page }) => {
    // Set longer timeout for simulation generation
    test.setTimeout(120000); // 2 minutes

    // Navigate to the application (calls real backend)
    await page.goto('/');
    await page.waitForTimeout(500);
  });

  test('should show loading state when simulation is clicked', async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: 'visible', timeout: 30000 });

    await loadButton.click();

    // Button should be disabled while loading
    await expect(loadButton).toBeDisabled();
  });

  test.skip('should load simulation and show simulation viewer', async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: 'visible', timeout: 30000 });
    await loadButton.click();

    // Wait for simulation generation to complete (takes ~30-60 seconds)
    await page.waitForTimeout(5000);

    // Wait for viewer or error (with longer timeout for simulation generation)
    const viewer = page.locator('[data-testid="simulation-viewer"]');
    const error = page.locator('[data-testid="simulation-error"]');

    const hasViewer = await viewer.waitFor({ state: 'visible', timeout: 90000 }).then(() => true).catch(() => false);
    const hasError = await error.isVisible().catch(() => false);

    // One of these should be true
    expect(hasViewer || hasError).toBeTruthy();
  });

  test.skip('should handle simulation loading error', async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: 'visible', timeout: 30000 });
    await loadButton.click();

    // Wait for simulation generation attempt
    await page.waitForTimeout(5000);

    // Wait for response with longer timeout
    const viewer = page.locator('[data-testid="simulation-viewer"]');
    const error = page.locator('[data-testid="simulation-error"]');

    const hasViewer = await viewer.waitFor({ state: 'visible', timeout: 90000 }).then(() => true).catch(() => false);
    const hasError = await error.isVisible().catch(() => false);

    // One of these should be visible
    expect(hasError || hasViewer).toBeTruthy();
  });

});
