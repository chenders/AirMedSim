import { test, expect } from '@playwright/test';

test.describe('Final Movement Verification', () => {
  test('verify ambulances actually move by checking console logs', async ({ page }) => {
    const consoleLogs: string[] = [];
    const consoleWarnings: string[] = [];
    const consoleErrors: string[] = [];

    // Capture all console output
    page.on('console', msg => {
      const text = msg.text();
      const type = msg.type();

      consoleLogs.push(text);

      if (type === 'warning') {
        consoleWarnings.push(text);
      } else if (type === 'error') {
        consoleErrors.push(text);
      }

      // Log everything to test output
      console.log(`[${type.toUpperCase()}]`, text);
    });

    page.on('pageerror', error => {
      consoleErrors.push(error.message);
      console.error('PAGE ERROR:', error.message);
    });

    console.log('\n=== Starting test ===\n');

    await page.goto('/');
    console.log('✓ Page loaded');

    // Click Load Simulation
    await page.getByRole('button', { name: /load simulation/i }).click();
    console.log('✓ Clicked Load Simulation button');

    // Wait for simulation viewer with longer timeout
    await page.waitForSelector('[data-testid="simulation-viewer"]', { timeout: 60000 });
    console.log('✓ Simulation viewer appeared');

    // Wait a bit for simulation to fully load
    await page.waitForTimeout(3000);

    // Check if ambulances are in the DOM (visible on map)
    const ambulanceLabels = await page.locator('text=/AMB\\d+/').count();
    console.log(`✓ Found ${ambulanceLabels} ambulance labels on map`);

    // Click play button (the one with ▶ icon)
    const playButton = page.locator('button').filter({ hasText: '▶' }).first();
    await playButton.click();
    console.log('✓ Clicked play button');

    // Let it run for 15 seconds to see movement
    console.log('⏳ Waiting 15 seconds for movement logs...');
    await page.waitForTimeout(15000);

    // Pause to analyze (button should now show ⏸ but we can click the same element)
    await playButton.click();
    console.log('✓ Paused playback');

    console.log('\n=== Analysis ===\n');

    // Look for our debug logs about movement
    const movementLogs = consoleLogs.filter(log => log.includes('Moving:'));
    const noCoordinatesWarnings = consoleWarnings.filter(log => log.includes('No coordinates'));

    console.log(`Movement logs found: ${movementLogs.length}`);
    if (movementLogs.length > 0) {
      console.log('Sample movement logs:');
      movementLogs.slice(0, 10).forEach((log, i) => console.log(`  ${i + 1}. ${log}`));
    }

    console.log(`\nWarnings about missing coordinates: ${noCoordinatesWarnings.length}`);
    if (noCoordinatesWarnings.length > 0) {
      console.log('Sample warnings:');
      noCoordinatesWarnings.slice(0, 3).forEach((log, i) => console.log(`  ${i + 1}. ${log}`));
    }

    console.log(`\nTotal errors: ${consoleErrors.length}`);
    if (consoleErrors.length > 0) {
      console.log('Errors:');
      consoleErrors.forEach((err, i) => console.log(`  ${i + 1}. ${err}`));
    }

    // Get metrics to see if simulation is actually running
    const completedText = await page.locator('[data-testid="completed-transfers"]').textContent();
    console.log(`\nCompleted transfers: ${completedText}`);

    // Take screenshot
    await page.screenshot({ path: '/tmp/final-movement-check.png', fullPage: true });
    console.log('\n✓ Screenshot saved to /tmp/final-movement-check.png');

    console.log('\n=== RESULT ===\n');

    if (movementLogs.length > 0) {
      console.log('✅ SUCCESS: Found movement logs - ambulances ARE moving!');
      expect(movementLogs.length).toBeGreaterThan(0);
    } else if (noCoordinatesWarnings.length > 0) {
      console.log('❌ FAILURE: Dispatch events are missing coordinates');
      console.log('The backend is not including origin_lat/lng and destination_lat/lng in events');
      throw new Error(`Found ${noCoordinatesWarnings.length} warnings about missing coordinates. Backend events don't have geographic data.`);
    } else {
      console.log('❌ FAILURE: No movement logs and no warnings - animation logic not running');
      console.log('Possible causes:');
      console.log('  1. useSimulationPlayer hook not finding dispatch events');
      console.log('  2. Animation loop not running');
      console.log('  3. Code changes not loaded (cache issue)');
      throw new Error('No movement logs found and no missing coordinate warnings. Animation not working.');
    }
  });
});
