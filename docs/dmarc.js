// The same rules as scan.py. cases.json tests both, so they cannot drift apart.
const SECOND_LEVEL = new Set(["ac", "co", "com", "edu", "ernet", "firm", "gen", "gov", "ind", "net", "nic", "org", "res"]);

// cs.iitb.ac.in -> iitb.ac.in, because that is where a college sets its rule.
export function collegeDomain(host) {
  const parts = host.toLowerCase().split(".");
  const keep = parts.at(-1).length === 2 && SECOND_LEVEL.has(parts.at(-2)) ? 3 : 2;
  return parts.slice(-keep).join(".");
}

export function verdict(records) {
  const rules = records.filter((r) => /^v\s*=\s*DMARC1\s*(;|$)/i.test(r));
  if (!rules.length) return "missing";
  if (rules.length > 1) return "conflict";
  const tags = {};
  for (const part of rules[0].split(";")) {
    const [key, ...value] = part.split("=");
    tags[key.trim().toLowerCase()] = value.join("=").trim().toLowerCase();
  }
  if (!["none", "quarantine", "reject"].includes(tags.p)) return "broken";
  const limited = tags.t === "y" || (/^\d+$/.test(tags.pct ?? "100") && Number(tags.pct ?? 100) < 100);
  return limited && tags.p !== "none" ? "partial" : tags.p;
}
