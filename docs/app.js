import { collegeDomain, verdict } from "./dmarc.js";

const $ = (id) => document.getElementById(id);
const form = $("search"), input = $("college"), result = $("result"), postmark = $("postmark");
const REPORT_FIRST = "Read the reports for a few weeks and make sure the college's real email passes. Then change it to p=quarantine, and later to p=reject.";

const ANSWERS = {
  reject: ["good", "Protected: fakes are blocked", (d) => `Email apps are told to block messages that falsely use @${d}.`],
  quarantine: ["good", "Protected: fakes go to spam", (d) => `Email apps are told to send messages that falsely use @${d} to spam.`],
  partial: ["part", "Partly protected", (d) => `${d} has a rule, but it’s in test mode or covers only some messages. Some fakes can still get through.`,
    "the DMARC rule is in test mode or applies to only some messages", "Once the reports show that real email passes, remove the pct or t=y setting so the rule covers every message."],
  none: ["bad", "Not protected", (d) => `${d} has a rule, but it tells email apps to do nothing about fakes.`,
    "the DMARC rule is set to p=none, which takes no action against fakes", REPORT_FIRST],
  missing: ["bad", "Not protected", (d) => `${d} hasn’t published a rule, so email apps aren’t told what to do with fakes.`,
    "there is no DMARC rule", (d) => `Publish a TXT record at _dmarc.${d} containing: v=DMARC1; p=none; rua=mailto:YOUR-REPORTS-ADDRESS\n${REPORT_FIRST}`],
  conflict: ["bad", "Not protected", (d) => `${d} has more than one rule. Email apps expect exactly one, so they ignore them all.`,
    "there is more than one DMARC record, so email apps ignore them all", `Delete the extra records at _dmarc so that only one is left.\n${REPORT_FIRST}`],
  broken: ["bad", "Not protected", (d) => `${d} has a rule, but it’s written incorrectly, so it doesn’t block fakes.`,
    "the DMARC record is written incorrectly", `Correct the record so it includes a valid policy, starting with p=none.\n${REPORT_FIRST}`],
};

let colleges = [];
// Searching by website works before this loads, or if it never does.
const collegesReady = fetch("colleges.json").then((r) => r.json()).then((list) => { colleges = list; }, () => {});
let latest = 0;

function el(tag, text, props = {}) {
  return Object.assign(document.createElement(tag), { textContent: text }, props);
}

function show(kind, ...children) {
  result.className = kind;
  result.replaceChildren(...children);
  result.hidden = false;
  postmark.setAttribute("class", kind);
  postmark.toggleAttribute("hidden", !["good", "bad", "part"].includes(kind));
}

async function lookup(name, type) {
  const url = `https://dns.google/resolve?${new URLSearchParams({ name, type })}`;
  const response = await fetch(url, { signal: AbortSignal.timeout(8000) });
  if (!response.ok) throw new Error(`DNS service answered ${response.status}`);
  const reply = await response.json();
  if (reply.Status === 3) return null;
  if (reply.Status !== 0) throw new Error(`DNS status ${reply.Status}`);
  return (reply.Answer ?? []).filter((a) => a.type === 16).map((a) => a.data.replaceAll('" "', "").replace(/^"|"$/g, ""));
}

function toDomain(text) {
  try {
    const host = new URL(text.includes("://") ? text : `https://${text}`).hostname;
    return /^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(host) ? collegeDomain(host) : null;
  } catch {
    return null;
  }
}

function findColleges(text) {
  const words = text.toLowerCase().split(/[\s,.]+/).filter(Boolean);
  const exact = colleges.filter((c) => c.name.toLowerCase() === text.toLowerCase());
  return exact.length ? exact : colleges.filter((c) => words.every((w) => `${c.name} ${c.domain}`.toLowerCase().includes(w)));
}

function messageFor(domain, [, , , problem, fix]) {
  return `Subject: Scammers can fake email from ${domain}

Hello,

I checked the public email settings for ${domain}, and ${problem}. Scammers could send fake fee or admission emails that appear to come from the college.

How to fix it:
${typeof fix === "function" ? fix(domain) : fix}

You can check the result here:
${location.origin}${location.pathname}?college=${domain}

Thank you`;
}

async function check(domain) {
  const run = ++latest;
  show("", el("p", `Checking ${domain}…`));
  let site, records;
  try {
    [site, records] = await Promise.all([lookup(domain, "TXT"), lookup(`_dmarc.${domain}`, "TXT")]);
  } catch {
    if (run === latest) show("", el("h2", "Couldn’t check this college"), el("p", "The lookup didn’t go through. Check your internet connection, then try again."));
    return;
  }
  if (run !== latest) return; // a newer search has replaced this one
  if (site === null) {
    show("", el("h2", `${domain} doesn’t exist`), el("p", "Check the spelling, or copy the address from your college’s website."));
    return;
  }

  const answer = ANSWERS[verdict(records ?? [])];
  const [kind, title, explain, problem] = answer;
  const who = el("p", domain);
  collegesReady.then(() => {
    const name = colleges.find((c) => c.domain === domain)?.name;
    if (name) who.textContent = `${name} (${domain})`;
  });
  const found = el("div", "");
  found.append(el("h2", title), who, el("p", explain(domain)));
  const rules = (records ?? []).filter((r) => /^v\s*=\s*DMARC1/i.test(r));
  found.append(...rules.map((r) => el("code", r, { translate: false })));
  const fixIt = el("div", "", { className: "fix" });
  if (problem) {
    const text = el("textarea", "", { id: "message", readOnly: true, rows: 9, value: messageFor(domain, answer) });
    const copy = el("button", "Copy message", { type: "button" });
    copy.addEventListener("click", async () => {
      text.select();
      try {
        await navigator.clipboard.writeText(text.value);
        copy.textContent = "Message copied";
      } catch {
        copy.textContent = "Text selected, now copy it";
      }
    });
    fixIt.append(el("label", "Ask your college’s IT team to fix it", { htmlFor: "message" }), text, copy);
  }
  show(kind, ...(problem ? [found, fixIt] : [found]));
}

async function search(text) {
  text = text.trim();
  const domain = /\s/.test(text) ? null : toDomain(text);
  if (domain) return check(domain);
  const run = ++latest;
  show("", el("p", "Searching the college list…"));
  await collegesReady;
  if (run !== latest) return;
  if (!colleges.length) {
    show("", el("h2", "Couldn’t load the college list"), el("p", "Type the college’s website instead, like srmap.edu.in."));
    return;
  }
  const found = findColleges(text);
  if (new Set(found.map((c) => c.domain)).size === 1) return check(found[0].domain);
  if (!found.length) {
    show("", el("h2", "No college found"), el("p", "Try fewer words, or type the college’s website, like srmap.edu.in."));
    return;
  }
  const list = el("ul", "", { className: "choices" });
  for (const c of found.slice(0, 10)) {
    const item = el("li", "");
    const link = el("a", "", { href: `?college=${encodeURIComponent(c.domain)}` });
    link.append(el("strong", c.name), el("span", c.domain));
    item.append(link);
    list.append(item);
  }
  const more = found.length > 10 ? ` Showing 10 of ${found.length}, so add another word to narrow it down.` : "";
  show("", el("h2", "Which college?"), el("p", `Pick yours.${more}`), list);
}

function fromAddress() {
  const text = new URLSearchParams(location.search).get("college") ?? "";
  input.value = text;
  if (text.trim()) return search(text);
  latest++;
  result.hidden = true;
  postmark.toggleAttribute("hidden", true);
}

async function showTotals() {
  const intro = $("totals-intro");
  try {
    const t = await (await fetch("summary.json")).json();
    const number = new Intl.NumberFormat("en-IN");
    const day = new Intl.DateTimeFormat("en-IN", { dateStyle: "long" }).format(new Date(`${t.date}T00:00`));
    intro.textContent = `On ${day} we checked ${number.format(t.reserved.colleges)} college and university email domains reserved for education, such as .ac.in and .edu.in.`;
    for (const [label, count, kind] of [["Protected", t.reserved.protected, "good"], ["Partly protected", t.reserved.partial, ""], ["Not protected", t.reserved.unprotected, "bad"]]) {
      const row = $("totals").tBodies[0].insertRow();
      row.append(el("th", label, { scope: "row" }));
      const bar = el("div", "", { className: `bar ${kind}` });
      bar.style.width = `${(100 * count) / t.reserved.colleges}%`;
      row.insertCell().append(bar);
      row.append(el("td", `${number.format(count)} (${Math.round((100 * count) / t.reserved.colleges)}%)`, { className: "count" }));
    }
    $("totals-all").textContent = `Counting addresses like .com and .org too, ${number.format(t.all.unprotected)} of ${number.format(t.all.colleges)} aren’t protected. Some of those addresses may have changed owners.`;
    $("totals").hidden = false;
  } catch {
    intro.textContent = "The totals didn’t load. Reload the page to try again.";
  }
}

// The full list has thousands of names, so only offer the ones that match.
input.addEventListener("input", () => {
  const found = input.value.trim().length < 3 ? [] : findColleges(input.value.trim()).slice(0, 20);
  $("colleges").replaceChildren(...found.map((c) => el("option", "", { value: c.name })));
});
form.addEventListener("submit", (event) => {
  event.preventDefault();
  history.pushState(null, "", `?college=${encodeURIComponent(input.value.trim())}`);
  if (matchMedia("(pointer: coarse)").matches) input.blur(); // closes the phone keyboard so it doesn’t cover the answer
  search(input.value);
});
addEventListener("popstate", fromAddress);

showTotals();
fromAddress();
