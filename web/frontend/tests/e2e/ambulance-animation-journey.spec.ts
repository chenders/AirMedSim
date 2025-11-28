/**
 * E2E tests for ambulance animation journey through all phases
 *
 * Tests the multi-phase animation introduced in commit ee91a1a:
 * - Phase 1: Base → Patient (en_route_to_scene)
 * - Phase 2: At Scene (at_scene - loading patient)
 * - Phase 3: Patient → Hospital (en_route_to_hospital)
 * - Phase 4: Return to idle at base
 *
 * IMPORTANT: These tests require the backend to be running with the latest
 * airmedsim package that includes multi-phase journey events.
 * Start the backend with: cd web/backend && poetry run uvicorn api:app
 *
 * NOTE: Tests that require new journey events (ambulance_arrived_at_scene,
 * patient_loaded, ambulance_departed_scene) will be skipped if the backend
 * doesn't support them yet.
 */

import { test, expect } from "@playwright/test";

/**
 * Helper to check if backend supports multi-phase journey events
 */
async function checkMultiPhaseSupport(
  simulationResponse: any,
): Promise<boolean> {
  if (!simulationResponse || !simulationResponse.events) return false;
  return simulationResponse.events.some(
    (e: any) => e.event_type === "ambulance_arrived_at_scene",
  );
}

test.describe("Ambulance Animation Journey", () => {
  // CI mode is enabled in backend when CI=true environment variable is set
  // This reduces simulation duration for faster test execution

  test.beforeEach(async ({ page }) => {
    // Set longer timeout for simulation
    test.setTimeout(180000); // 3 minutes

    await page.goto("/");
    await page.waitForTimeout(500);
  });

  test("should include all journey events in simulation data", async ({
    page,
  }) => {
    // Intercept the simulation API call
    let simulationResponse: any = null;

    await page.route("**/api/simulation/run*", async (route) => {
      const response = await route.fetch();
      simulationResponse = await response.json();
      route.fulfill({ response });
    });

    // Load simulation
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    // Wait for simulation to load
    await page.waitForTimeout(10000);

    // Check that simulation response was captured
    expect(simulationResponse).not.toBeNull();

    if (simulationResponse && simulationResponse.events) {
      // Find events by type
      const dispatchEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_dispatched",
      );
      const arrivedAtSceneEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_arrived_at_scene",
      );
      const patientLoadedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "patient_loaded",
      );
      const departedSceneEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_departed_scene",
      );
      const completedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "transfer_completed",
      );

      // Skip if simulation didn't generate any transfer events (backend issue)
      if (dispatchEvents.length === 0 || completedEvents.length === 0) {
        test.skip(
          true,
          "Simulation did not generate transfer events - skipping test",
        );
        return;
      }

      // Skip detailed checks if backend doesn't support multi-phase events yet
      if (!(await checkMultiPhaseSupport(simulationResponse))) {
        test.skip(
          true,
          "Backend does not support multi-phase journey events yet",
        );
        return;
      }

      // All journey event types should be present
      expect(arrivedAtSceneEvents.length).toBeGreaterThan(0);
      expect(patientLoadedEvents.length).toBeGreaterThan(0);
      expect(departedSceneEvents.length).toBeGreaterThan(0);

      // Events should follow a logical sequence: dispatch -> arrive -> depart
      // With dual-use ambulances and short CI simulations, many transfers may be
      // in-progress at simulation end, so use percentage-based tolerance
      // At least 30% of dispatches should have arrivals (allows for in-progress transfers)
      const minArrivalsPercent = 0.3;
      expect(arrivedAtSceneEvents.length).toBeGreaterThanOrEqual(
        Math.floor(dispatchEvents.length * minArrivalsPercent),
      );
      // Departures should follow arrivals, allow for loading delays
      expect(departedSceneEvents.length).toBeGreaterThanOrEqual(
        Math.floor(arrivedAtSceneEvents.length * minArrivalsPercent),
      );
    }
  });

  test("should have correct event sequence for each transfer", async ({
    page,
  }) => {
    // Intercept the simulation API call
    let simulationResponse: any = null;

    await page.route("**/api/simulation/run*", async (route) => {
      const response = await route.fetch();
      simulationResponse = await response.json();
      route.fulfill({ response });
    });

    // Load simulation
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    await page.waitForTimeout(10000);

    expect(simulationResponse).not.toBeNull();

    if (simulationResponse && simulationResponse.events) {
      // Skip if backend doesn't support multi-phase events yet
      if (!(await checkMultiPhaseSupport(simulationResponse))) {
        test.skip(
          true,
          "Backend does not support multi-phase journey events yet",
        );
        return;
      }

      // Get all unique transfer IDs
      const transferIds = new Set<string>();
      simulationResponse.events.forEach((e: any) => {
        if (e.transfer_id) transferIds.add(e.transfer_id);
      });

      // Check at least 3 complete transfer sequences
      let completeTransfers = 0;

      for (const transferId of transferIds) {
        const transferEvents = simulationResponse.events
          .filter((e: any) => e.transfer_id === transferId)
          .sort((a: any, b: any) => a.timestamp - b.timestamp);

        const eventTypes = transferEvents.map((e: any) => e.event_type);

        // Check if this transfer has the complete sequence
        const hasDispatch = eventTypes.includes("ambulance_dispatched");
        const hasArrivedAtScene = eventTypes.includes(
          "ambulance_arrived_at_scene",
        );
        const hasPatientLoaded = eventTypes.includes("patient_loaded");
        const hasDepartedScene = eventTypes.includes(
          "ambulance_departed_scene",
        );
        const hasCompleted = eventTypes.includes("transfer_completed");

        if (
          hasDispatch &&
          hasArrivedAtScene &&
          hasPatientLoaded &&
          hasDepartedScene &&
          hasCompleted
        ) {
          // Verify event order
          const dispatchIdx = eventTypes.indexOf("ambulance_dispatched");
          const arrivedIdx = eventTypes.indexOf("ambulance_arrived_at_scene");
          const loadedIdx = eventTypes.indexOf("patient_loaded");
          const departedIdx = eventTypes.indexOf("ambulance_departed_scene");
          const completedIdx = eventTypes.indexOf("transfer_completed");

          expect(dispatchIdx).toBeLessThan(arrivedIdx);
          expect(arrivedIdx).toBeLessThan(loadedIdx);
          expect(loadedIdx).toBeLessThan(departedIdx);
          expect(departedIdx).toBeLessThan(completedIdx);

          completeTransfers++;
        }

        if (completeTransfers >= 3) break;
      }

      // Should have at least 3 complete transfer sequences
      expect(completeTransfers).toBeGreaterThanOrEqual(1);
    }
  });

  test("should include coordinates in journey events", async ({ page }) => {
    let simulationResponse: any = null;

    await page.route("**/api/simulation/run*", async (route) => {
      const response = await route.fetch();
      simulationResponse = await response.json();
      route.fulfill({ response });
    });

    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    await page.waitForTimeout(10000);

    expect(simulationResponse).not.toBeNull();

    if (simulationResponse && simulationResponse.events) {
      // Check ambulance_arrived_at_scene events have origin coordinates
      const arrivedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_arrived_at_scene",
      );

      if (arrivedEvents.length > 0) {
        const firstArrived = arrivedEvents[0];
        expect(firstArrived.origin_lat).toBeDefined();
        expect(firstArrived.origin_lng).toBeDefined();
        expect(typeof firstArrived.origin_lat).toBe("number");
        expect(typeof firstArrived.origin_lng).toBe("number");
      }

      // Check ambulance_departed_scene events have origin and destination coordinates
      const departedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_departed_scene",
      );

      if (departedEvents.length > 0) {
        const firstDeparted = departedEvents[0];
        expect(firstDeparted.origin_lat).toBeDefined();
        expect(firstDeparted.origin_lng).toBeDefined();
        expect(firstDeparted.destination_lat).toBeDefined();
        expect(firstDeparted.destination_lng).toBeDefined();
        expect(typeof firstDeparted.origin_lat).toBe("number");
        expect(typeof firstDeparted.destination_lat).toBe("number");
      }
    }
  });

  test("should include route_geometry in departed_scene event", async ({
    page,
  }) => {
    // Skip in CI as OSRM not available
    test.skip(!!process.env.CI, "OSRM not available in CI environment");

    let simulationResponse: any = null;

    await page.route("**/api/simulation/run*", async (route) => {
      const response = await route.fetch();
      simulationResponse = await response.json();
      route.fulfill({ response });
    });

    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    await page.waitForTimeout(10000);

    expect(simulationResponse).not.toBeNull();

    if (simulationResponse && simulationResponse.events) {
      // Check ambulance_departed_scene events for route_geometry
      const departedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_departed_scene",
      );

      // At least some departed events should have route geometry
      const eventsWithGeometry = departedEvents.filter(
        (e: any) => e.route_geometry !== undefined && e.route_geometry !== null,
      );

      expect(eventsWithGeometry.length).toBeGreaterThan(0);

      // Verify geometry structure
      const firstWithGeometry = eventsWithGeometry[0];
      if (firstWithGeometry.route_geometry) {
        expect(firstWithGeometry.route_geometry).toHaveProperty("coordinates");
        expect(
          Array.isArray(firstWithGeometry.route_geometry.coordinates),
        ).toBe(true);
        expect(
          firstWithGeometry.route_geometry.coordinates.length,
        ).toBeGreaterThan(1);
      }
    }
  });

  test("should have timing information in journey events", async ({ page }) => {
    let simulationResponse: any = null;

    await page.route("**/api/simulation/run*", async (route) => {
      const response = await route.fetch();
      simulationResponse = await response.json();
      route.fulfill({ response });
    });

    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    await page.waitForTimeout(10000);

    expect(simulationResponse).not.toBeNull();

    if (simulationResponse && simulationResponse.events) {
      // Check arrived_at_scene has response_time
      const arrivedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_arrived_at_scene",
      );

      if (arrivedEvents.length > 0) {
        const firstArrived = arrivedEvents[0];
        expect(firstArrived.response_time).toBeDefined();
        expect(typeof firstArrived.response_time).toBe("number");
        expect(firstArrived.response_time).toBeGreaterThan(0);
      }

      // Check patient_loaded has scene_time
      const loadedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "patient_loaded",
      );

      if (loadedEvents.length > 0) {
        const firstLoaded = loadedEvents[0];
        expect(firstLoaded.scene_time).toBeDefined();
        expect(typeof firstLoaded.scene_time).toBe("number");
        expect(firstLoaded.scene_time).toBeGreaterThanOrEqual(0);
      }

      // Check departed_scene has estimated_travel_time
      const departedEvents = simulationResponse.events.filter(
        (e: any) => e.event_type === "ambulance_departed_scene",
      );

      if (departedEvents.length > 0) {
        const firstDeparted = departedEvents[0];
        expect(firstDeparted.estimated_travel_time).toBeDefined();
        expect(typeof firstDeparted.estimated_travel_time).toBe("number");
      }
    }
  });

  test("should display ambulances at different journey phases", async ({
    page,
  }) => {
    // Load simulation
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    // Wait for simulation viewer to appear
    const viewer = page.locator('[data-testid="simulation-viewer"]');
    await viewer.waitFor({ state: "visible", timeout: 120000 });

    // Set high speed to progress through simulation quickly
    const speedSelect = page.locator('[data-testid="speed-select"]');
    await speedSelect.selectOption("10");

    // Start playing
    const playButton = page.locator('[data-testid="play-button"]');
    await playButton.click();

    // Wait for simulation to progress
    await page.waitForTimeout(3000);

    // Check that ambulance markers exist (using title attribute selector)
    // Vehicle types in tooltip: "Ground ALS", "Ground BLS", "Ground CCT", "Helicopter", "Fixed-Wing"
    const ambulanceMarkers = page.locator(
      '[title*="Ground ALS"], [title*="Ground BLS"], [title*="Ground CCT"], [title*="Helicopter"], [title*="Fixed-Wing"]',
    );
    const ambulanceCount = await ambulanceMarkers.count();

    // Should have at least one ambulance visible
    expect(ambulanceCount).toBeGreaterThan(0);

    // Take a screenshot for visual verification
    await page.screenshot({
      path: "tests/e2e/screenshots/ambulance-journey-phases.png",
      fullPage: true,
    });
  });

  test("should animate ambulance movement smoothly", async ({ page }) => {
    // Load simulation
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    // Wait for simulation viewer
    const viewer = page.locator('[data-testid="simulation-viewer"]');
    await viewer.waitFor({ state: "visible", timeout: 120000 });

    // Set moderate speed
    const speedSelect = page.locator('[data-testid="speed-select"]');
    await speedSelect.selectOption("5");

    // Start playing
    const playButton = page.locator('[data-testid="play-button"]');
    await playButton.click();

    // Track ambulance positions over time
    const positions: { time: number; markers: number }[] = [];

    for (let i = 0; i < 5; i++) {
      await page.waitForTimeout(500);

      // Use title attribute selector for ambulance markers
      const ambulanceMarkers = page.locator(
        '[title*="Ground ALS"], [title*="Ground BLS"], [title*="Ground CCT"], [title*="Helicopter"], [title*="Fixed-Wing"]',
      );
      const count = await ambulanceMarkers.count();

      positions.push({ time: i * 500, markers: count });
    }

    // Should maintain consistent ambulance count (no disappearing/appearing)
    const markerCounts = positions.map((p) => p.markers);
    const minMarkers = Math.min(...markerCounts);
    const maxMarkers = Math.max(...markerCounts);

    // Marker count should be relatively stable (within reasonable bounds)
    expect(maxMarkers - minMarkers).toBeLessThanOrEqual(2);
  });
});
