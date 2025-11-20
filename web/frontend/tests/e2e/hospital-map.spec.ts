/**
 * E2E tests for Montana hospital map visualization
 */

import { test, expect } from '@playwright/test';

test.describe('Hospital Map Visualization', () => {

  test.beforeEach(async ({ page }) => {
    // Navigate to the application
    await page.goto('/');
  });

  test('should load the application with header', async ({ page }) => {
    // Check for main heading
    await expect(page.getByRole('heading', { name: /AirMedSim/i })).toBeVisible();

    // Check for subtitle
    await expect(page.getByText(/Interactive visualization/i)).toBeVisible();
  });

  test('should display loading state initially', async ({ page }) => {
    // Should show loading message briefly (or already loaded)
    const loadingOrLoaded = await page.locator('text=/Loading Montana hospital network.../i, text=/Montana Hospital Network/i').first().isVisible();
    expect(loadingOrLoaded).toBeTruthy();
  });

  test('should load and display hospital statistics', async ({ page }) => {
    // Wait for hospitals to load
    await page.waitForSelector('.stats', { timeout: 10000 });

    // Check for stats panel
    await expect(page.locator('.info-panel')).toBeVisible();

    // Check for hospital count (should be 55 Montana hospitals)
    const totalHospitals = await page.locator('.stat-value').first().textContent();
    expect(parseInt(totalHospitals || '0')).toBeGreaterThan(0);

    // Verify stat labels exist
    await expect(page.getByText('Total Hospitals')).toBeVisible();
    await expect(page.getByText('Acute Care')).toBeVisible();
    await expect(page.getByText('Critical Access')).toBeVisible();
    await expect(page.getByText('Total Beds')).toBeVisible();
  });

  test('should display the map container', async ({ page }) => {
    // Wait for map container
    await page.waitForSelector('.map-container', { timeout: 10000 });

    // Verify map container is visible
    await expect(page.locator('.map-container')).toBeVisible();
  });

  test('should show legend with hospital types', async ({ page }) => {
    // Wait for legend to appear
    await page.waitForSelector('.legend', { timeout: 10000 });

    // Check legend items
    await expect(page.getByText('Hospital Types')).toBeVisible();
    await expect(page.getByText(/Acute Care.*Regional Centers/i)).toBeVisible();
    await expect(page.getByText(/Critical Access.*Rural/i)).toBeVisible();
    await expect(page.getByText(/Veterans Administration/i)).toBeVisible();
  });

  test('should display instructions', async ({ page }) => {
    // Wait for instructions
    await page.waitForSelector('.instructions', { timeout: 10000 });

    // Verify instructions are present
    await expect(page.getByText(/Click any hospital marker/i)).toBeVisible();
  });

  test('should handle backend connection error gracefully', async ({ page, context }) => {
    // Intercept API calls and simulate error
    await page.route('**/api/hospitals', route => {
      route.abort('failed');
    });

    // Reload page
    await page.reload();

    // Should show error message
    await expect(page.getByText(/Failed to load hospital data/i)).toBeVisible();

    // Should show retry button
    await expect(page.getByRole('button', { name: /Retry/i })).toBeVisible();
  });

  test('should have responsive layout', async ({ page }) => {
    // Wait for content to load
    await page.waitForSelector('.app-content', { timeout: 10000 });

    // Check that main content areas are visible
    await expect(page.locator('.map-container')).toBeVisible();
    await expect(page.locator('.info-panel')).toBeVisible();

    // Check header is visible
    await expect(page.locator('.app-header')).toBeVisible();
  });

  test('should display correct hospital type counts', async ({ page }) => {
    // Wait for stats to load
    await page.waitForSelector('.stats', { timeout: 10000 });

    // Get all stat values
    const statValues = await page.locator('.stat-value').allTextContents();

    // Verify we have 4 stats
    expect(statValues.length).toBe(4);

    // All values should be numbers greater than 0
    statValues.forEach(value => {
      expect(parseInt(value)).toBeGreaterThan(0);
    });
  });

  test('should load without console errors', async ({ page }) => {
    const errors: string[] = [];

    // Listen for console errors
    page.on('console', msg => {
      if (msg.type() === 'error') {
        errors.push(msg.text());
      }
    });

    // Wait for page to fully load
    await page.waitForSelector('.app-content', { timeout: 10000 });
    await page.waitForTimeout(2000); // Give time for any delayed errors

    // Filter out expected Google Maps errors (if any)
    const criticalErrors = errors.filter(err =>
      !err.includes('Google Maps') &&
      !err.includes('Failed to load resource') // Network errors are expected in tests
    );

    // Should have no critical errors
    expect(criticalErrors.length).toBe(0);
  });
});

test.describe('Hospital Map Interaction (with mocked data)', () => {

  test.beforeEach(async ({ page }) => {
    // Mock the API response
    await page.route('**/api/hospitals', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          hospitals: [
            {
              id: 'TEST001',
              name: 'Test Hospital',
              latitude: 46.8797,
              longitude: -110.3626,
              city: 'Test City',
              type: 'Acute Care Hospitals',
              total_beds: 100,
              has_emergency: true,
              rating: 4
            },
            {
              id: 'TEST002',
              name: 'Rural Test Hospital',
              latitude: 47.0,
              longitude: -110.5,
              city: 'Rural City',
              type: 'Critical Access Hospitals',
              total_beds: 25,
              has_emergency: true,
              rating: 3
            }
          ],
          count: 2
        })
      });
    });

    await page.goto('/');
  });

  test('should display mocked hospital data correctly', async ({ page }) => {
    // Wait for data to load
    await page.waitForSelector('.stats', { timeout: 10000 });

    // Check that we have 2 hospitals
    const totalHospitals = await page.locator('.stat-value').first().textContent();
    expect(totalHospitals).toBe('2');
  });

  test('should show correct bed count from mocked data', async ({ page }) => {
    // Wait for stats
    await page.waitForSelector('.stats', { timeout: 10000 });

    // Get total beds (should be 100 + 25 = 125)
    const bedCount = await page.locator('.stat-value').nth(3).textContent();
    expect(bedCount).toBe('125');
  });
});
