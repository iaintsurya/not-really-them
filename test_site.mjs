import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { collegeDomain, verdict } from "./docs/dmarc.js";

const cases = JSON.parse(readFileSync(new URL("cases.json", import.meta.url)));

test("verdicts match scan.py", () => {
  for (const [records, expected] of cases.verdicts) assert.equal(verdict(records), expected, records.join(" | "));
});
test("finds the college's main domain", () => {
  for (const [host, expected] of cases.domains) assert.equal(collegeDomain(host), expected);
});
