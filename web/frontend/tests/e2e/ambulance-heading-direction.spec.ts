/**
 * E2E tests for ambulance heading direction validation
 *
 * These tests verify that ambulances point in their direction of travel
 * by capturing position changes over time and comparing with the rotation transform.
 */

import { test, expect } from "@playwright/test";

/**
 * Calculate bearing (heading) between two positions in degrees
 * 0 = North, 90 = East, 180 = South, 270 = West
 */
function calculateBearing(
  from: { lat: number; lng: number },
  to: { lat: number; lng: number }
): number {
  const lat1 = (from.lat * Math.PI) / 180;
  const lat2 = (to.lat * Math.PI) / 180;
  const dLng = ((to.lng - from.lng) * Math.PI) / 180;

  const y = Math.sin(dLng) * Math.cos(lat2);
  const x =
    Math.cos(lat1) * Math.sin(lat2) -
    Math.sin(lat1) * Math.cos(lat2) * Math.cos(dLng);

  const bearing = (Math.atan2(y, x) * 180) / Math.PI;
  return (bearing + 360) % 360;
}

/**
 * Convert bearing to expected CSS rotation
 * SVG icons point right (East = 90°), so rotation = bearing - 90
 */
function bearingToRotation(bearing: number): number {
  let rotation = bearing - 90;
  // Normalize to [-180, 180] range for easier comparison
  if (rotation > 180) rotation -= 360;
  if (rotation < -180) rotation += 360;
  return rotation;
}

/**
 * Normalize angle to [-180, 180] range
 */
function normalizeAngle(angle: number): number {
  let result = angle % 360;
  if (result > 180) result -= 360;
  if (result < -180) result += 360;
  return result;
}

/**
 * Check if two angles are approximately equal (within tolerance)
 */
function anglesApproximatelyEqual(
  a: number,
  b: number,
  tolerance: number = 45
): boolean {
  const normA = normalizeAngle(a);
  const normB = normalizeAngle(b);
  let diff = Math.abs(normA - normB);
  // Handle wraparound
  if (diff > 180) diff = 360 - diff;
  return diff <= tolerance;
}

interface AmbulanceSnapshot {
  id: string;
  lat: number;
  lng: number;
  rotation: number;
  targetHeading: number;
  status: string;
  progress: number;
  pathLength: number;
  timestamp: number;
}

test.describe("Ambulance Heading Direction", () => {
  test.beforeEach(async ({ page }) => {
    test.setTimeout(180000); // 3 minutes
    await page.goto("/");
    await page.waitForTimeout(500);
  });

  test("should capture and validate ambulance heading data", async ({
    page,
  }) => {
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

    // Capture ambulance data over time
    const snapshots: AmbulanceSnapshot[][] = [];

    for (let i = 0; i < 10; i++) {
      await page.waitForTimeout(500);

      // Get all ambulance markers with data attributes
      const ambulances = await page
        .locator("[data-ambulance-id]")
        .evaluateAll((elements) =>
          elements.map((el) => ({
            id: el.getAttribute("data-ambulance-id") || "",
            lat: parseFloat(el.getAttribute("data-lat") || "0"),
            lng: parseFloat(el.getAttribute("data-lng") || "0"),
            rotation: parseFloat(el.getAttribute("data-rotation") || "0"),
            targetHeading: parseFloat(
              el.getAttribute("data-target-heading") || "0"
            ),
            status: el.getAttribute("data-status") || "",
            progress: parseFloat(el.getAttribute("data-progress") || "0"),
            pathLength: parseInt(el.getAttribute("data-path-length") || "0"),
            timestamp: Date.now(),
          }))
        );

      snapshots.push(ambulances);
    }

    // Log snapshot data for debugging
    console.log("Captured snapshots:", snapshots.length);

    // Find moving ambulances (status includes "en_route")
    const movingAmbulanceIds = new Set<string>();
    for (const snapshot of snapshots) {
      for (const amb of snapshot) {
        if (
          amb.status === "en_route_to_scene" ||
          amb.status === "en_route_to_hospital" ||
          amb.status === "returning"
        ) {
          movingAmbulanceIds.add(amb.id);
        }
      }
    }

    console.log("Moving ambulances found:", movingAmbulanceIds.size);

    // Validate heading direction for moving ambulances
    let validatedCount = 0;
    let invalidCount = 0;

    for (const ambId of movingAmbulanceIds) {
      // Get snapshots for this ambulance
      const ambSnapshots = snapshots
        .map((s) => s.find((a) => a.id === ambId))
        .filter((a): a is AmbulanceSnapshot => a !== undefined)
        .filter((a) => a.pathLength > 1 && a.progress > 0);

      if (ambSnapshots.length < 2) continue;

      // Calculate actual movement direction from position changes
      for (let i = 1; i < ambSnapshots.length; i++) {
        const prev = ambSnapshots[i - 1];
        const curr = ambSnapshots[i];

        // Only check if there's significant movement
        const latDiff = Math.abs(curr.lat - prev.lat);
        const lngDiff = Math.abs(curr.lng - prev.lng);
        if (latDiff < 0.0001 && lngDiff < 0.0001) continue;

        // Calculate actual bearing from position change
        const actualBearing = calculateBearing(
          { lat: prev.lat, lng: prev.lng },
          { lat: curr.lat, lng: curr.lng }
        );
        const expectedRotation = bearingToRotation(actualBearing);

        // Get the current rotation
        const currentRotation = normalizeAngle(curr.rotation);

        // Check if rotation matches movement direction
        const isValid = anglesApproximatelyEqual(
          currentRotation,
          expectedRotation,
          60
        ); // 60 degree tolerance for smoothing

        if (isValid) {
          validatedCount++;
        } else {
          invalidCount++;
          console.log(`Heading mismatch for ${ambId}:`);
          console.log(`  Status: ${curr.status}`);
          console.log(`  Position: (${curr.lat.toFixed(4)}, ${curr.lng.toFixed(4)})`);
          console.log(`  Actual bearing: ${actualBearing.toFixed(1)}°`);
          console.log(`  Expected rotation: ${expectedRotation.toFixed(1)}°`);
          console.log(`  Current rotation: ${currentRotation.toFixed(1)}°`);
          console.log(`  Target heading: ${curr.targetHeading.toFixed(1)}°`);
          console.log(`  Path length: ${curr.pathLength}`);
          console.log(`  Progress: ${curr.progress.toFixed(4)}`);
        }
      }
    }

    console.log(`Validation results: ${validatedCount} valid, ${invalidCount} invalid`);

    // Take a screenshot for visual verification
    await page.screenshot({
      path: "tests/e2e/screenshots/ambulance-heading-direction.png",
      fullPage: true,
    });

    // Assert that most headings are correct (allow some tolerance for edge cases)
    const totalChecks = validatedCount + invalidCount;
    if (totalChecks > 0) {
      const validRate = validatedCount / totalChecks;
      console.log(`Valid heading rate: ${(validRate * 100).toFixed(1)}%`);
      // At least 70% should be valid
      expect(validRate).toBeGreaterThanOrEqual(0.7);
    }
  });

  test("should have consistent heading when moving in a cardinal direction", async ({
    page,
  }) => {
    // Load simulation
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    // Wait for simulation viewer
    const viewer = page.locator('[data-testid="simulation-viewer"]');
    await viewer.waitFor({ state: "visible", timeout: 120000 });

    // Set high speed to progress through simulation
    const speedSelect = page.locator('[data-testid="speed-select"]');
    await speedSelect.selectOption("10");

    // Start playing
    const playButton = page.locator('[data-testid="play-button"]');
    await playButton.click();

    // Wait for some ambulances to start moving
    await page.waitForTimeout(3000);

    // Capture ambulance data
    const ambulances = await page
      .locator("[data-ambulance-id]")
      .evaluateAll((elements) =>
        elements.map((el) => ({
          id: el.getAttribute("data-ambulance-id") || "",
          lat: parseFloat(el.getAttribute("data-lat") || "0"),
          lng: parseFloat(el.getAttribute("data-lng") || "0"),
          rotation: parseFloat(el.getAttribute("data-rotation") || "0"),
          targetHeading: parseFloat(
            el.getAttribute("data-target-heading") || "0"
          ),
          status: el.getAttribute("data-status") || "",
          progress: parseFloat(el.getAttribute("data-progress") || "0"),
          pathLength: parseInt(el.getAttribute("data-path-length") || "0"),
        }))
      );

    // Log all ambulance data for debugging
    console.log("Ambulances captured:");
    for (const amb of ambulances) {
      if (amb.pathLength > 0) {
        console.log(
          `  ${amb.id}: status=${amb.status}, rotation=${amb.rotation.toFixed(1)}°, ` +
            `targetHeading=${amb.targetHeading.toFixed(1)}°, progress=${amb.progress.toFixed(4)}, ` +
            `pathLength=${amb.pathLength}`
        );
      }
    }

    // Find ambulances that are en_route
    const movingAmbulances = ambulances.filter(
      (a) =>
        (a.status === "en_route_to_scene" ||
          a.status === "en_route_to_hospital" ||
          a.status === "returning") &&
        a.pathLength > 1 &&
        a.progress > 0
    );

    console.log(`Found ${movingAmbulances.length} moving ambulances`);

    // For moving ambulances, rotation should be close to targetHeading
    // (allowing for smoothing lag)
    for (const amb of movingAmbulances) {
      const rotationDiff = Math.abs(
        normalizeAngle(amb.rotation - amb.targetHeading)
      );
      console.log(
        `  ${amb.id}: rotation diff from target = ${rotationDiff.toFixed(1)}°`
      );
      // Rotation should be within 90° of target (smoothing can cause lag)
      expect(rotationDiff).toBeLessThan(90);
    }

    // Take screenshot
    await page.screenshot({
      path: "tests/e2e/screenshots/ambulance-heading-validation.png",
      fullPage: true,
    });
  });
});
