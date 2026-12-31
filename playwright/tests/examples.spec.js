import { expect, test } from "@playwright/test";

test("shows the total of the basket", async ({ page }) => {
  await page.setContent("<p id=total>7 pieces</p>");
  await expect(page.locator("#total")).toHaveText("8 pieces", { timeout: 1000 });
});

test("opens on the second try", async ({}, info) => {
  expect(info.retry).toBeGreaterThan(0);
});
