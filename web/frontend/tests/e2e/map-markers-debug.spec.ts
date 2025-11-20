/**
 * Debug test for map markers rendering issue
 */

import { test, expect } from '@playwright/test';

test.describe('Map Markers Debug', () => {

  test('should debug map and marker rendering', async ({ page }) => {
    // Collect console messages and errors
    const consoleMessages: string[] = [];
    const errors: string[] = [];

    page.on('console', msg => {
      consoleMessages.push(`${msg.type()}: ${msg.text()}`);
    });

    page.on('pageerror', error => {
      errors.push(error.message);
    });

    // Navigate to the page
    await page.goto('http://localhost:5173/');

    // Wait for the map container to be visible
    await page.waitForSelector('.map-container', { timeout: 10000 });

    // Wait a bit for the map to fully load
    await page.waitForTimeout(3000);

    // Take a screenshot
    await page.screenshot({ path: 'tests/e2e/screenshots/map-debug.png', fullPage: true });

    // Check for JavaScript errors
    console.log('\n=== JavaScript Errors ===');
    if (errors.length > 0) {
      errors.forEach(err => console.log(err));
    } else {
      console.log('No errors found');
    }

    // Check console messages
    console.log('\n=== Console Messages (last 20) ===');
    consoleMessages.slice(-20).forEach(msg => console.log(msg));

    // Check if Google Maps loaded
    const hasGoogleMaps = await page.evaluate(() => {
      return typeof window.google !== 'undefined' && typeof window.google.maps !== 'undefined';
    });
    console.log('\n=== Google Maps Loaded ===');
    console.log(hasGoogleMaps);

    // Check if hospitals data is present
    const hospitalsCount = await page.evaluate(() => {
      // Try to find hospital data in the React components
      const statsValue = document.querySelector('.stat-value')?.textContent;
      return statsValue || 'not found';
    });
    console.log('\n=== Hospitals Count ===');
    console.log(hospitalsCount);

    // Check for map markers in various ways
    console.log('\n=== Checking for markers ===');

    // Check for Google Maps API markers
    const googleMarkers = await page.evaluate(() => {
      const markers = document.querySelectorAll('[role="button"][aria-label*=""]');
      return markers.length;
    });
    console.log(`Google Maps markers with role=button: ${googleMarkers}`);

    // Check for any img elements that might be markers
    const markerImages = await page.evaluate(() => {
      const imgs = document.querySelectorAll('img[src*="marker"], img[src*="pin"]');
      return imgs.length;
    });
    console.log(`Marker images: ${markerImages}`);

    // Check for SVG markers
    const svgMarkers = await page.evaluate(() => {
      const svgs = document.querySelectorAll('svg');
      return svgs.length;
    });
    console.log(`SVG elements: ${svgMarkers}`);

    // Check the map div structure
    const mapStructure = await page.evaluate(() => {
      const mapContainer = document.querySelector('.map-container');
      if (!mapContainer) return 'Map container not found';

      const children = mapContainer.querySelectorAll('*');
      return `Map container has ${children.length} descendant elements`;
    });
    console.log('\n=== Map Structure ===');
    console.log(mapStructure);

    // Check if there's a Google Maps canvas
    const hasCanvas = await page.evaluate(() => {
      const canvas = document.querySelector('.map-container canvas');
      return canvas !== null;
    });
    console.log('\n=== Google Maps Canvas ===');
    console.log(`Canvas present: ${hasCanvas}`);

    // Get the actual HTML of the map container
    const mapHTML = await page.evaluate(() => {
      const mapContainer = document.querySelector('.map-container');
      return mapContainer ? mapContainer.innerHTML.substring(0, 500) : 'not found';
    });
    console.log('\n=== Map Container HTML (first 500 chars) ===');
    console.log(mapHTML);

    // Test should not fail, just output debug info
    expect(true).toBe(true);
  });
});
