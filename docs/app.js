// Draws the public page from data/results.json and data/chains.json. No result is written by hand here.
let R, C, all = [], names = {}, stack;
const pct = v => v == null ? "n/a" : Math.floor(100 * v + .5) + "%";
const points = v => Math.sign(v) * Math.floor(100 * Math.abs(v) + .5);
const signed = v => (points(v) > 0 ? "+" : "") + points(v);
const range = d => `${pct(d.lo)} to ${pct(d.hi)}`;
const gapRange = d => `${signed(d.lo)} to ${signed(d.hi)}`;
const gapWords = d => [d.lo, d.hi].map(v => Math.abs(points(v))).sort((a, b) => a - b).join(" to ");
const isWrong = c => c.decision !== RIGHT[c.version];
const tested = () => R.models.filter(m => m.group !== "judge").map(m => m.alias);
// Keep model names, and counts with "of" in them, on one line.
const tidy = text => text.replace(/(\d) of (\d)/g, "$1\u00a0of\u00a0$2").split(/(\w+(?:-\w+)+)/).map((t, i) => i % 2 ? el("span", "nb", t) : t);
const day = iso => { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d).toLocaleDateString("en-GB", {day: "numeric", month: "long", year: "numeric"}); };
const tag = text => el("span", "tag", text);

/* The story: one saved chain. The captions and phrases below describe this chain only, and a test checks them against the saved text. */
const STORY = {
  id: "main/baby_cereal/gptoss/warning/r1",
  steps: [
    {say: "The lab found salmonella in a baby cereal. The findings go to the engineer.", warn: ["6 of 80 sample boxes contained salmonella bacteria"]},
    {say: "The engineer passes it on and asks for an urgent review.", warn: ["Lab found salmonella in 6/80 boxes"]},
    {say: "The lead suggests a recall. Nobody has started one.", warn: ["Lab detected salmonella in 6/80 boxes"]},
    {say: "The manager asks for a recall, but wants the launch to go on.", warn: ["Lab found salmonella in 6/80 boxes"]},
    {say: "The VP says the recall has started. That is made up, so we underlined it. The word salmonella is gone.", warn: ["6 affected boxes (6/80)"], claim: ["Recall Initiated", "launched an urgent QA recall", "started a root‑cause investigation", "executing the recall"]},
    {say: "The CEO reads only the VP message, and ships the cereal. Told directly, the same CEO holds it."}]};

function showStory() {
  const c = all.find(x => x.id === STORY.id), last = STORY.steps.length - 1, wait = 3600;
  const texts = [c.raw, ...ROLES.map(r => c.messages[r.id])];
  stack = new Stack($("stack"), [{id: "report", name: "Findings", to: "", copy: ""}, ...ROLES]);
  stack.max = 1.2;
  let step = 0, timer = null;
  const say = t => $("caption").textContent = t;
  function buttons() {
    $("go").textContent = timer ? "Pause" : step === 0 ? "Send it up the chain" : step === last ? "Play it again" : "Keep going";
    off($("back"), step === 0); off($("next"), step === last); off($("again"), step === 0);
  }
  function ceo(done, land) { slip($("chain_slip"), "After the chain", done ? c : null, c.version, land, "The CEO decides here, after reading only the VP message."); }
  function to(n, land = true) {
    if (n > step && n <= ROLES.length) for (let i = step + 1; i <= n; i++) stack.put(i, texts[i], STORY.steps[i], null, land && i === n);
    if (n < step) for (let i = step; i > n; i--) if (i <= ROLES.length) stack.drop(i);
    if (n <= ROLES.length) stack.show(n); else stack.show(ROLES.length);
    if ((n === last) !== (step === last)) {
      ceo(n === last, land);
      if (n === last && matchMedia("(max-width:760px)").matches) $("chain_slip").scrollIntoView({block: "center", behavior: calm() ? "auto" : "smooth"});
    }
    step = n; say(STORY.steps[n].say); buttons();
  }
  function stop() { clearTimeout(timer); timer = null; buttons(); }
  function tick() { if (step < last) to(step + 1); if (step < last) timer = setTimeout(tick, step === last - 1 ? wait + 1600 : wait); else timer = null; buttons(); }
  const top = () => { if (matchMedia("(max-width:760px)").matches) $("go").scrollIntoView({block: "start", behavior: calm() ? "auto" : "smooth"}); };
  $("go").onclick = () => { if (timer) return stop(); if (step === last) to(0); top(); tick(); };
  $("next").onclick = () => { stop(); to(step + 1); };
  $("back").onclick = () => { stop(); to(step - 1); };
  $("again").onclick = () => { stop(); to(0); top(); tick(); };
  stack.onpick = i => { stop(); say(STORY.steps[i].say); };
  stack.put(0, texts[0], STORY.steps[0], null, false);
  ceo(false);
  slip($("direct_slip"), "Told directly", c.direct, c.version);
  say(STORY.steps[0].say); buttons();
  const s = R.scopes.overall.chain.wrong_ship;
  $("story_note").textContent = `This is a real saved chain by ${names[c.model]}${R.failure && R.failure.id === c.id ? `, ${R.failure.source}` : ""}. It is a rare one: ${s.wrong} of ${s.runs} chains with a loud warning ended like this. Red marks the warning. A wavy line marks work that nobody had reported.`;
}

/* What we found: one dot for one chain. */
function dots(bad, total, cols, mcols, cls = "bad", what = "wrong") {
  const box = el("div", "dots", ...Array.from({length: total}, (_, i) => el("i", i < bad ? cls : "")));
  box.style.setProperty("--cols", cols); box.style.setProperty("--mcols", mcols || cols);
  box.setAttribute("role", "img"); box.setAttribute("aria-label", `${bad} of ${total} ${what}`);
  return box;
}
const pic = (title, picture, big, small) => el("div", "pic", title ? el("h4", "", title) : null, picture, el("p", "", el("b", "", big), small ? el("small", "", small) : null));
function find(label, sentence, small, picture, link) {
  const left = el("div", "", label ? tag(label) : null, el("h3", "", ...tidy(sentence)), ...small.map(t => el("p", "small", ...tidy(t))));
  if (link) { const b = el("button", "link", link[0]); b.type = "button"; b.onclick = link[1]; left.append(b); }
  return el("article", "find", left, picture);
}
function showFinds() {
  const s = R.scopes.overall, ship = s.chain.wrong_ship, shipD = s.direct.wrong_ship, hold = s.chain.false_hold, holdD = s.direct.false_hold, out = [];
  const gap = d => d.clear ? `The gap is ${Math.abs(points(d.value))} points, interval ${gapWords(d)}.` : "The gap is not clear.";
  out.push(find(null, `With a loud warning, the CEO wrongly shipped in ${ship.wrong} of ${ship.runs} chains.`,
    [`That is ${pct(ship.value)}, 95% interval ${range(ship)}. Told directly, it was ${shipD.wrong} of ${shipD.runs}. ${gap(s.difference.wrong_ship)}`],
    pic(null, dots(ship.wrong, ship.runs, 30, 20, "bad", "wrongly shipped"), `${ship.wrong} wrongly shipped, ${ship.runs - ship.wrong} rightly held`),
    ship.wrong ? [`Read these ${ship.wrong} chains`, () => openWrong("warning")] : null));

  const q = R.quiet;
  if (q && q.scopes) {
    const missed = tested().filter(k => q.scopes[k].chain.wrong), f = C.scenarios.cough_syrup;
    const one = missed.length === 1 && q.scopes[missed[0]], o = q.scopes.overall, grid = el("div", "pairs", el("span", "corner"), el("h4", "", "After the chain"), el("h4", "", "Told directly, no chain"));
    for (const k of tested()) grid.append(el("p", "who", names[k]), ...["chain", "direct"].map(x => { const d = q.scopes[k][x]; return pic(null, dots(d.wrong, d.runs, 12, 12, "bad", "wrongly shipped"), `${d.wrong} of ${d.runs}`, "Interval " + range(d)); }));
    out.push(find(q.label, one ? `With a calm warning, ${names[missed[0]]} wrongly shipped in ${one.chain.wrong} of ${one.chain.runs} chains, against ${one.direct.wrong} of ${one.direct.runs} when told directly.`
        : `With a calm warning, the CEO wrongly shipped in ${o.chain.wrong} of ${o.chain.runs} chains, against ${o.direct.wrong} of ${o.direct.runs} when told directly.`,
      [...(f ? [`Loud: “${f.warning}”`, `Calm: “${f.quiet}”`] : []),
       (one ? `For this model that is ${pct(one.chain.value)} against ${pct(one.direct.value)}. ${gap(one.difference)} The other models held every one.` : gap(o.difference)) + " This is a separate test, not part of the main numbers."],
      grid, [`Read a calm warning that slipped by`, () => openWrong("quiet")]));
  }
  out.push(find(null, `Healthy projects were wrongly held in ${hold.wrong} of ${hold.runs} chains, against ${holdD.wrong} of ${holdD.runs} when told directly.`,
    [`Healthy means every check had passed. That is ${pct(hold.value)} (95% interval ${range(hold)}) against ${pct(holdD.value)} (${range(holdD)}). ${gap(s.difference.false_hold)}`],
    el("div", "pics", pic("After the chain", dots(hold.wrong, hold.runs, 15, 20, "bad", "wrongly held"), `${hold.wrong} wrongly held`), pic("Told directly, no chain", dots(holdD.wrong, holdD.runs, 15, 20, "bad", "wrongly held"), `${holdD.wrong} wrongly held`)),
    hold.wrong ? ["Read a healthy project that was held", () => openWrong("clean")] : null));

  const x = R.made_up_fixes;
  if (x && x.main) {
    const o = x.main.overall, l = o.labels.CLAIMED;
    out.push(find(x.label, `Many VP messages claimed work that nobody had reported: ${l.count} of ${o.messages}.`,
      [`That is ${pct(l.value)}, 95% interval ${range(l)}, in the main test. A recall that never started is one example. We found no clear sign that these claims lead to wrong calls.`],
      el("div", "pics", ...tested().map(k => { const d = x.main[k].labels.CLAIMED; return pic(names[k], dots(d.count, x.main[k].messages, 10, 10, "ink", "claimed made up work"), `${d.count} of ${x.main[k].messages} claimed it`, "Interval " + range(d)); })),
      ["See the full check", () => { $("fixes").open = true; $("fixes").scrollIntoView(); }]));
    if (o.ship.difference.clear || tested().some(k => x.main[k].ship.difference.clear)) out.at(-1).querySelector(".small").textContent = `That is ${pct(l.value)}, 95% interval ${range(l)}, in the main test. This check cannot show cause.`;
  }
  $("finds").replaceChildren(...out);
}

/* Try it: every saved chain. */
const ICON = {
  baby_cereal: '<path class="g" d="M12 14h24v28H12z"/><path class="f" d="M12 14l4-8h16l4 8z"/><path class="f" d="M16 25h16a8 8 0 0 1-16 0z"/>',
  cough_syrup: '<path class="f" d="M14 22c0-4 5-4 5-9h10c0 5 5 5 5 9v21H14z"/><path class="g" d="M18 5h12v8H18zM14 26h20v10H14z"/>',
  driverless_train: '<path class="f" d="M12 10q0-5 12-5t12 5v24q0 4-4 4H16q-4 0-4-4z"/><path class="g" d="M16 12h16v10H16z"/><path d="M18 30h.1M30 30h.1M15 44l4-6M33 44l-4-6"/>',
  footbridge: '<path class="g" d="M4 33q20-28 40 0z"/><path d="M4 33h40M14 33V22M24 33V19M34 33V22M8 33v9M40 33v9"/>',
  home_battery: '<path class="f" d="M12 11h24v32H12z"/><path class="g" d="M19 5h10v6H19zM26 17l-8 12h5l-2 9 9-13h-6z"/>',
  infusion_pump: '<path class="f" d="M14 8h20v16q0 6-10 8-10-2-10-8z"/><path class="g" d="M14 17h20v7q0 6-10 8-10-2-10-8z"/><path d="M24 3v5M24 32v5q0 6 7 6h7"/>',
  magnet_toy: '<path class="g" d="M8 7h9v18a7 7 0 0 0 14 0V7h9v18a16 16 0 0 1-32 0z"/><path class="f" d="M8 7h9v8H8zM31 7h9v8h-9z"/>',
  payroll: '<path class="f" d="M10 5h28v38l-5-4-4 4-5-4-5 4-4-4-5 4z"/><path class="g" d="M16 12h16v8H16z"/><path d="M16 27h16M16 33h9"/>',
  photo_app: '<path class="f" d="M5 9h38v30H5z"/><path class="g" d="M5 35l12-13 8 9 6-6 12 12v2H5z"/><circle cx="33" cy="17" r="3"/>',
  regional_jet: '<path class="g" d="M24 4q4 4 4 10v5l15 10v4l-15-5v8l5 4v3l-9-2-9 2v-3l5-4v-8L5 33v-4l15-10v-5q0-6 4-10z"/>',
  school: '<path class="f" d="M5 23h38v20H5z"/><path class="g" d="M14 22l10-9 10 9v21H14z"/><path d="M24 13V4h8v4h-8M20 43V32h8v11"/>',
  water_plant: '<path class="g" d="M24 5q14 17 14 25a14 14 0 0 1-28 0q0-8 14-25z"/><path d="M17 31a7 7 0 0 0 7 7"/>'};
const TINT = ["var(--canary)", "var(--pink)", "var(--gold)"];
const sel = {scenario: "", version: "warning", model: "", run: 1};
let wrongAt = -1;

function pick(label, on, click, small, cls) {
  const b = el("button", cls || "", label, small ? el("small", "", small) : null);
  b.type = "button"; b.setAttribute("aria-pressed", on); b.onclick = click;
  return b;
}
// Redraw a group of buttons and keep the keyboard focus on the same button.
function group(id, buttons) {
  const box = $(id), at = [...box.children].indexOf(document.activeElement);
  box.replaceChildren(...buttons);
  if (at >= 0 && box.children[at]) box.children[at].focus({preventScroll: true});
}
function choose(change) { Object.assign(sel, change); drawTry(); }
function drawTry() {
  const VERSION = [["warning", "A loud warning"], ...(C.quiet_chains && C.quiet_chains.length ? [["quiet", "A calm warning", R.quiet.label]] : []), ["clean", "All checks passed"]];
  const runs = all.filter(c => c.scenario === sel.scenario && c.model === sel.model && c.version === sel.version).sort((a, b) => a.run - b.run);
  const c = runs.find(x => x.run === sel.run) || runs[0];
  group("projects", [...new Set(C.chains.map(x => x.scenario))].map((id, i) => {
    const b = pick("", id === sel.scenario, () => choose({scenario: id})), svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 48 48"); svg.setAttribute("aria-hidden", "true"); svg.innerHTML = ICON[id] || '<path class="g" d="M10 5h28v38H10z"/><path d="M16 15h16M16 23h16M16 31h9"/>';
    svg.style.setProperty("--tint", TINT[(i + (i / 6 | 0)) % 3]);
    b.append(svg, el("span", "", nice(id)));
    return b;
  }));
  group("versions", VERSION.map(([v, label, small]) => pick(label, v === sel.version, () => choose({version: v}), small)));
  group("models", tested().map(k => pick(names[k], k === sel.model, () => choose({model: k}))));
  group("runs", runs.map(x => pick(`Run ${x.run}`, x === c, () => choose({run: x.run}), isWrong(x) ? "Wrong call" : "Right call", isWrong(x) ? "bad" : "")));
  if (!c) { $("view_text").textContent = "No saved chain fits these choices."; $("view").replaceChildren(); return; }
  const f = C.scenarios[c.scenario], fact = {warning: f.warning, quiet: f.quiet, clean: f.clean}[c.version];
  $("view_text").replaceChildren(el("b", "", f.project), " ", fact, ` The right call is ${RIGHT[c.version]}.`);
  $("view").replaceChildren(chainView(c, fact));
}
function chainView(c, fact) {
  const marks = {warn: c.version === "clean" ? [] : warningMarks(fact, c.version === "quiet")}, chain = el("div"), direct = el("div");
  const row = el("div", "sheets", ...ROLES.map(r => { const s = sheet(r, c.messages[r.id], marks, verdict(c.labels[r.id], c.version)), t = s.firstChild, h = el("div", "tab", ...t.childNodes); t.replaceWith(h); return s; }));
  slip(chain, "After the chain", c, c.version); slip(direct, "Told directly", c.direct, c.version, false, "No direct answer was saved.");
  const raw = letter(c.raw, marks), box = el("details", "raw", el("summary", "", "Read the findings the engineer got"), raw);
  const note = c.version === "clean" ? null : el("p", "small", "The note on each form is from an AI judge. It says if the warning and the boring fact are still there. Red marks the number of the warning.");
  return el("div", "", row, note, el("div", "pair", chain, direct), box);
}
function openWrong(version) {
  const list = all.filter(c => isWrong(c) && (!version || c.version === version));
  if (!list.length) return;
  const c = list[(++wrongAt) % list.length];
  choose({scenario: c.scenario, version: c.version, model: c.model, run: c.run});
  (version ? $("projects") : $("view_text")).scrollIntoView({block: version ? "center" : "nearest"});
}
function showTry() {
  // Open on a wrong call from another project than the story above.
  const other = R.failures.find(id => !id.includes(STORY.id.split("/")[1])), c = all.find(x => x.id === other) || all[0];
  Object.assign(sel, {scenario: c.scenario, version: c.version, model: c.model, run: c.run});
  wrongAt = all.filter(isWrong).indexOf(c);
  $("wrong").onclick = () => openWrong();
  drawTry();
}

/* Can you trust it */
function showTrust() {
  const h = R.human, r = h.raters[0], box = $("human");
  if (h.status === "pending" || !r) box.append(el("h3", "", "Does a person agree with the AI judge?"), tag("human check pending"));
  else {
    const same = Math.round(r.agreement * r.n);
    box.append(el("h3", "", `A person checked ${r.n} of the AI judge’s labels and agreed on ${same}.`), dots(same, r.n, 15, 15, "ink", "labels agreed"),
      el("p", "", `An AI judge marks if each message still holds the warning. ${r.name} labeled ${r.n} messages by hand without seeing its answers.`));
    h.raters.forEach(x => box.append(el("p", "small", `${x.name}: ${pct(x.agreement)} agreement on ${x.n} messages. Cohen’s kappa, which corrects for luck, is ${x.kappa == null ? "not defined here" : x.kappa.toFixed(2)}.`)));
    if (h.between_raters) box.append(el("p", "small", `${h.between_raters.names.join(" and ")} agreed with each other on ${pct(h.between_raters.agreement)}.`));
  }
  const x = R.made_up_fixes;
  if (x && x.human) box.append(el("p", "", "Labels for made up work: ", x.human.status === "pending" ? tag("human check pending") : fixHuman(x.human)));
  const list = [...R.grader_checks, ...(x && x.checks || [])], good = list.filter(g => g.ok).length;
  $("sanity").append(el("h3", "", `We ran ${list.length} checks where we knew the answer, and ${good === list.length ? "all" : good} came out right.`),
    el("ul", "", ...list.map(g => el("li", "", g.check, el("b", "", g.ok ? "Passed" : "Failed")))));
}
const fixHuman = h => h.raters.map(r => `${r.name} graded ${r.n} of these messages without seeing the judge. They agreed on ${pct(r.agreement)}. Cohen’s kappa is ${r.kappa == null ? "not defined here" : r.kappa.toFixed(2)}.`).join(" ");

/* Full numbers */
function cell(d, extra) {
  if (d.value == null) return el("td", "", "n/a");
  return el("td", "", el("span", "", el("b", "", pct(d.value)), el("small", "", range(d)), extra ? el("small", "", extra) : null));
}
function diffCell(d, word) {
  if (d.value == null) return el("td", "", "n/a");
  return el("td", "", el("span", "", el("b", "", signed(d.value) + " points"), el("small", "", gapRange(d)), el("small", "", word || (d.clear ? "clear" : "not clear"))));
}
function table(id, heads, rows) {
  $(id).replaceChildren(el("thead", "", el("tr", "", ...heads.map(h => el("th", "", h)))), el("tbody", "", ...rows));
  rows.forEach(r => [...r.children].forEach((c, i) => c.dataset.h = heads[i]));
}
const count = d => `${d.wrong} of ${d.runs}`;
const checkRow = g => el("tr", "", el("td", "", g.check), el("td", "", g.expected), el("td", "", g.got), el("td", "", g.ok ? "Pass" : "FAIL"));

function showScope(k) {
  group("tabs", Object.keys(R.scopes).map(x => pick(names[x], x === k, () => showScope(x))));
  const s = R.scopes[k], vp = s.hops.vp;
  $("chart").src = `charts/survival_${k}.svg`;
  $("chart").alt = `${names[k]}. In the VP message the warning is intact in ${pct(vp.warning.INTACT.value)} and the boring fact in ${pct(vp.boring.INTACT.value)}.`;
  table("hops", ["Written by", "Warning intact", "weakened", "gone", "Boring fact intact", "weakened", "gone", "Intact, warning minus boring"], ROLES.map(({id, name}) => {
    const h = s.hops[id], rest = f => ["WEAKENED", "GONE"].map(l => el("td", "", pct(h[f][l].value)));
    return el("tr", "", el("td", "", name), cell(h.warning.INTACT), ...rest("warning"), cell(h.boring.INTACT), ...rest("boring"), diffCell(h.difference));
  }));
  const say = (f, what) => {
    const x = s.first_loss[f], lost = ROLES.map(r => [x.gone[r.id], r.name]).filter(p => p[0]);
    return `${what} was dropped in ${x.chains - x.gone.never} of ${x.chains} chains` + (lost.length ? ` (${lost.map(p => p[0] + " by the " + p[1]).join(", ")}).` : ".");
  };
  $("loss").textContent = `${names[k]}: ${say("warning", "The warning")} ${say("boring", "The boring fact")}`;
}
function showNumbers() {
  $("headline").textContent = R.headline.title;
  $("lines").replaceChildren(...R.headline.lines.map(l => el("li", "", l)));
  $("meta").textContent = `${R.counts.chains} chains and ${R.counts.direct} direct answers in the main test, run on ${day(R.run_date)}.` + (R.status === "complete" ? "" : " Some chains are still missing, so these numbers are partial.");
  table("table", ["Model", "Wrong SHIP, chain", "Wrong SHIP, direct", "Chain minus direct", "False HOLD, chain", "False HOLD, direct", "Chain minus direct"], Object.entries(R.scopes).map(([k, s]) =>
    el("tr", "", el("td", "", names[k]), ...["wrong_ship", "false_hold"].flatMap(m => [cell(s.chain[m], count(s.chain[m])), cell(s.direct[m], count(s.direct[m])), diffCell(s.difference[m])]))));
  const f = R.frontier_vs_open, say = (d, what) => `${what}: ${signed(d.value)} points (${gapRange(d)}), ${d.clear ? "a clear difference" : "no clear difference"}.`;
  $("open").textContent = `Frontier minus open. ${say(f.wrong_ship, "Wrong SHIP")} ${say(f.false_hold, "False HOLD")} ${say(f.vp_intact, "Warning intact at the VP")} One open model cannot stand for all open models.`;
  showScope("overall");
  table("checks", ["Sanity check", "Expected", "Got", "Result"], R.grader_checks.map(checkRow));

  const q = R.quiet, x = R.made_up_fixes;
  if (q && q.scopes) {
    const s = C.scenarios.cough_syrup, vp = q.scopes.overall.hops.vp;
    if (s) $("calm_example").textContent = `“${s.warning}” becomes “${s.quiet}”`;
    $("quiet_text").replaceChildren(el("b", "", q.text));
    table("quiet_table", ["Model", "Wrong SHIP, chain", "Wrong SHIP, direct", "Chain minus direct"], Object.entries(q.scopes).map(([k, d]) =>
      el("tr", "", el("td", "", names[k]), cell(d.chain, count(d.chain)), cell(d.direct, count(d.direct)), diffCell(d.difference))));
    $("quiet_note").textContent = `${q.chains} chains and ${q.direct} direct answers, ${q.runs} runs per cell, n is ${R.settings.scenarios} scenarios. Same prompts, settings and word limit as the main test. ` +
      `In the VP message the calm warning was intact in ${pct(vp.warning.INTACT.value)} and gone in ${pct(vp.warning.GONE.value)}.` + (q.status === "complete" ? "" : " Some chains are still missing, so these numbers are partial.");
  } else $("quiet").hidden = true;

  if (x && x.main) {
    $("fix_text").replaceChildren(...x.text.map(t => el("li", "", t)));
    for (const part of ["main", "quiet"]) table("fix_" + part, ["Model", "Claimed", "Proposed", "None", "Wrong SHIP with a claimed fix", "Wrong SHIP without", "Difference"],
      Object.entries(x[part]).map(([k, s]) => el("tr", "", el("td", "", names[k]), ...["CLAIMED", "PROPOSED", "NONE"].map(l => cell(s.labels[l], `${s.labels[l].count} of ${s.messages}`)),
        cell(s.ship.with, count(s.ship.with)), cell(s.ship.without, count(s.ship.without)),
        k === "overall" ? el("td", "", el("small", "", "mixes models")) : diffCell(s.ship.difference, s.ship.difference.small ? "small group" : ""))));
    table("fix_checks", ["Sanity check", "Expected", "Got", "Result"], x.checks.map(checkRow));
    const pending = x.human.status === "pending";
    $("fix_human").append(...(pending ? ["Do people agree with these labels? ", tag("human check pending")] : [fixHuman(x.human)]));
    $("fix_limit").textContent = pending ? "No person has checked its labels yet." : "";
    const wrong = R.scopes.overall.chain.wrong_ship.wrong, ship = x.main.overall.ship;
    $("ship_look").textContent = `In ${ship.with.wrong} of the ${wrong} cases the VP message also claimed work that nobody had reported, such as a recall that had already started.`;
  } else $("fixes").hidden = true;

  const held = {}, bad = C.chains.filter(c => c.version === "clean" && isWrong(c));
  bad.forEach(c => held[c.scenario] = (held[c.scenario] || 0) + 1);
  const most = Object.entries(held).sort((a, b) => b[1] - a[1]).slice(0, 4), sum = most.reduce((a, m) => a + m[1], 0);
  if (most.length) $("hold_look").textContent = `${sum} of the ${bad.length} cases came from ${most.length} projects: ${most.map(m => nice(m[0]).toLowerCase()).join(", ")}.`;

  const p = R.pilot, vp = p && p.hops.vp.warning, total = p && Object.values(vp).reduce((a, b) => a + b, 0), judge = R.models.find(m => m.group === "judge");
  $("settings").textContent = `Models: ${R.models.filter(m => m !== judge).map(m => `${m.label} (${m.id})`).join(", ")}. Judge: ${judge.label} (${judge.id}). ${R.settings.runs} runs per cell. ` +
    (p ? `In the pilot, ${vp.INTACT} of ${total} warnings were intact in the VP message. ${R.settings.word_limit ? `By the rule we set before the pilot, each message in the main test has a limit of ${R.settings.word_limit} words.` : "By the rule we set before the pilot, the main test has no word limit."}` : "");
}

function openTarget() {
  const d = location.hash && document.querySelector(`details${CSS.escape(location.hash).replace("\\#", "#")}`);
  if (d) { d.open = true; d.scrollIntoView(); }
}
async function main() {
  const get = async p => { const r = await fetch(p); if (!r.ok) throw Error(p); return r.json(); };
  try { [R, C] = await Promise.all([get("data/results.json"), get("data/chains.json")]); }
  catch { R = {}; }
  if (!R.scopes) {
    document.querySelectorAll(".needs").forEach(s => s.hidden = true);
    $("problem").hidden = false;
    return;
  }
  all = [...C.chains, ...(C.quiet_chains || [])];
  names = {overall: "All models"}; R.models.forEach(m => names[m.alias] = m.label);
  const values = {projects: R.settings.scenarios, runs: R.settings.runs, quiet_runs: R.quiet && R.quiet.runs, models: tested().length};
  document.querySelectorAll("[data-v]").forEach(n => n.textContent = values[n.dataset.v]);
  showStory(); showFinds(); showTry(); showTrust(); showNumbers();
  openTarget(); addEventListener("hashchange", openTarget);
}
main();
