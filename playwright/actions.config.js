import { defineConfig } from "@playwright/test";

// For actions-tests.yml: tests without a page, so no browser is installed. The
// report is what the lgtm-ci actions read.
export default defineConfig({
  testDir: "actions",
  fullyParallel: true,
  projects: [
    { name: "green", testIgnore: /red\.spec\.js/ },
    { name: "red", testMatch: /red\.spec\.js/ },
  ],
});
