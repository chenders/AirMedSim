/**
 * E2E tests for Montana hospital map visualization
 */

import { test, expect } from '@playwright/test';

// Mock hospital data
const mockHospitals = {
  hospitals: [
    {
      id: '270003',
      name: 'ST PETERS HEALTH',
      latitude: 46.5927,
      longitude: -111.99668,
      city: 'HELENA',
      type: 'Acute Care Hospitals',
      total_beds: 99,
      has_emergency: true,
      rating: 4.0
    },
    {
      id: '270006',
      name: 'BILLINGS CLINIC',
      latitude: 45.7833,
      longitude: -108.5137,
      city: 'BILLINGS',
      type: 'Acute Care Hospitals',
      total_beds: 272,
      has_emergency: true,
      rating: 5.0
    },
    {
      id: '271301',
      name: 'LIVINGSTON HEALTHCARE',
      latitude: 45.6586,
      longitude: -110.5606,
      city: 'LIVINGSTON',
      type: 'Critical Access Hospitals',
      total_beds: 25,
      has_emergency: true,
      rating: null
    }
  ],
  count: 3
};

test.describe('Hospital Map Visualization', () => {

  test.beforeEach(async ({ page }) => {
    // Mock the API response for all tests
    await page.route('**/api/hospitals*', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockHospitals)
      });
    });

    // Navigate to the application
    await page.goto('/');

    // Wait a moment for React to initialize
    await page.waitForTimeout(100);
  });

  test('should load the application with header', async ({ page }) => {
    // Check for main heading (includes emoji)
    await expect(page.getByRole('heading', { level: 1 })).toContainText('AirMedSim');

    // Check for subtitle
    await expect(page.getByText(/Interactive visualization/i)).toBeVisible();
  });

  test('should display loading state initially then content', async ({ page }) => {
    // The loading state may flash by quickly, so we check that content eventually loads
    await page.waitForSelector('.info-panel', { timeout: 5000 });

    // Verify we have the Montana Hospital Network heading
    await expect(page.getByRole('heading', { name: 'Montana Hospital Network' })).toBeVisible();
  });

  test('should load and display hospital statistics', async ({ page }) => {
    // Wait for hospitals to load
    await page.waitForSelector('.stats', { timeout: 5000 });

    // Check for stats panel
    await expect(page.locator('.info-panel')).toBeVisible();

    // Check for hospital count (should be 3 from mock data)
    const totalHospitals = await page.locator('.stat-value').first().textContent();
    expect(totalHospitals).toBe('3');

    // Verify stat labels exist
    await expect(page.getByText('Total Hospitals')).toBeVisible();
    await expect(page.getByText('Acute Care')).toBeVisible();
    await expect(page.getByText('Critical Access')).toBeVisible();
    await expect(page.getByText('Total Beds')).toBeVisible();
  });

  test('should display correct hospital type counts', async ({ page }) => {
    // Wait for stats to load
    await page.waitForSelector('.stats', { timeout: 5000 });

    // Get all stat values
    const statValues = await page.locator('.stat-value').allTextContents();

    expect(statValues[0]).toBe('3');  // Total hospitals
    expect(statValues[1]).toBe('2');  // Acute Care
    expect(statValues[2]).toBe('1');  // Critical Access
    expect(statValues[3]).toBe('396'); // Total Beds (99 + 272 + 25)
  });

  test('should display the map container', async ({ page }) => {
    // Wait for map container
    await page.waitForSelector('.map-container', { timeout: 5000 });

    // Verify map container is visible
    await expect(page.locator('.map-container')).toBeVisible();
  });

  test('should show legend with hospital types', async ({ page }) => {
    // Wait for legend to appear
    await page.waitForSelector('.legend', { timeout: 5000 });

    // Check legend items
    await expect(page.getByText('Hospital Types')).toBeVisible();
    await expect(page.getByText(/Acute Care.*Regional Centers/i)).toBeVisible();
    await expect(page.getByText(/Critical Access.*Rural/i)).toBeVisible();
    await expect(page.getByText(/Veterans Administration/i)).toBeVisible();
  });

  test('should display instructions', async ({ page }) => {
    // Wait for instructions
    await page.waitForSelector('.instructions', { timeout: 5000 });

    // Verify instructions are present
    await expect(page.getByText(/Click any hospital marker/i)).toBeVisible();
  });

  test('should handle backend connection error gracefully', async ({ page }) => {
    // Override the mock to simulate error
    await page.route('**/api/hospitals', route => {
      route.abort('failed');
    });

    // Reload page
    await page.reload();

    // Wait for error to appear
    await page.waitForSelector('.error', { timeout: 5000 });

    // Should show error message
    await expect(page.getByText(/Failed to load hospital data/i)).toBeVisible();

    // Should show retry button
    await expect(page.getByRole('button', { name: /Retry/i })).toBeVisible();
  });

  test('should have responsive layout', async ({ page }) => {
    // Wait for content to load
    await page.waitForSelector('.app-content', { timeout: 5000 });

    // Check that main content areas are visible
    await page.waitForSelector('.map-container', { timeout: 5000 });
    await expect(page.locator('.map-container')).toBeVisible();
    await expect(page.locator('.info-panel')).toBeVisible();

    // Check header is visible
    await expect(page.locator('.app-header')).toBeVisible();
  });

  test('should load without console errors', async ({ page }) => {
    const consoleErrors: string[] = [];

    page.on('console', msg => {
      if (msg.type() === 'error') {
        // Filter out expected Google Maps errors
        const text = msg.text();
        if (!text.includes('Google Maps') && !text.includes('googleapis')) {
          consoleErrors.push(text);
        }
      }
    });

    // Wait for page to fully load
    await page.waitForSelector('.app-content', { timeout: 5000 });
    await page.waitForTimeout(2000); // Give time for any delayed errors

    // Check for unexpected console errors
    expect(consoleErrors).toHaveLength(0);
  });

  test('should display app correctly on mobile viewport', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    // Wait for content
    await page.waitForSelector('.app-content', { timeout: 5000 });

    // Verify main elements are still visible
    await expect(page.locator('.app-header')).toBeVisible();
    await expect(page.locator('.info-panel')).toBeVisible();
  });
});
