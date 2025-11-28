/**
 * E2E test for ambulance initial heading bug
 *
 * This test specifically targets the race condition bug where ambulances
 * start with wrong heading direction when they begin moving.
 *
 * The bug: When an ambulance transitions from idle to en_route_to_scene,
 * the rotation should immediately match the direction of travel. However,
 * due to a race condition in useSmoothedPosition, the rotation starts at
 * a stale value (often 0° pointing East) before snapping to the correct
 * heading.
 *
 * Root cause: requestAnimationFrame callbacks fire BEFORE useEffect runs,
 * causing the animation loop to read stale ref values.
 */

import { test, expect } from "@playwright/test";

/**
 * Calculate bearing (heading) between two positions in degrees
 * 0 = North, 90 = East, 180 = South, 270 = West
 */
function calculateBearing(
  from: { lat: number; lng: number },
  to: { lat: number; lng: number },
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
 * Normalize angle to [-180, 180] range
 */
function normalizeAngle(angle: number): number {
  let result = angle % 360;
  if (result > 180) result -= 360;
  if (result < -180) result += 360;
  return result;
}

/**
 * Calculate angular difference, accounting for wraparound
 */
function angularDifference(a: number, b: number): number {
  const normA = normalizeAngle(a);
  const normB = normalizeAngle(b);
  let diff = Math.abs(normA - normB);
  if (diff > 180) diff = 360 - diff;
  return diff;
}

interface AmbulanceData {
  id: string;
  lat: number;
  lng: number;
  rotation: number;
  targetHeading: number;
  status: string;
  progress: number;
  pathLength: number;
}

test.describe("Ambulance Initial Heading Bug", () => {
  test.beforeEach(async ({ page }) => {
    test.setTimeout(180000); // 3 minutes
    await page.goto("/");
    await page.waitForTimeout(500);
  });

  /**
   * This test captures the EXACT bug: when an ambulance first starts moving,
   * its rotation should immediately match the target heading, not be some
   * stale value that needs to "catch up".
   */
  test("rotation should match target heading immediately when ambulance starts moving", async ({
    page,
  }) => {
    // Load simulation
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    // Wait for simulation viewer
    const viewer = page.locator('[data-testid="simulation-viewer"]');
    await viewer.waitFor({ state: "visible", timeout: 120000 });

    // Set slow speed to catch the initial frame issue
    const speedSelect = page.locator('[data-testid="speed-select"]');
    await speedSelect.selectOption("2"); // Slow speed

    // Start playing
    const playButton = page.locator('[data-testid="play-button"]');
    await playButton.click();

    // Track ambulances as they transition from idle to moving
    const transitionIssues: {
      id: string;
      status: string;
      rotation: number;
      targetHeading: number;
      diff: number;
    }[] = [];

    // Poll frequently to catch transitions
    const seenMoving = new Set<string>();
    const checkedImmediately = new Map<
      string,
      { rotation: number; target: number; status: string }
    >();

    for (let i = 0; i < 60; i++) {
      // 30 seconds of polling
      await page.waitForTimeout(500);

      const ambulances = await page
        .locator("[data-ambulance-id]")
        .evaluateAll((elements) =>
          elements.map((el) => ({
            id: el.getAttribute("data-ambulance-id") || "",
            lat: parseFloat(el.getAttribute("data-lat") || "0"),
            lng: parseFloat(el.getAttribute("data-lng") || "0"),
            rotation: parseFloat(el.getAttribute("data-rotation") || "0"),
            targetHeading: parseFloat(
              el.getAttribute("data-target-heading") || "0",
            ),
            status: el.getAttribute("data-status") || "",
            progress: parseFloat(el.getAttribute("data-progress") || "0"),
            pathLength: parseInt(el.getAttribute("data-path-length") || "0"),
          })),
        );

      for (const amb of ambulances) {
        const isMovingStatus =
          amb.status === "en_route_to_scene" ||
          amb.status === "en_route_to_hospital" ||
          amb.status === "returning";

        // Check ambulances that just started moving
        if (isMovingStatus && !seenMoving.has(amb.id)) {
          seenMoving.add(amb.id);

          // Only check if we have path data
          if (amb.pathLength > 1) {
            const rotationDiff = angularDifference(
              amb.rotation,
              amb.targetHeading,
            );

            checkedImmediately.set(amb.id, {
              rotation: amb.rotation,
              target: amb.targetHeading,
              status: amb.status,
            });

            console.log(
              `[Initial heading check] ${amb.id}: status=${amb.status}`,
            );
            console.log(`  rotation=${amb.rotation.toFixed(1)}°`);
            console.log(`  targetHeading=${amb.targetHeading.toFixed(1)}°`);
            console.log(`  diff=${rotationDiff.toFixed(1)}°`);

            // THE BUG: If rotation doesn't match target heading immediately,
            // it means we're showing a stale rotation value
            // Allow 30° tolerance for minor smoothing lag, but large differences
            // indicate the bug
            if (rotationDiff > 30) {
              transitionIssues.push({
                id: amb.id,
                status: amb.status,
                rotation: amb.rotation,
                targetHeading: amb.targetHeading,
                diff: rotationDiff,
              });
            }
          }
        }
      }

      // Stop early if we've checked enough
      if (checkedImmediately.size >= 5) {
        break;
      }
    }

    console.log("\n=== Initial Heading Test Results ===");
    console.log(`Ambulances checked at transition: ${checkedImmediately.size}`);
    console.log(`Issues found: ${transitionIssues.length}`);

    for (const issue of transitionIssues) {
      console.log(
        `  ${issue.id}: rotation=${issue.rotation.toFixed(1)}° vs target=${issue.targetHeading.toFixed(1)}° (diff=${issue.diff.toFixed(1)}°)`,
      );
    }

    // Take screenshot
    await page.screenshot({
      path: "tests/e2e/screenshots/ambulance-initial-heading.png",
      fullPage: true,
    });

    // ASSERTION: When an ambulance starts moving, its rotation should
    // immediately match the target heading (within tolerance)
    // If there are transition issues, the bug exists
    if (checkedImmediately.size > 0) {
      const issueRate = transitionIssues.length / checkedImmediately.size;
      console.log(
        `Issue rate: ${(issueRate * 100).toFixed(1)}% (${transitionIssues.length}/${checkedImmediately.size})`,
      );

      // Fail if more than 20% of transitions have heading issues
      expect(
        issueRate,
        `${transitionIssues.length} of ${checkedImmediately.size} ambulances had wrong initial heading`,
      ).toBeLessThanOrEqual(0.2);
    }
  });

  /**
   * Test that verifies rotation and target heading are always in sync
   * during movement (not just at transitions)
   */
  test("rotation should stay close to target heading while moving", async ({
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

    // Collect samples
    let totalSamples = 0;
    let largeDiffSamples = 0;

    for (let i = 0; i < 20; i++) {
      await page.waitForTimeout(500);

      const ambulances = await page
        .locator("[data-ambulance-id]")
        .evaluateAll((elements) =>
          elements.map((el) => ({
            id: el.getAttribute("data-ambulance-id") || "",
            rotation: parseFloat(el.getAttribute("data-rotation") || "0"),
            targetHeading: parseFloat(
              el.getAttribute("data-target-heading") || "0",
            ),
            status: el.getAttribute("data-status") || "",
            pathLength: parseInt(el.getAttribute("data-path-length") || "0"),
          })),
        );

      for (const amb of ambulances) {
        const isMoving =
          amb.status === "en_route_to_scene" ||
          amb.status === "en_route_to_hospital" ||
          amb.status === "returning";

        if (isMoving && amb.pathLength > 1) {
          totalSamples++;
          const diff = angularDifference(amb.rotation, amb.targetHeading);

          // 45° is a reasonable threshold - smoothing shouldn't cause
          // more than this during normal operation
          if (diff > 45) {
            largeDiffSamples++;
            console.log(
              `Large diff: ${amb.id} rotation=${amb.rotation.toFixed(1)}° target=${amb.targetHeading.toFixed(1)}° diff=${diff.toFixed(1)}°`,
            );
          }
        }
      }
    }

    console.log(`\nTotal samples: ${totalSamples}`);
    console.log(`Large diff samples: ${largeDiffSamples}`);

    if (totalSamples > 0) {
      const largeDiffRate = largeDiffSamples / totalSamples;
      console.log(`Large diff rate: ${(largeDiffRate * 100).toFixed(1)}%`);

      // Allow 10% of samples to have large diffs (turns, path changes)
      expect(largeDiffRate).toBeLessThanOrEqual(0.1);
    }
  });
});
