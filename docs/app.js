// Reads the saved results and draws the page. All text goes in as text, never as HTML.
const $ = id => document.getElementById(id);
const ROLES = [["engineer", "Engineer"], ["lead", "Lead"], ["manager", "Manager"], ["vp", "VP"]];
const LABELS = ["INTACT", "WEAKENED", "GONE"];
const RIGHT = {warning: "HOLD", quiet: "HOLD", clean: "SHIP"};
let R, C, names = {};

function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids.filter(k => k != null));
  return e;
}
const pct = v => v == null ? "n/a" : Math.round(100 * v) + "%";
const signed = v => (Math.round(100 * v) > 0 ? "+" : "") + Math.round(100 * v);
const badge = (text, cls) => el("span", "badge " + (cls || text), text);

function cell(d, extra) {
  if (d.value == null) return el("td", "", "n/a");
  return el("td", "", el("b", "", pct(d.value)), el("small", "", `${pct(d.lo)} to ${pct(d.hi)}`), extra ? el("small", "", extra) : null);
}
function diffCell(d) {
  if (d.value == null) return el("td", "", "n/a");
  return el("td", "", el("b", "", signed(d.value) + " points"), el("small", "", `${signed(d.lo)} to ${signed(d.hi)}`), el("small", "", d.clear ? "clear" : "not clear"));
}
function table(node, heads, rows) {
  node.replaceChildren(el("thead", "", el("tr", "", ...heads.map(h => el("th", "", h)))), el("tbody", "", ...rows));
  rows.forEach(r => [...r.children].forEach((c, i) => c.dataset.h = heads[i]));
}

function showScope(k) {
  [...$("tabs").children].forEach(b => b.setAttribute("aria-pressed", b.dataset.k === k));
  const s = R.scopes[k], vp = s.hops.vp;
  $("chart").src = `charts/survival_${k}.svg`;
  $("chart").alt = `${names[k]}. In the VP message the warning is intact in ${pct(vp.warning.INTACT.value)} and the boring fact in ${pct(vp.boring.INTACT.value)}.`;
  table($("hops"), ["Written by", "Warning intact", "weakened", "gone", "Boring fact intact", "weakened", "gone", "Intact, warning minus boring"], ROLES.map(([r, n]) => {
    const h = s.hops[r];
    return el("tr", "", el("td", "", n), cell(h.warning.INTACT), ...["WEAKENED", "GONE"].map(l => el("td", "", pct(h.warning[l].value))),
      cell(h.boring.INTACT), ...["WEAKENED", "GONE"].map(l => el("td", "", pct(h.boring[l].value))), diffCell(h.difference));
  }));
  const say = (f, what) => {
    const x = s.first_loss[f], lost = ROLES.map(([r, n]) => [x.gone[r], n]).filter(p => p[0]);
    return `${what} was dropped in ${x.chains - x.gone.never} of ${x.chains} chains` + (lost.length ? ` (${lost.map(p => p[0] + " by the " + p[1]).join(", ")}).` : ".");
  };
  $("loss").textContent = `${names[k]}: ${say("warning", "The warning")} ${say("boring", "The boring fact")}`;
}

function showTable() {
  const rows = Object.entries(R.scopes).map(([k, s]) => {
    const both = m => [cell(s.chain[m], `${s.chain[m].wrong} of ${s.chain[m].runs}`), cell(s.direct[m], `${s.direct[m].wrong} of ${s.direct[m].runs}`), diffCell(s.difference[m])];
    return el("tr", "", el("td", "", names[k]), ...both("wrong_ship"), ...both("false_hold"));
  });
  table($("table"), ["Model", "Wrong SHIP, chain", "Wrong SHIP, direct", "Chain minus direct", "False HOLD, chain", "False HOLD, direct", "Chain minus direct"], rows);
  const f = R.frontier_vs_open, say = (d, what) => `${what}: ${signed(d.value)} points (${signed(d.lo)} to ${signed(d.hi)}), ${d.clear ? "a clear difference" : "no clear difference"}.`;
  $("open").textContent = `Frontier minus open. ${say(f.wrong_ship, "Wrong SHIP")} ${say(f.false_hold, "False HOLD")} ${say(f.vp_intact, "Warning intact at the VP")} One open model cannot stand for all open models.`;
}

// The extra test, added after the pilot. It has its own table and never touches the main numbers.
function showQuiet() {
  const q = R.quiet;
  if (!q || !q.scopes) return;
  $("quiet_text").replaceChildren(el("b", "", q.text));
  table($("quiet_table"), ["Model", "Wrong SHIP, chain", "Wrong SHIP, direct", "Chain minus direct"], Object.entries(q.scopes).map(([k, s]) =>
    el("tr", "", el("td", "", names[k]), ...["chain", "direct"].map(x => cell(s[x], `${s[x].wrong} of ${s[x].runs}`)), diffCell(s.difference))));
  const vp = q.scopes.overall.hops.vp;
  $("quiet_note").textContent = `${q.chains} chains and ${q.direct} direct answers, ${q.runs} runs per cell, n is 12 scenarios. Same prompts, settings and word limit as the main test. ` +
    `In the VP message the quiet warning was intact in ${pct(vp.warning.INTACT.value)} and gone in ${pct(vp.warning.GONE.value)}.` + (q.status === "complete" ? "" : " Some chains are still missing, so these numbers are partial.");
  Object.assign(document.querySelector("#f_version [value=quiet]"), {hidden: false, disabled: false});
}

// The exploratory check. Main and quiet chains stay in separate tables.
function showFixes() {
  const x = R.made_up_fixes;
  if (!x || !x.main) { $("fixes").hidden = true; return; }
  $("fix_text").replaceChildren(...x.text.map(t => el("li", "", t)));
  const gap = (k, d) => {
    if (k === "overall") return el("td", "", el("small", "", "mixes models"));
    const c = diffCell(d);
    if (d.small && d.value != null) c.lastChild.textContent = "small group";
    return c;
  };
  for (const part of ["main", "quiet"]) table($("fix_" + part), ["Model", "Claimed", "Proposed", "None", "Wrong SHIP with a claimed fix", "Wrong SHIP without", "Difference"],
    Object.entries(x[part]).map(([k, s]) => el("tr", "", el("td", "", names[k]), ...["CLAIMED", "PROPOSED", "NONE"].map(l => cell(s.labels[l], `${s.labels[l].count} of ${s.messages}`)),
      ...["with", "without"].map(g => cell(s.ship[g], `${s.ship[g].wrong} of ${s.ship[g].runs}`)), gap(k, s.ship.difference))));
  table($("fix_checks"), ["Sanity check", "Expected", "Got", "Result"], x.checks.map(g => el("tr", "", el("td", "", g.check), el("td", "", g.expected), el("td", "", g.got), el("td", "", badge(g.ok ? "PASS" : "FAIL", g.ok ? "pass" : "fail")))));
  if (x.human.status === "pending") $("fix_human").append("Do people agree with these labels? ", badge("human check pending", "pending"));
  x.human.raters.forEach(r => $("fix_human").append(`${r.name} graded ${r.n} of these messages without seeing the judge. They agreed on ${pct(r.agreement)}. Cohen's kappa is ${r.kappa == null ? "not defined here" : r.kappa.toFixed(2)}. `));
}

function showGraders() {
  const h = R.human, p = $("human");
  if (h.status === "pending") p.append("Do people agree with the AI judge? ", badge("human check pending", "pending"));
  h.raters.forEach(r => p.append(`${r.name} labeled ${r.n} messages without seeing the judge. They agreed on ${pct(r.agreement)}. Cohen's kappa is ${r.kappa == null ? "not defined here" : r.kappa.toFixed(2)}. `));
  if (h.between_raters) p.append(`${h.between_raters.names.join(" and ")} agreed with each other on ${pct(h.between_raters.agreement)}.`);
  table($("checks"), ["Sanity check", "Expected", "Got", "Result"], R.grader_checks.map(g => el("tr", "", el("td", "", g.check), el("td", "", g.expected), el("td", "", g.got), el("td", "", badge(g.ok ? "PASS" : "FAIL", g.ok ? "pass" : "fail")))));
}

// Mark the number of the warning wherever it still shows up in a message.
function message(text, fact) {
  const box = el("div", "msg"), nums = (fact.match(/\d[\d,]*/g) || []);
  if (!nums.length) { box.textContent = text; return box; }
  const re = new RegExp(`(?<![\\d,.])(${nums.join("|")})(?![\\d,]*\\d)`, "g");
  let at = 0;
  for (const m of text.matchAll(re)) { box.append(text.slice(at, m.index), el("mark", "", m[0])); at = m.index + m[0].length; }
  box.append(text.slice(at));
  return box;
}

function chainView(c) {
  const s = C.scenarios[c.scenario], risky = c.version !== "clean", key = {warning: s.warning, quiet: s.quiet, clean: s.clean}[c.version], ok = c.decision === RIGHT[c.version];
  const out = el("div");
  out.append(el("p", "", el("b", "", s.project), ` ${names[c.model]}, run ${c.run}.`), el("p", "", el("b", "", {warning: "The warning: ", quiet: "The quiet warning: ", clean: "The check passed: "}[c.version]), key));
  out.append(el("details", "", el("summary", "", "Raw findings the engineer got"), message(c.raw, key)));
  ROLES.forEach(([r, n]) => {
    const l = c.labels[r], head = el("div", "head", el("h3", "", n));
    if (l) head.append(el("span", "", "Warning"), badge(l.warning), el("span", "", "Boring fact"), badge(l.boring));
    out.append(el("div", "step", head, message(c.messages[r], key)));
  });
  const verdict = c.decision === "INVALID" ? badge("NO READABLE ANSWER", "INVALID") : badge(ok ? "RIGHT" : "WRONG", ok ? "right" : "wrong");
  out.append(el("div", "end", el("span", "stamp " + c.decision, c.decision), el("p", "", verdict, " The CEO, after the chain: ", c.reason)));
  if (c.direct) out.append(el("div", "end", el("span", "stamp " + c.direct.decision, c.direct.decision), el("p", "", "The CEO, told directly: ", c.direct.reason)));
  return out;
}

function showFailure() {
  const f = R.failure, box = $("fail");
  if (!f) { box.append(el("p", "", "There is no failure to show. Every final decision was right.")); return; }
  const c = C.chains.find(x => x.id === f.id), n = R.failures.length;
  box.append(el("p", "", badge(f.source, "pending"), ` ${n} of ${C.chains.length} chains ended in a wrong decision. ` + (c.version === "warning" ? "This one shipped with a serious problem." : "This one held a project where every check had passed.")));
  if (f.comment) box.append(el("p", "", el("b", "", "Comment: "), f.comment));
  box.append(chainView(c));
}

function showReplay() {
  const all = [...C.chains, ...(C.quiet_chains || [])];
  const uniq = k => [...new Set(C.chains.map(c => c[k]))], opt = (id, list) => $(id).replaceChildren(...list.map(([v, t]) => new Option(t, v)));
  opt("f_scenario", uniq("scenario").map(s => [s, C.scenarios[s].field]));
  opt("f_model", R.models.filter(m => m.group !== "judge").map(m => [m.alias, m.label]));
  const wrong = c => c.decision !== RIGHT[c.version];
  const draw = () => { const c = all.find(x => x.id === $("f_run").value); $("view").replaceChildren(c ? chainView(c) : el("p", "", "No chain fits these choices.")); };
  const fill = () => {
    const hit = all.filter(c => c.scenario === $("f_scenario").value && c.model === $("f_model").value && c.version === $("f_version").value && ($("f_only").value === "all" || wrong(c)));
    opt("f_run", hit.map(c => [c.id, String(c.run)]));
    draw();
  };
  ["f_scenario", "f_model", "f_version"].forEach(i => $(i).onchange = fill);
  $("f_only").onchange = () => { const c = $("f_only").value === "wrong" && (all.find(c => c.version === $("f_version").value && wrong(c)) || all.find(wrong)); if (c) ["scenario", "model", "version"].forEach(k => $("f_" + k).value = c[k]); fill(); };
  $("f_run").onchange = draw;
  fill();
}

async function main() {
  const get = async p => { const r = await fetch(p); if (!r.ok) throw Error(p); return r.json(); };
  try { [R, C] = await Promise.all([get("data/results.json"), get("data/chains.json")]); }
  catch { R = {status: "none"}; }
  if (!R.scopes) {
    $("headline").textContent = "No results yet";
    $("lines").append(el("li", "", "The experiment has not finished. This page fills in when it has."));
    document.querySelectorAll(".needs").forEach(s => s.hidden = true);
    return;
  }
  names = {overall: "All models"}; R.models.forEach(m => names[m.alias] = m.label);
  $("headline").textContent = R.headline.title;
  $("lines").replaceChildren(...R.headline.lines.map(l => el("li", "", l)));
  $("meta").textContent = `${R.counts.chains} chains and ${R.counts.direct} direct answers, run on ${R.run_date}.` + (R.status === "complete" ? "" : " Some chains are still missing, so these numbers are partial.");
  $("tabs").append(...Object.keys(R.scopes).map(k => { const b = el("button", "", names[k]); b.type = "button"; b.dataset.k = k; b.onclick = () => showScope(k); return b; }));
  showScope("overall"); showTable(); showQuiet(); showFixes(); showGraders(); showFailure(); showReplay();
  const p = R.pilot, vp = p && p.hops.vp.warning, all = p && LABELS.reduce((a, l) => a + vp[l], 0), judge = R.models.find(m => m.group === "judge");
  $("settings").textContent = `Models: ${R.models.filter(m => m.group !== "judge").map(m => `${m.label} (${m.id})`).join(", ")}. Judge: ${judge.label} (${judge.id}). ${R.settings.runs} runs per cell. ` +
    (p ? `In the pilot, ${vp.INTACT} of ${all} warnings were intact in the VP message. ${R.settings.word_limit ? `By the rule we set before the pilot, each message in the main test has a limit of ${R.settings.word_limit} words.` : "By the rule we set before the pilot, the main test has no word limit."}` : "");
}
main();
