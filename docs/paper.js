// Shared by the site and the live demo. All model text goes in as text, never as HTML.
const $ = id => document.getElementById(id);
const ROLES = [
  {id: "engineer", name: "Engineer", to: "Lead", copy: "White copy"},
  {id: "lead", name: "Lead", to: "Manager", copy: "Canary copy"},
  {id: "manager", name: "Manager", to: "VP", copy: "Pink copy"},
  {id: "vp", name: "VP", to: "CEO", copy: "Goldenrod copy"}];
const RIGHT = {warning: "HOLD", quiet: "HOLD", clean: "SHIP"};
const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids.filter(k => k != null));
  return e;
}
const nice = id => (id[0].toUpperCase() + id.slice(1)).replaceAll("_", " ");
const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// Patterns that find the warning inside a message: "6 of 80", "6/80", "7.5%", and for a calm
// warning also the other side of the count.
function warningMarks(fact, both) {
  const m = /(\d[\d,]*) of (?:the )?(\d[\d,]*)/.exec(fact || "");
  if (!m) return [];
  const [a, b] = [m[1], m[2]].map(x => +x.replaceAll(",", "")), out = [];
  for (const n of both ? [a, b - a] : [a]) {
    const num = x => `(?:${x}|${x.toLocaleString("en-US").replace(",", "[,\\s]")})`, share = 100 * n / b;
    out.push(new RegExp(`(?<![\\d,.])${num(n)}(?:\\s*/\\s*|\\s+(?:out )?of\\s+(?:the |all |its |our )?)${num(b)}(?![\\d,]*\\d)`, "g"));
    for (const p of new Set([share.toFixed(0), share.toFixed(1)])) if (Math.abs(p - share) < .5) out.push(new RegExp(`(?<![\\d,.])${esc(p)}\\s?%`, "g"));
  }
  return out;
}

// Turn one line into text, with the warning in red and made up work underlined.
function paint(text, marks = {}) {
  const hits = [];
  for (const [tag, list] of [["mark", marks.warn], ["u", marks.claim]])
    for (const p of list || []) for (const m of text.matchAll(p instanceof RegExp ? p : new RegExp(esc(p), "g"))) hits.push([m.index, m.index + m[0].length, tag]);
  hits.sort((x, y) => x[0] - y[0] || y[1] - x[1]);
  const out = [];
  let at = 0;
  for (const [from, to, tag] of hits) {
    if (from < at) continue;
    out.push(text.slice(at, from), el(tag, tag === "mark" && to - from < 25 ? "nb" : "", text.slice(from, to)));
    at = to;
  }
  return [...out, text.slice(at)];
}
function line(text, marks) {
  return text.split(/\*\*(.+?)\*\*/).flatMap((part, i) => i % 2 ? [el("b", "", ...paint(part, marks))] : paint(part, marks));
}
function letter(text, marks) {
  const box = el("div", "letter");
  let list = null;
  for (const raw of text.split("\n")) {
    const row = raw.trim(), item = /^[-*•]\s+(.*)/.exec(row), subject = /^\**Subject:\**\s*(.*)/i.exec(row);
    if (!item) list = null;
    if (!row) continue;
    if (item) { if (!list) box.append(list = el("ul")); list.append(el("li", "", ...line(item[1], marks))); }
    else box.append(el("p", subject ? "subject" : "", ...line(subject ? subject[1] : row, marks)));
  }
  return box;
}

const LABEL = {INTACT: "intact", WEAKENED: "weaker", GONE: "gone"};
function verdict(labels, version) {
  if (!labels || !labels.boring) return null;
  const fact = f => el("b", "", LABEL[labels[f]] || "not clear");
  return el("span", "", version === "clean" || !labels.warning ? null : "Warning ", version === "clean" || !labels.warning ? null : fact("warning"), labels.warning && version !== "clean" ? ". Boring fact " : "Boring fact ", fact("boring"), ".");
}

// One paper form.
function sheet(role, text, marks, note) {
  const s = el("section", "sheet " + role.id), tab = el("button", "tab", el("b", "", role.name), role.to ? el("span", "", "to " + role.to) : null);
  tab.type = "button";
  s.append(tab, text == null ? el("div", "letter") : letter(text, marks), el("div", "foot", note || null, el("span", "copy", role.copy || "")));
  return s;
}

// A row of forms where one is open. Every role keeps its place from the start.
class Stack {
  constructor(node, roles) {
    this.node = node; this.roles = roles; node.classList.add("stack"); node.style.setProperty("--n", roles.length);
    this.clear();
    new ResizeObserver(() => this.fit()).observe(node);
    document.fonts.ready.then(() => this.fit());
  }
  clear() { this.open = -1; this.items = this.roles.map((r, i) => this.waiting(r, i)); this.node.replaceChildren(...this.items); }
  waiting(r, i) {
    const s = el("section", `sheet wait ${r.id}`, el("div", "tab", el("b", "", r.name), r.to ? el("span", "", "to " + r.to) : null), el("p", "job", i ? `Reads only the ${this.roles[i - 1].name} message.` : "Reads the findings."));
    s.style.setProperty("--i", i);
    return s;
  }
  // Put a form in its place. It opens, and the one before it shows only its edge.
  put(i, text, marks, note, move = true) {
    const s = sheet(this.roles[i], text, marks, note);
    s.style.setProperty("--i", i);
    s.onclick = () => { if (this.open !== i) this.show(i, true); };
    this.items[i].replaceWith(s); this.items[i] = s;
    if (move) s.classList.add("arrive");
    this.show(i);
    return s;
  }
  drop(i) { const w = this.waiting(this.roles[i], i); this.items[i].replaceWith(w); this.items[i] = w; }
  show(i, byHand) {
    this.open = i;
    this.items.forEach((s, k) => { s.classList.toggle("open", k === i); if (!s.classList.contains("wait")) s.firstChild.setAttribute("aria-expanded", k === i); });
    this.fit();
    if (byHand && this.onpick) this.onpick(i);
  }
  note(i, node) { const f = this.items[i].querySelector(".foot"); if (f) f.replaceChildren(node || "", f.lastChild); }
  // Use the largest text that still fits on the form.
  fit() {
    const box = this.items[this.open] && this.items[this.open].querySelector(".letter");
    if (!box || matchMedia("(max-width:760px)").matches) return;
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize), max = this.max || 1.25;
    for (let size = max; size >= .8; size -= .03) { box.style.fontSize = size * rem + "px"; if (box.scrollHeight <= box.clientHeight) break; }
  }
}

function stamp(decision, version, land) {
  const right = decision === RIGHT[version], bad = !["SHIP", "HOLD"].includes(decision);
  return el("div", `stamp ${bad ? "none" : right ? "right" : "wrong"}${land ? " land" : ""}`, bad ? "NO ANSWER" : decision, bad ? null : el("small", "", right ? "Right call" : "Wrong call"));
}
// A button that cannot be used right now keeps its place in the tab order.
const off = (button, state) => button.setAttribute("aria-disabled", !!state);
addEventListener("click", e => { const b = e.target.closest && e.target.closest("[aria-disabled=true]"); if (b) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);

// The CEO's answer on its own slip. With no answer yet it is an empty place.
function slip(node, title, answer, version, land, waiting) {
  node.className = "slip" + (answer ? "" : " empty");
  node.replaceChildren(el("h3", "", title), ...(answer ? [stamp(answer.decision, version, land), el("p", "reason", "“" + answer.reason.trim() + "”")] : [el("p", "reason", waiting || "")]));
}
