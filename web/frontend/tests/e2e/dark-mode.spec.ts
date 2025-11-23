import { test, expect } from "@playwright/test";

test.describe("Dark Mode", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
    // Wait for the app to load
    await page.waitForSelector('h1:has-text("AirMedSim")', { timeout: 10000 });
  });

  test("should have dark class on html element", async ({ page }) => {
    const htmlElement = page.locator("html");
    await expect(htmlElement).toHaveClass(/dark/);
  });

  test("should have dark background on main container", async ({ page }) => {
    const mainContainer = page.locator("div.flex.flex-col.h-screen").first();
    const backgroundColor = await mainContainer.evaluate((el) => {
      return window.getComputedStyle(el).backgroundColor;
    });
    // Dark backgrounds are typically rgb(17, 24, 39) for gray-900
    // We'll check that it's a dark color (low RGB values)
    const rgbMatch = backgroundColor.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
    if (rgbMatch) {
      const [, r, g, b] = rgbMatch.map(Number);
      expect(r).toBeLessThan(50);
      expect(g).toBeLessThan(50);
      expect(b).toBeLessThan(60);
    }
  });

  test("should have dark header", async ({ page }) => {
    const header = page.locator("header");
    const backgroundColor = await header.evaluate((el) => {
      return window.getComputedStyle(el).backgroundColor;
    });
    // Header should have a dark gradient background (gray-800 or gray-900)
    // We'll check that it's dark (RGB values < 50)
    const rgbMatch = backgroundColor.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
    if (rgbMatch) {
      const [, r, g, b] = rgbMatch.map(Number);
      expect(r).toBeLessThan(50);
      expect(g).toBeLessThan(50);
      expect(b).toBeLessThan(60);
    }
  });

  test("should have light text on dark background", async ({ page }) => {
    const heading = page.locator('h1:has-text("AirMedSim")');
    const color = await heading.evaluate((el) => {
      return window.getComputedStyle(el).color;
    });
    // Light text should be rgb(255, 255, 255) or close to it
    const rgbMatch = color.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
    if (rgbMatch) {
      const [, r, g, b] = rgbMatch.map(Number);
      // All RGB values should be high (> 200) for light text
      expect(r).toBeGreaterThan(200);
      expect(g).toBeGreaterThan(200);
      expect(b).toBeGreaterThan(200);
    }
  });

  test("should have dark info panel", async ({ page }) => {
    const infoPanel = page.locator('[data-testid="info-panel"]');
    if (await infoPanel.isVisible()) {
      // Check that it has dark-themed class names
      const className = await infoPanel.getAttribute("class");
      expect(className).toContain("bg-gray-800");
    }
  });

  test("should have dark stat cards", async ({ page }) => {
    const statCard = page.locator('[data-testid="stat-total-hospitals"]');
    if (await statCard.isVisible()) {
      // Check that it has dark-themed class names
      const className = await statCard.getAttribute("class");
      expect(className).toMatch(/bg-gray-/);
    }
  });

  test.skip("simulation viewer should have dark theme", async ({ page }) => {
    // Skipping this test as it requires backend to be running
    // Click the Load Simulation button
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    if (await loadButton.isVisible()) {
      await loadButton.click();

      // Wait for simulation to load
      await page.waitForSelector('[data-testid="simulation-viewer"]', {
        timeout: 15000,
      });

      // Check simulation viewer background
      const simViewer = page.locator('[data-testid="simulation-viewer"]');
      const backgroundColor = await simViewer.evaluate((el) => {
        return window.getComputedStyle(el).backgroundColor;
      });

      const rgbMatch = backgroundColor.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
      if (rgbMatch) {
        const [, r, g, b] = rgbMatch.map(Number);
        expect(r).toBeLessThan(50);
        expect(g).toBeLessThan(50);
        expect(b).toBeLessThan(60);
      }

      // Check metrics dashboard is dark
      const metricsDashboard = page.locator(
        '[data-testid="metrics-dashboard"]',
      );
      if (await metricsDashboard.isVisible()) {
        const dashboardBg = await metricsDashboard.evaluate((el) => {
          return window.getComputedStyle(el).backgroundColor;
        });
        const dashMatch = dashboardBg.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
        if (dashMatch) {
          const [, r, g, b] = dashMatch.map(Number);
          expect(r).toBeLessThan(100);
          expect(g).toBeLessThan(100);
          expect(b).toBeLessThan(110);
        }
      }
    }
  });

  test("should have dark Google Maps", async ({ page }) => {
    // Skip this test in CI/CD environments
    // Google Maps requires properly restricted API key with localhost referrers
    // CI runners don't use localhost, causing AuthFailure errors
    test.skip(
      !!process.env.CI,
      "Skipping Google Maps test in CI - requires localhost API key restrictions",
    );

    // Wait for the map to load
    await page.waitForTimeout(3000);

    // Check for Google Maps error dialog - should NOT appear with properly restricted API key
    const errorDialog = page.locator(
      "text=/This page can.*t load Google Maps correctly/i",
    );
    const errorDialogVisible = await errorDialog.isVisible().catch(() => false);

    // Fail the test if the error dialog appears - this indicates API key configuration issue
    if (errorDialogVisible) {
      throw new Error(
        'Google Maps error dialog appeared: "This page can\'t load Google Maps correctly". ' +
          "This indicates the API key is not properly configured. Please ensure the API key has " +
          "HTTP referrer restrictions set in Google Cloud Console (e.g., http://localhost:3000/*)",
      );
    }

    // Verify the map loaded by checking for Google Maps attribution
    const googleAttribution = page.locator("text=/Map data.*Google/i").first();
    await expect(googleAttribution).toBeVisible();

    // Get the map canvas to verify dark colors
    const canvas = page.locator("canvas").first();
    await expect(canvas).toBeVisible();

    // Sample pixels from the canvas to verify dark colors
    const pixelColors = await canvas.evaluate((canvasEl) => {
      const ctx = (canvasEl as HTMLCanvasElement).getContext("2d");
      if (!ctx) return null;

      const width = canvasEl.width;
      const height = canvasEl.height;

      // Sample multiple points across the canvas
      const samples = [];
      const samplePoints = [
        { x: width * 0.25, y: height * 0.25 },
        { x: width * 0.5, y: height * 0.5 },
        { x: width * 0.75, y: height * 0.75 },
        { x: width * 0.25, y: height * 0.75 },
        { x: width * 0.75, y: height * 0.25 },
      ];

      for (const point of samplePoints) {
        const pixel = ctx.getImageData(point.x, point.y, 1, 1).data;
        samples.push({
          r: pixel[0],
          g: pixel[1],
          b: pixel[2],
        });
      }

      return samples;
    });

    // Verify we got pixel data
    expect(pixelColors).not.toBeNull();
    expect(pixelColors!.length).toBeGreaterThan(0);

    // Check that most sampled pixels are dark
    // Dark theme map should have low RGB values (< 100 for most pixels)
    const darkPixels = pixelColors!.filter((color) => {
      const brightness = (color.r + color.g + color.b) / 3;
      return brightness < 100; // Dark pixels have average brightness < 100
    });

    // At least 60% of sampled pixels should be dark
    // (some might be lighter if they hit water features or roads)
    const darkPixelRatio = darkPixels.length / pixelColors!.length;
    expect(darkPixelRatio).toBeGreaterThan(0.6);

    // Take a screenshot for manual verification if needed
    await page.screenshot({ path: "test-results/dark-map.png" });
  });

  test("should maintain contrast for accessibility", async ({ page }) => {
    // Check that the contrast ratio between text and background is sufficient
    const heading = page.locator('h1:has-text("AirMedSim")');
    const parent = page.locator("header");

    const textColor = await heading.evaluate((el) => {
      return window.getComputedStyle(el).color;
    });

    const bgColor = await parent.evaluate((el) => {
      return window.getComputedStyle(el).backgroundColor;
    });

    // Both should exist and be valid colors
    expect(textColor).toMatch(/rgb/);
    expect(bgColor).toMatch(/rgb/);

    // Extract RGB values and verify contrast
    const textRgb = textColor.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
    const bgRgb = bgColor.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);

    if (textRgb && bgRgb) {
      const [, tr, tg, tb] = textRgb.map(Number);
      const [, br, bg, bb] = bgRgb.map(Number);

      // Simple check: light text (high values) on dark background (low values)
      // For proper contrast, text should be much lighter than background
      expect(tr + tg + tb).toBeGreaterThan((br + bg + bb) * 3);
    }
  });
});
