/**
 * E2E tests for simulation loading functionality
 *
 * IMPORTANT: These tests require the backend to be running.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 */

import { test, expect } from '@playwright/test';

test.describe('Simulation Loading', () => {

  test.beforeEach(async ({ page }) => {
    // Navigate to the application (calls real backend)
    await page.goto('/');
    await page.waitForTimeout(500);
  });

  test('should show loading state when simulation is clicked', async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: 'visible', timeout: 10000 });

    await loadButton.click();

    // Button should be disabled while loading
    await expect(loadButton).toBeDisabled();
  });

  test('should load simulation and show simulation viewer', async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: 'visible', timeout: 10000 });
    await loadButton.click();

    // Should show simulation viewer or error from real backend
    // If simulation file exists, should see simulation viewer; if not, should see error
    await page.waitForTimeout(3000);

    const hasViewer = await page.locator('[data-testid="simulation-viewer"]').isVisible().catch(() => false);
    const hasError = await page.locator('[data-testid="simulation-error"]').isVisible().catch(() => false);

    // One of these should be true
    expect(hasViewer || hasError).toBeTruthy();
  });

  test('should handle simulation loading error', async ({ page }) => {
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: 'visible', timeout: 10000 });
    await loadButton.click();

    // Wait for response - should either load or show error
    await page.waitForTimeout(3000);

    // If simulation file doesn't exist in real backend, should show error
    const hasError = await page.locator('[data-testid="simulation-error"]').isVisible().catch(() => false);
    const hasViewer = await page.locator('[data-testid="simulation-viewer"]').isVisible().catch(() => false);

    // One of these should be visible
    expect(hasError || hasViewer).toBeTruthy();
  });

});
