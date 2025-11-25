import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    // Use node environment since our unit tests are for pure functions
    environment: "node",
    include: ["src/**/*.test.ts"],
  },
});
