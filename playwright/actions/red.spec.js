import { expect, test } from "@playwright/test";

// Only in the project "red" (actions-tests.yml).
test("wrong on purpose", () => {
  expect(1 + 1).toBe(3);
});
