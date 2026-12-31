import { expect, test } from "vitest";
import { add } from "../src/add.js";

test("adds the pieces of an order", () => {
  expect(add(3, 4)).toBe(8);
});

test.skip("prices", () => {});
