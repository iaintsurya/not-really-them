import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { collegeDomain, findColleges, subdomainsOpen, toDomain, verdict } from "./docs/dmarc.js";

const cases = JSON.parse(readFileSync(new URL("cases.json", import.meta.url)));

test("verdicts match scan.py", () => {
  for (const [records, expected] of cases.verdicts) assert.equal(verdict(records), expected, records.join(" | "));
});
test("subdomains left open match scan.py", () => {
  for (const [records, expected] of cases.subdomainsOpen) assert.equal(subdomainsOpen(records), expected, records.join(" | "));
});
test("finds the college's main domain", () => {
  for (const [host, expected] of cases.domains) assert.equal(collegeDomain(host), expected);
});
test("tells websites from names", () => {
  for (const text of ["iitb.ac.in", "https://www.iitb.ac.in/about", "someone@iitb.ac.in"]) assert.equal(toDomain(text), "iitb.ac.in", text);
  for (const text of ["iitb", "J.N.T.U", "S.R.M", "N.S.C.B.College", "..."]) assert.equal(toDomain(text), null, text);
});
test("finds colleges however the name is typed", () => {
  const list = [{ name: "St. Xavier's College", domain: "xaviers.edu" }, { name: "J.N.T.U. College", domain: "example.ac.in" }, { name: "JNTU Kakinada", domain: "jntuk.edu.in" }];
  const domains = (text) => findColleges(list, text).map((c) => c.domain);
  assert.deepEqual(domains("st xavier’s"), ["xaviers.edu"]);
  assert.deepEqual(domains("J.N.T.U"), ["example.ac.in", "jntuk.edu.in"]);
  assert.deepEqual(domains("jntu kakinada"), ["jntuk.edu.in"]);
  assert.deepEqual(domains("..."), []);
});
