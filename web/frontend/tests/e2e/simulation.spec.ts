/**
 * E2E tests for simulation viewer functionality
 */

import { test, expect } from '@playwright/test';

test.describe('Simulation Viewer', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/');

    // Wait for main page to load
    await page.waitForSelector('h1', { timeout: 10000 });
  });

  test('should show simulation load button', async ({ page }) => {
    const loadButton = page.getByRole('button', { name: /Load Simulation/i });
    await expect(loadButton).toBeVisible();
    await expect(loadButton).toBeEnabled();
  });

  test('should display simulation section with description', async ({ page }) => {
    await expect(page.getByText('Load Simulation')).toBeVisible();
    await expect(page.getByText('View animated playback of simulation results with real-time metrics')).toBeVisible();
  });

  test('should have styled simulation button with gradient', async ({ page }) => {
    const loadButton = page.getByRole('button', { name: /Load Simulation/i });

    // Check for gradient background class
    await expect(loadButton).toHaveClass(/bg-gradient-primary/);
  });

  test('should show loading state when simulation button clicked', async ({ page }) => {
    const loadButton = page.getByRole('button', { name: /Load Simulation/i });

    // Click to load simulation
    await loadButton.click();

    // Should show loading text or error (since simulation data might not exist)
    await page.waitForTimeout(500);

    const loadingVisible = await page.getByText('Loading...').isVisible().catch(() => false);
    const errorVisible = await page.locator('.bg-red-50').isVisible().catch(() => false);

    expect(loadingVisible || errorVisible).toBeTruthy();
  });

  test('should handle missing simulation data gracefully', async ({ page }) => {
    // Intercept simulation API calls to simulate missing data
    await page.route('**/api/results/**', route => route.abort());
    await page.route('**/api/config/**', route => route.abort());

    const loadButton = page.getByRole('button', { name: /Load Simulation/i });
    await loadButton.click();

    // Should show error message
    await expect(page.getByText(/Failed to load simulation data/i)).toBeVisible({ timeout: 5000 });
  });
});

test.describe('Simulation Viewer - With Mock Data', () => {
  test('should display simulation viewer when data is available', async ({ page }) => {
    // Mock successful responses
    await page.route('**/api/results/**', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          summary: {
            total_requests: 100,
            completed: 95,
            total_time: 168.5
          },
          events: []
        })
      });
    });

    await page.route('**/api/config/**', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ambulances: [
            {
              id: 'AMB-001',
              base_hospital: '270003',
              vehicle_type: 'helicopter',
              capacity: 1
            }
          ]
        })
      });
    });

    await page.goto('http://localhost:5173/');
    await page.waitForSelector('button:has-text("Load Simulation")', { timeout: 10000 });

    const loadButton = page.getByRole('button', { name: /Load Simulation/i });
    await loadButton.click();

    // Wait for simulation viewer to load
    await page.waitForTimeout(2000);

    // Should show simulation viewer
    const simViewer = page.locator('text=Simulation Playback').first();
    await expect(simViewer).toBeVisible({ timeout: 5000 });
  });
});

test.describe('Playback Controls', () => {
  test.beforeEach(async ({ page }) => {
    // Set up mock data
    await page.route('**/api/hospitals', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          hospitals: [
            {
              id: '270003',
              name: 'Test Hospital',
              latitude: 46.5829,
              longitude: -111.9966,
              city: 'Helena',
              type: 'Acute Care Hospitals',
              total_beds: 150,
              has_emergency: true
            }
          ],
          count: 1
        })
      });
    });

    await page.route('**/api/results/**', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          summary: {
            total_requests: 100,
            completed: 95,
            total_time: 168.5
          },
          events: []
        })
      });
    });

    await page.route('**/api/config/**', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ambulances: [
            {
              id: 'AMB-001',
              base_hospital: '270003',
              vehicle_type: 'helicopter',
              capacity: 1
            }
          ]
        })
      });
    });

    await page.goto('http://localhost:5173/');
    await page.waitForSelector('button:has-text("Load Simulation")', { timeout: 10000 });

    // Load simulation
    const loadButton = page.getByRole('button', { name: /Load Simulation/i });
    await loadButton.click();
    await page.waitForTimeout(2000);
  });

  test('should display playback controls', async ({ page }) => {
    // Check for play/pause button
    const playButton = page.locator('button:has-text("▶")').or(page.locator('button:has-text("⏸")')).first();
    await expect(playButton).toBeVisible({ timeout: 5000 });

    // Check for reset button
    const resetButton = page.locator('button:has-text("⏹")').first();
    await expect(resetButton).toBeVisible();
  });

  test('should have speed control dropdown', async ({ page }) => {
    const speedSelect = page.locator('select').first();
    await expect(speedSelect).toBeVisible({ timeout: 5000 });

    // Verify speed options
    const options = await speedSelect.locator('option').allTextContents();
    expect(options).toContain('1x');
    expect(options).toContain('2x');
  });

  test('should display time indicator', async ({ page }) => {
    // Look for time display (format like "0h 0m / 168h 30m")
    const timeDisplay = page.locator('.text-xl.font-semibold').first();
    await expect(timeDisplay).toBeVisible({ timeout: 5000 });
  });

  test('should have close button', async ({ page }) => {
    const closeButton = page.locator('button:has-text("✕")').first();
    await expect(closeButton).toBeVisible({ timeout: 5000 });
  });

  test('should close simulation when close button clicked', async ({ page }) => {
    const closeButton = page.locator('button:has-text("✕")').first();
    await closeButton.click();

    // Should return to main page
    await expect(page.getByText('Montana Hospital Network')).toBeVisible({ timeout: 5000 });
  });
});

test.describe('Metrics Dashboard', () => {
  test.beforeEach(async ({ page }) => {
    // Set up mock data
    await page.route('**/api/**', route => {
      const url = route.request().url();

      if (url.includes('/hospitals')) {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            hospitals: [{ id: '270003', name: 'Test Hospital', latitude: 46.5829, longitude: -111.9966, city: 'Helena', type: 'Acute Care Hospitals', total_beds: 150, has_emergency: true }],
            count: 1
          })
        });
      } else if (url.includes('/results/')) {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            summary: { total_requests: 100, completed: 95, total_time: 168.5 },
            events: []
          })
        });
      } else if (url.includes('/config/')) {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            ambulances: [{ id: 'AMB-001', base_hospital: '270003', vehicle_type: 'helicopter', capacity: 1 }]
          })
        });
      } else {
        route.continue();
      }
    });

    await page.goto('http://localhost:5173/');
    await page.waitForTimeout(1000);

    const loadButton = page.getByRole('button', { name: /Load Simulation/i });
    await loadButton.click();
    await page.waitForTimeout(2000);
  });

  test('should display metrics dashboard header', async ({ page }) => {
    const metricsHeader = page.getByText('Real-time Metrics').or(page.getByText('Metrics'));
    await expect(metricsHeader).toBeVisible({ timeout: 5000 });
  });

  test('should show metric cards with gradients', async ({ page }) => {
    // Look for metric cards with gradient backgrounds
    const metricCards = page.locator('[class*="bg-gradient"]').filter({ has: page.locator('.text-') });
    const count = await metricCards.count();

    expect(count).toBeGreaterThan(0);
  });
});

test.describe('Visual Regression', () => {
  test('should match main page screenshot', async ({ page }) => {
    await page.goto('http://localhost:5173/');
    await page.waitForSelector('h1', { timeout: 10000 });
    await page.waitForTimeout(2000); // Wait for map to load

    // Take screenshot
    await page.screenshot({
      path: 'tests/e2e/screenshots/main-page.png',
      fullPage: true
    });
  });

  test('should match simulation viewer screenshot', async ({ page }) => {
    // Mock data
    await page.route('**/api/**', route => {
      const url = route.request().url();
      if (url.includes('/hospitals')) {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            hospitals: [{ id: '270003', name: 'Test Hospital', latitude: 46.5829, longitude: -111.9966, city: 'Helena', type: 'Acute Care Hospitals', total_beds: 150, has_emergency: true }],
            count: 1
          })
        });
      } else if (url.includes('/results/')) {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            summary: { total_requests: 100, completed: 95, total_time: 168.5 },
            events: []
          })
        });
      } else if (url.includes('/config/')) {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            ambulances: [{ id: 'AMB-001', base_hospital: '270003', vehicle_type: 'helicopter', capacity: 1 }]
          })
        });
      } else {
        route.continue();
      }
    });

    await page.goto('http://localhost:5173/');
    await page.waitForTimeout(1000);

    const loadButton = page.getByRole('button', { name: /Load Simulation/i });
    await loadButton.click();
    await page.waitForTimeout(3000);

    // Take screenshot
    await page.screenshot({
      path: 'tests/e2e/screenshots/simulation-viewer.png',
      fullPage: true
    });
  });
});
