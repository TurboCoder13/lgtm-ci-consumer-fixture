import { expect, test } from "@playwright/test";

// Two shards split the tests by file, so each shard gets one.
test("shard file b adds", () => {
  expect(2 + 2).toBe(4);
});
