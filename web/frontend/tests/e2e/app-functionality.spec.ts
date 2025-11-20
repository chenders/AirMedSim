/**
 * Comprehensive E2E tests for AirMedSim app functionality
 */

import { test, expect } from '@playwright/test';

// Mock data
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

const mockSimulationResults = {
  config: {
    duration_hours: 168,
    num_hospitals: 3,
    num_ambulances: 2,
    dispatch_strategy: 'closest_available'
  },
  summary: {
    total_requests: 50,
    completed: 48,
    avg_wait_time: 15.5,
    avg_transport_time: 45.2
  },
  events: [
    {
      timestamp: 0.5,
      event_type: 'ambulance_dispatched',
      transfer_id: 'T001',
      ambulance_id: 'AMB001',
      patient_id: 'P001',
      origin: '270003',
      destination: '270006',
      priority: 'URGENT'
    },
    {
      timestamp: 1.2,
      event_type: 'transfer_completed',
      transfer_id: 'T001',
      ambulance_id: 'AMB001',
      wait_time: 0.7,
      transport_distance_km: 150,
      total_time: 1.2
    }
  ]
};

const mockSimulationConfig = {
  simulation: {
    duration_hours: 168,
    warm_up_hours: 24,
    replications: 1,
    random_seed: 42
  },
  hospitals: [
    {
      id: '270003',
      name: 'ST PETERS HEALTH',
      lat: 46.5927,
      lon: -111.99668,
      total_beds: 99,
      available_beds: 20,
      type: 'Acute Care Hospitals'
    }
  ],
  ambulances: [
    {
      id: 'AMB001',
      transport_mode: 'HELICOPTER',
      base_lat: 46.5927,
      base_lon: -111.99668,
      speed_mph: 120
    },
    {
      id: 'AMB002',
      transport_mode: 'HELICOPTER',
      base_lat: 45.7833,
      base_lon: -108.5137,
      speed_mph: 120
    }
  ],
  transfer_origins: []
};

test.describe('AirMedSim Application', () => {

  test.beforeEach(async ({ page }) => {
    // Mock hospital API
    await page.route('**/api/hospitals*', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockHospitals)
      });
    });

    await page.goto('/');
    await page.waitForTimeout(500);
  });

  test.describe('Initial Load & Hospital Map', () => {

    test('should load and display the application', async ({ page }) => {
      // Check header
      await expect(page.locator('.app-header h1')).toContainText('AirMedSim');
      await expect(page.locator('.app-header p')).toContainText('Interactive visualization');
    });

    test('should display hospital statistics', async ({ page }) => {
      // Wait for stats to load
      await page.waitForSelector('.stats', { timeout: 10000 });

      // Check stat values
      const statValues = await page.locator('.stat-value').allTextContents();
      expect(statValues[0]).toBe('3');   // Total hospitals
      expect(statValues[1]).toBe('2');   // Acute Care
      expect(statValues[2]).toBe('1');   // Critical Access
      expect(statValues[3]).toBe('396'); // Total beds
    });

    test('should display map container', async ({ page }) => {
      await page.waitForSelector('.map-container', { timeout: 10000 });
      await expect(page.locator('.map-container')).toBeVisible();
    });

    test('should display legend and instructions', async ({ page }) => {
      await page.waitForSelector('.legend', { timeout: 10000 });

      await expect(page.getByText('Hospital Types')).toBeVisible();
      await expect(page.getByText(/Acute Care/i)).toBeVisible();
      await expect(page.getByText(/Critical Access/i)).toBeVisible();
    });

    test('should display Load Simulation button', async ({ page }) => {
      await page.waitForSelector('.simulation-section', { timeout: 10000 });

      await expect(page.getByText('Load Simulation')).toBeVisible();
      await expect(page.locator('.load-simulation-btn')).toBeVisible();
      await expect(page.locator('.load-simulation-btn')).toHaveText(/Load Simulation/);
    });

  });

  test.describe('Simulation Loading', () => {

    test('should show loading state when simulation is clicked', async ({ page }) => {
      // Mock simulation APIs with delay
      await page.route('**/api/results/montana_baseline.json', async route => {
        await page.waitForTimeout(500); // Simulate network delay
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationResults)
        });
      });

      await page.route('**/api/config?config_name=montana_simulation', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationConfig)
        });
      });

      await page.waitForSelector('.load-simulation-btn', { timeout: 10000 });
      const loadButton = page.locator('.load-simulation-btn');

      await loadButton.click();

      // Check loading state
      await expect(loadButton).toHaveText('Loading...');
      await expect(loadButton).toBeDisabled();
    });

    test('should load simulation and show simulation viewer', async ({ page }) => {
      // Mock simulation APIs
      await page.route('**/api/results/montana_baseline.json', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationResults)
        });
      });

      await page.route('**/api/config?config_name=montana_simulation', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationConfig)
        });
      });

      await page.waitForSelector('.load-simulation-btn', { timeout: 10000 });
      await page.locator('.load-simulation-btn').click();

      // Wait for simulation viewer to load
      await page.waitForSelector('.simulation-viewer', { timeout: 10000 });

      // Verify simulation viewer is displayed
      await expect(page.locator('.simulation-viewer')).toBeVisible();
      await expect(page.locator('.viewer-header')).toBeVisible();
      await expect(page.locator('.viewer-header h2')).toHaveText('Simulation Playback');
    });

    test('should handle simulation loading error', async ({ page }) => {
      // Mock API error
      await page.route('**/api/results/montana_baseline.json', route => {
        route.fulfill({
          status: 404,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'File not found' })
        });
      });

      await page.waitForSelector('.load-simulation-btn', { timeout: 10000 });
      await page.locator('.load-simulation-btn').click();

      // Wait for error message
      await page.waitForSelector('.sim-error', { timeout: 5000 });

      await expect(page.locator('.sim-error')).toBeVisible();
      await expect(page.locator('.sim-error p')).toContainText(/Failed to load simulation/i);
    });

  });

  test.describe('Simulation Viewer Components', () => {

    test.beforeEach(async ({ page }) => {
      // Mock simulation APIs for all tests in this group
      await page.route('**/api/results/montana_baseline.json', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationResults)
        });
      });

      await page.route('**/api/config?config_name=montana_simulation', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationConfig)
        });
      });

      // Load simulation
      await page.waitForSelector('.load-simulation-btn', { timeout: 10000 });
      await page.locator('.load-simulation-btn').click();
      await page.waitForSelector('.simulation-viewer', { timeout: 10000 });
    });

    test('should display playback controls', async ({ page }) => {
      await expect(page.locator('.playback-controls')).toBeVisible();

      // Check for control buttons
      await expect(page.locator('.control-btn.play-btn, .control-btn.pause-btn')).toBeVisible();
      await expect(page.locator('.control-btn.reset-btn')).toBeVisible();

      // Check for speed selector
      await expect(page.locator('.speed-select')).toBeVisible();

      // Check for timeline
      await expect(page.locator('.timeline-slider')).toBeVisible();

      // Check for time display
      await expect(page.locator('.time-display')).toBeVisible();
    });

    test('should display metrics dashboard', async ({ page }) => {
      await expect(page.locator('.metrics-dashboard')).toBeVisible();

      // Check for metric cards
      await expect(page.locator('.metric-card.active-transfers')).toBeVisible();
      await expect(page.locator('.metric-card.completed-transfers')).toBeVisible();
      await expect(page.locator('.metric-card.avg-wait')).toBeVisible();
      await expect(page.locator('.metric-card.avg-transport')).toBeVisible();

      // Check for dashboard header
      await expect(page.locator('.dashboard-header h3')).toHaveText('Simulation Metrics');
    });

    test('should display simulation summary', async ({ page }) => {
      const summary = page.locator('.simulation-summary');
      await expect(summary).toBeVisible();
      await expect(summary).toContainText('50 requests');
      await expect(summary).toContainText('48 completed');
    });

    test('should have close button', async ({ page }) => {
      await expect(page.locator('.close-button')).toBeVisible();
    });

    test('should return to map view when close is clicked', async ({ page }) => {
      await page.locator('.close-button').click();

      // Should go back to map view
      await expect(page.locator('.simulation-viewer')).not.toBeVisible();
      await expect(page.locator('.map-container')).toBeVisible();
      await expect(page.locator('.info-panel')).toBeVisible();
    });

  });

  test.describe('Playback Controls Interaction', () => {

    test.beforeEach(async ({ page }) => {
      await page.route('**/api/results/montana_baseline.json', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationResults)
        });
      });

      await page.route('**/api/config?config_name=montana_simulation', route => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(mockSimulationConfig)
        });
      });

      await page.waitForSelector('.load-simulation-btn', { timeout: 10000 });
      await page.locator('.load-simulation-btn').click();
      await page.waitForSelector('.simulation-viewer', { timeout: 10000 });
    });

    test('should toggle play/pause', async ({ page }) => {
      // Initially should show play button
      const playBtn = page.locator('.control-btn.play-btn');
      await expect(playBtn).toBeVisible();

      // Click play
      await playBtn.click();

      // Should now show pause button
      await page.waitForSelector('.control-btn.pause-btn', { timeout: 2000 });
      await expect(page.locator('.control-btn.pause-btn')).toBeVisible();
    });

    test('should change speed', async ({ page }) => {
      const speedSelect = page.locator('.speed-select');

      // Default should be 1x
      await expect(speedSelect).toHaveValue('1');

      // Change to 5x
      await speedSelect.selectOption('5');
      await expect(speedSelect).toHaveValue('5');
    });

    test('should reset simulation', async ({ page }) => {
      // Play for a bit
      await page.locator('.control-btn.play-btn').click();
      await page.waitForTimeout(500);

      // Reset
      await page.locator('.control-btn.reset-btn').click();

      // Time should be back at start
      const timeDisplay = page.locator('.current-time');
      await expect(timeDisplay).toHaveText('0h 0m');
    });

  });

  test.describe('Responsive Design', () => {

    test('should work on mobile viewport', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });

      await expect(page.locator('.app-header')).toBeVisible();
      await expect(page.locator('.info-panel')).toBeVisible();
    });

    test('should work on tablet viewport', async ({ page }) => {
      await page.setViewportSize({ width: 768, height: 1024 });

      await expect(page.locator('.app-header')).toBeVisible();
      await expect(page.locator('.map-container')).toBeVisible();
      await expect(page.locator('.info-panel')).toBeVisible();
    });

  });

});
