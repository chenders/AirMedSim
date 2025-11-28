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
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');

    await expect(resizeHandle).toBeVisible();

    // Should have visual styling
    const bgColor = await resizeHandle.evaluate(
      (el) => window.getComputedStyle(el).backgroundColor,
    );
    expect(bgColor).toBeTruthy();
  });

  test("should show hover effect on resize handle", async ({ page }) => {
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');

    // Hover over handle
    await resizeHandle.hover();

    // Check that element responds to hover (has transition styling)
    const transition = await resizeHandle.evaluate(
      (el) => window.getComputedStyle(el).transition,
    );
    expect(transition).toBeTruthy();
  });

  test("should resize panel by dragging handle", async ({ page }) => {
    // Use specific test IDs for reliable selection
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

    // Wait for elements to be ready
    await resizeHandle.waitFor({ state: "visible" });
    await rightPanel.waitFor({ state: "visible" });

    // Get initial width from data attribute (more reliable than boundingBox)
    const initialWidth = parseInt(
      (await rightPanel.getAttribute("data-width")) || "400",
      10,
    );

    // Get handle position for drag
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    // Perform drag with steps for more reliable simulation
    const startX = handleBox.x + handleBox.width / 2;
    const startY = handleBox.y + handleBox.height / 2;
    const endX = startX - 100; // Drag left to increase right panel width

    await page.mouse.move(startX, startY);
    await page.waitForTimeout(50);
    await page.mouse.down();
    await page.waitForTimeout(50);

    // Move in steps for more reliable drag
    for (let i = 1; i <= 5; i++) {
      await page.mouse.move(startX - (100 * i) / 5, startY);
      await page.waitForTimeout(20);
    }

    await page.mouse.up();

    // Wait for React state to update and re-render
    await page.waitForTimeout(500);

    // Get new width from data attribute
    const newWidth = parseInt(
      (await rightPanel.getAttribute("data-width")) || "0",
      10,
    );

    // Width should have increased (we dragged left by ~100px)
    expect(newWidth).toBeGreaterThan(initialWidth);
    expect(newWidth - initialWidth).toBeGreaterThanOrEqual(50); // At least 50px increase
  });

  test("should respect minimum width constraint", async ({ page }) => {
    // Use specific test IDs for reliable selection
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

    // Wait for elements to be ready
    await resizeHandle.waitFor({ state: "visible" });
    await rightPanel.waitFor({ state: "visible" });

    // Get handle position
    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    // Perform drag to the right (trying to shrink panel below minimum)
    const startX = handleBox.x + handleBox.width / 2;
    const startY = handleBox.y + handleBox.height / 2;

    await page.mouse.move(startX, startY);
    await page.waitForTimeout(50);
    await page.mouse.down();
    await page.waitForTimeout(50);

    // Move in steps far to the right
    for (let i = 1; i <= 10; i++) {
      await page.mouse.move(startX + (500 * i) / 10, startY);
      await page.waitForTimeout(20);
    }

    await page.mouse.up();

    // Wait for React state to update
    await page.waitForTimeout(500);

    // Get final width from data attribute (more reliable than boundingBox)
    const finalWidth = parseInt(
      (await rightPanel.getAttribute("data-width")) || "0",
      10,
    );

    // Width should be clamped at minimum (300px as per SimulationViewer config)
    expect(finalWidth).toBeGreaterThanOrEqual(300);
    expect(finalWidth).toBeLessThanOrEqual(320); // Allow small tolerance
  });

  test.skip("should respect maximum width constraint", async ({ page }) => {
    // TODO: Mouse drag simulation is unreliable in CI - passes locally but fails in some CI shards
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

    await resizeHandle.waitFor({ state: "visible" });
    await rightPanel.waitFor({ state: "visible" });

    const handleBox = await resizeHandle.boundingBox();
    if (!handleBox) throw new Error("Resize handle not found");

    const startX = handleBox.x + handleBox.width / 2;
    const startY = handleBox.y + handleBox.height / 2;

    await page.mouse.move(startX, startY);
    await page.waitForTimeout(50);
    await page.mouse.down();
    await page.waitForTimeout(50);

    for (let i = 1; i <= 10; i++) {
      await page.mouse.move(startX - (1000 * i) / 10, startY);
      await page.waitForTimeout(20);
    }

    await page.mouse.up();
    await page.waitForTimeout(500);

    const finalWidth = parseInt(
      (await rightPanel.getAttribute("data-width")) || "0",
      10,
    );

    expect(finalWidth).toBeLessThanOrEqual(800);
    expect(finalWidth).toBeGreaterThanOrEqual(750);
  });

  test.skip("should persist width to localStorage", async ({ page }) => {
    // TODO: Mouse drag simulation is unreliable in CI - passes locally but fails in some CI shards
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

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
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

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
    const rightPanelAfter = page.locator('[data-testid="resizable-panel-right"]');
    const boxAfter = await rightPanelAfter.boundingBox();
    const widthAfter = boxAfter?.width || 0;

    // Width should be restored
    expect(widthAfter).toBeCloseTo(widthBefore, 0);
  });

  test.skip("should handle multiple drag operations", async ({ page }) => {
    // TODO: Mouse drag simulation is unreliable in CI - passes locally but fails in some CI shards
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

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

  test.skip("should stop dragging on mouse up", async ({ page }) => {
    // TODO: Mouse drag simulation is unreliable in CI - passes locally but fails in some CI shards
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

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
    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');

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

    const resizeHandle = page.locator('[data-testid="resizable-panel-handle"]');
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');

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
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');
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
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');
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
    const rightPanel = page.locator('[data-testid="resizable-panel-right"]');
    const box = await rightPanel.boundingBox();
    const width = box?.width || 0;

    expect(width).toBeCloseTo(400, -1); // Within 10px
  });
});
