import { expect, test } from "@playwright/test";

// Two shards split the tests by file, so each shard gets one.
test("shard file a adds", () => {
  expect(1 + 1).toBe(2);
});
