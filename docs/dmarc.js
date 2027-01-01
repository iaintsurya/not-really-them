// collegeDomain, verdict and subdomainsOpen follow the same rules as scan.py. cases.json tests both, so they cannot drift apart.
const SECOND_LEVEL = new Set(["ac", "co", "com", "edu", "ernet", "firm", "gen", "gov", "ind", "info", "net", "nic", "org", "res"]);

// cs.iitb.ac.in -> iitb.ac.in, because that is where a college sets its rule.
export function collegeDomain(host) {
  const parts = host.toLowerCase().split(".");
  const keep = parts.length > 2 && parts.at(-1).length === 2 && SECOND_LEVEL.has(parts.at(-2)) ? 3 : 2;
  return parts.slice(-keep).join(".");
}

// The website or email address someone typed, or null if it reads like a name, such as J.N.T.U or N.S.C.B.College.
export function toDomain(text) {
  try {
    const host = new URL(text.includes("://") ? text : `https://${text}`).hostname;
    return /^(?!([a-z]\.){2})([a-z0-9-]+\.)+[a-z0-9-]{2,}$/.test(host) ? collegeDomain(host) : null;
  } catch {
    return null;
  }
}

// J.N.T.U -> jntu, and curly apostrophes become straight.
const simplify = (text) => text.toLowerCase().replaceAll("’", "'").replace(/\b([a-z])\.(?=[a-z]\b)/g, "$1");

export function findColleges(colleges, text) {
  const wanted = simplify(text);
  const words = wanted.split(/[\s,.]+/).filter(Boolean);
  if (!words.length) return [];
  const exact = colleges.filter((c) => simplify(c.name) === wanted);
  return exact.length ? exact : colleges.filter((c) => {
    const entry = simplify(`${c.name} ${c.domain}`);
    return words.every((word) => entry.includes(word));
  });
}

const dmarcRules = (records) => records.filter((r) => /^[vV]\s*=\s*DMARC1\s*(;|$)/.test(r)); // RFC 9989: the value is case sensitive

function readTags(rule) {
  const tags = {};
  for (const part of rule.split(";")) {
    const [key, ...value] = part.split("=");
    tags[key.trim().toLowerCase()] = value.join("=").trim().toLowerCase();
  }
  return tags;
}

export function verdict(records) {
  const rules = dmarcRules(records);
  if (!rules.length) return "missing";
  if (rules.length > 1) return "conflict";
  const tags = readTags(rules[0]);
  if (!["none", "quarantine", "reject"].includes(tags.p)) return "broken";
  const limited = tags.t === "y" || (/^\d+$/.test(tags.pct ?? "100") && Number(tags.pct ?? 100) < 100);
  return limited && tags.p !== "none" ? "partial" : tags.p;
}

// True if a protected domain's rule takes no action on fakes from its subdomains, such as mail.college.ac.in.
export function subdomainsOpen(records) {
  return ["reject", "quarantine"].includes(verdict(records)) && readTags(dmarcRules(records)[0]).sp === "none";
}
