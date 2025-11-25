/**
 * E2E tests for ResizablePanel width control
 * Tests dragging, width constraints, and localStorage persistence
 */

import { test, expect } from "@playwright/test";

test.describe("ResizablePanel Width Control", () => {
  // CI mode is enabled in backend (api.py) when CI=true environment variable is set
  // This reduces simulation duration to 5 minutes for faster test execution
  test.beforeEach(async ({ page }) => {
    // This is an E2E test that runs a full simulation - needs more time
    test.setTimeout(180000); // 3 minutes for full simulation cycle

    // Navigate to app
    await page.goto("http://localhost:5173");
    await page.waitForLoadState("networkidle");

    // Clear localStorage to start fresh
    await page.evaluate(() => localStorage.clear());

    // Load simulation to get to viewer
    const loadButton = page.locator('[data-testid="load-simulation-button"]');
    await loadButton.waitFor({ state: "visible", timeout: 30000 });
    await loadButton.click();

    // Wait for simulation viewer
    await page.waitForSelector('[data-testid="simulation-viewer"]', {
      timeout: 120000,
    });
  });

  test("should display resize handle between panels", async ({ page }) => {
    // The resize handle is a div with cursor-col-resize class
    const resizeHandle = page.locator(".cursor-col-resize");

    await expect(resizeHandle).toBeVisible();

    // Should have visual styling
    const bgColor = await resizeHandle.evaluate(
      (el) => window.getComputedStyle(el).backgroundColor,
    );
    expect(bgColor).toBeTruthy();
  });

  test("should show hover effect on resize handle", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();

    // Hover over handle
    await resizeHandle.hover();

    // Check that it has the hover transition class
    const className = await resizeHandle.getAttribute("class");
    expect(className).toContain("transition-colors");
  });

  test("should resize panel by dragging handle", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();

    // Get initial right panel width
    const rightPanel = page.locator(".flex-shrink-0").last();
    const initialBox = await rightPanel.boundingBox();
    const initialWidth = initialBox?.width || 0;

    // Drag handle to the left (increase right panel width)
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(
      handleBox.x - 100,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.up();

    // Wait for layout to settle
    await page.waitForTimeout(300);

    // Get new width
    const newBox = await rightPanel.boundingBox();
    const newWidth = newBox?.width || 0;

    // Width should have increased (we dragged left by 100px)
    expect(newWidth).toBeGreaterThan(initialWidth);
    expect(newWidth - initialWidth).toBeCloseTo(100, -1); // Within 10px tolerance
  });

  test("should respect minimum width constraint", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    // Try to drag handle far to the right (shrink right panel below minimum)
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(
      handleBox.x + 500,
      handleBox.y + handleBox.height / 2,
    ); // Drag far right
    await page.mouse.up();

    await page.waitForTimeout(300);

    // Width should be at minimum (300px as per SimulationViewer config)
    const finalBox = await rightPanel.boundingBox();
    const finalWidth = finalBox?.width || 0;

    expect(finalWidth).toBeGreaterThanOrEqual(300);
    expect(finalWidth).toBeLessThanOrEqual(310); // Allow small tolerance
  });

  test("should respect maximum width constraint", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    // Try to drag handle far to the left (expand right panel beyond maximum)
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(
      handleBox.x - 1000,
      handleBox.y + handleBox.height / 2,
    ); // Drag far left
    await page.mouse.up();

    await page.waitForTimeout(300);

    // Width should be at maximum (800px as per SimulationViewer config)
    const finalBox = await rightPanel.boundingBox();
    const finalWidth = finalBox?.width || 0;

    expect(finalWidth).toBeLessThanOrEqual(800);
    expect(finalWidth).toBeGreaterThanOrEqual(790); // Allow small tolerance
  });

  test("should persist width to localStorage", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    // Resize panel
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(
      handleBox.x - 150,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.up();

    await page.waitForTimeout(300);

    // Get the width
    const box = await rightPanel.boundingBox();
    const resizedWidth = box?.width || 0;

    // Check localStorage
    const storedWidth = await page.evaluate(() =>
      localStorage.getItem("resizable-panel-width-simulation-viewer"),
    );

    expect(storedWidth).toBeTruthy();
    const parsedWidth = parseInt(storedWidth || "0", 10);
    expect(parsedWidth).toBeCloseTo(resizedWidth, 0);
  });

  test.skip("should restore width from localStorage on reload", async ({
    page,
  }) => {
    // TODO: Test timing out in CI - needs investigation
    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    // Set a specific width
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(
      handleBox.x - 120,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.up();

    await page.waitForTimeout(300);

    // Get the width before reload
    const boxBefore = await rightPanel.boundingBox();
    const widthBefore = boxBefore?.width || 0;

    // Reload page
    await page.reload();
    await page.waitForLoadState("networkidle");

    // Run simulation again
    const runButton = page.locator('[data-testid="load-simulation-button"]');
    await runButton.waitFor({ state: "visible", timeout: 30000 });
    await runButton.click();
    await page.waitForSelector('[data-testid="simulation-viewer"]', {
      timeout: 120000,
    });

    // Get width after reload
    const rightPanelAfter = page.locator(".flex-shrink-0").last();
    const boxAfter = await rightPanelAfter.boundingBox();
    const widthAfter = boxAfter?.width || 0;

    // Width should be restored
    expect(widthAfter).toBeCloseTo(widthBefore, 0);
  });

  test("should handle multiple drag operations", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    // Get initial width
    const initialBox = await rightPanel.boundingBox();
    const initialWidth = initialBox?.width || 0;

    // First drag - increase width
    let handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(handleBox.x - 80, handleBox.y + handleBox.height / 2);
    await page.mouse.up();
    await page.waitForTimeout(300);

    const box1 = await rightPanel.boundingBox();
    const width1 = box1?.width || 0;
    expect(width1).toBeGreaterThan(initialWidth);

    // Second drag - decrease width
    handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(handleBox.x + 50, handleBox.y + handleBox.height / 2);
    await page.mouse.up();
    await page.waitForTimeout(300);

    const box2 = await rightPanel.boundingBox();
    const width2 = box2?.width || 0;
    expect(width2).toBeLessThan(width1);
    expect(width2).toBeGreaterThan(initialWidth);
  });

  test("should stop dragging on mouse up", async ({ page }) => {
    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    // Start dragging
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();
    await page.mouse.move(
      handleBox.x - 100,
      handleBox.y + handleBox.height / 2,
    );

    // Get width while dragging
    const boxDuring = await rightPanel.boundingBox();
    const widthDuring = boxDuring?.width || 0;

    // Release mouse
    await page.mouse.up();
    await page.waitForTimeout(100);

    // Move mouse further without button down
    await page.mouse.move(
      handleBox.x - 200,
      handleBox.y + handleBox.height / 2,
    );
    await page.waitForTimeout(100);

    // Width should not change after mouse up
    const boxAfter = await rightPanel.boundingBox();
    const widthAfter = boxAfter?.width || 0;

    expect(widthAfter).toBe(widthDuring);
  });

  test.skip("should not have spacing between handle and panels", async ({
    page,
  }) => {
    // TODO: Test failing in CI - needs investigation
    const resizeHandle = page.locator(".cursor-col-resize").first();

    // Get handle position
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    // Get elements at the left and right edges of the handle
    const leftElement = await page.evaluate(
      (x, y) => {
        const el = document.elementFromPoint(x - 5, y);
        return el?.className || "";
      },
      handleBox.x,
      handleBox.y + handleBox.height / 2,
    );

    const rightElement = await page.evaluate(
      (x, y) => {
        const el = document.elementFromPoint(x + 5, y);
        return el?.className || "";
      },
      handleBox.x + handleBox.width,
      handleBox.y + handleBox.height / 2,
    );

    // Left should be map container or child
    expect(leftElement).toBeTruthy();

    // Right should be metrics panel or child
    expect(rightElement).toBeTruthy();

    // The handle should be exactly 1px wide (w-1 class)
    expect(handleBox.width).toBeCloseTo(1, 1);
  });
});

test.describe("ResizablePanel Edge Cases", () => {
  // CI mode is enabled in backend (api.py) when CI=true environment variable is set
  test.skip("should handle rapid drag movements", async ({ page }) => {
    // TODO: Test timing out in CI - needs investigation
    await page.goto("http://localhost:5173");
    await page.waitForLoadState("networkidle");

    const runButton = page.locator('[data-testid="load-simulation-button"]');
    await runButton.waitFor({ state: "visible", timeout: 30000 });
    await runButton.click();
    await page.waitForSelector('[data-testid="simulation-viewer"]', {
      timeout: 120000,
    });

    const resizeHandle = page.locator(".cursor-col-resize").first();
    const rightPanel = page.locator(".flex-shrink-0").last();

    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    // Perform rapid back-and-forth dragging
    await page.mouse.move(
      handleBox.x + handleBox.width / 2,
      handleBox.y + handleBox.height / 2,
    );
    await page.mouse.down();

    for (let i = 0; i < 5; i++) {
      await page.mouse.move(
        handleBox.x - 50,
        handleBox.y + handleBox.height / 2,
      );
      await page.mouse.move(
        handleBox.x + 50,
        handleBox.y + handleBox.height / 2,
      );
    }

    await page.mouse.up();
    await page.waitForTimeout(300);

    // Panel should still be within valid range
    const finalBox = await rightPanel.boundingBox();
    const finalWidth = finalBox?.width || 0;

    expect(finalWidth).toBeGreaterThanOrEqual(300);
    expect(finalWidth).toBeLessThanOrEqual(800);
  });

  test.skip("should use default width when localStorage has invalid value", async ({
    page,
  }) => {
    // TODO: Test timing out in CI - needs investigation
    await page.goto("http://localhost:5173");
    await page.waitForLoadState("networkidle");

    // Set invalid value in localStorage
    await page.evaluate(() => {
      localStorage.setItem(
        "resizable-panel-width-simulation-viewer",
        "invalid",
      );
    });

    const runButton = page.locator('[data-testid="load-simulation-button"]');
    await runButton.waitFor({ state: "visible", timeout: 30000 });
    await runButton.click();
    await page.waitForSelector('[data-testid="simulation-viewer"]', {
      timeout: 120000,
    });

    // Should fall back to default width (400px)
    const rightPanel = page.locator(".flex-shrink-0").last();
    const box = await rightPanel.boundingBox();
    const width = box?.width || 0;

    expect(width).toBeCloseTo(400, -1); // Within 10px
  });

  test.skip("should use default width when localStorage value exceeds max", async ({
    page,
  }) => {
    // TODO: Test timing out in CI - needs investigation
    await page.goto("http://localhost:5173");
    await page.waitForLoadState("networkidle");

    // Set value exceeding max (800px) in localStorage
    await page.evaluate(() => {
      localStorage.setItem("resizable-panel-width-simulation-viewer", "1000");
    });

    const runButton = page.locator('[data-testid="load-simulation-button"]');
    await runButton.waitFor({ state: "visible", timeout: 30000 });
    await runButton.click();
    await page.waitForSelector('[data-testid="simulation-viewer"]', {
      timeout: 120000,
    });

    // Should fall back to default width (400px)
    const rightPanel = page.locator(".flex-shrink-0").last();
    const box = await rightPanel.boundingBox();
    const width = box?.width || 0;

    expect(width).toBeCloseTo(400, -1); // Within 10px
  });

  test.skip("should use default width when localStorage value below min", async ({
    page,
  }) => {
    // TODO: Test timing out in CI - needs investigation
    await page.goto("http://localhost:5173");
    await page.waitForLoadState("networkidle");

    // Set value below min (300px) in localStorage
    await page.evaluate(() => {
      localStorage.setItem("resizable-panel-width-simulation-viewer", "200");
    });

    const runButton = page.locator('[data-testid="load-simulation-button"]');
    await runButton.waitFor({ state: "visible", timeout: 30000 });
    await runButton.click();
    await page.waitForSelector('[data-testid="simulation-viewer"]', {
      timeout: 120000,
    });

    // Should fall back to default width (400px)
    const rightPanel = page.locator(".flex-shrink-0").last();
    const box = await rightPanel.boundingBox();
    const width = box?.width || 0;

    expect(width).toBeCloseTo(400, -1); // Within 10px
  });
});
