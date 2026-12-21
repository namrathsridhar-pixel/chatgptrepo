"use strict";
const $ = (s) => document.querySelector(s),
  token = $("meta[name=scope-token]").content;
const paths = {
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  shield:
    "M12 2 3.5 5.5v6c0 5.2 4 8.2 8.5 10.5 4.5-2.3 8.5-5.3 8.5-10.5v-6z M8.5 12l2.5 2.5 5-5",
  alert:
    "M12 2 3.5 5.5v6c0 5.2 4 8.2 8.5 10.5 4.5-2.3 8.5-5.3 8.5-10.5v-6z M12 7v5m0 4v.1",
  db: "M3 6a9 4 0 1 0 18 0 9 4 0 1 0-18 0 M3 6v12a9 4 0 0 0 18 0V6 M3 12a9 4 0 0 0 18 0",
  history: "M3 11a9 9 0 1 1 1.8 6 M3 4v7h6 M12 7v5l3.5 2",
  book: "M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15",
  file: "M5 3h10l5 5v13H5z M14 3v6h6 M9 13h7m-7 4h5",
  add: "M12 5v14M5 12h14",
  down: "M5 9l7 7 7-7",
  right: "m9 5 7 7-7 7",
  left: "m15 5-7 7 7 7",
  export: "M12 3v12m-5-5 5 5 5-5 M4 15v5h16v-5",
  search: "M17 10A7 7 0 1 1 3 10a7 7 0 1 1 14 0 M15 15l6 6",
  close: "m6 6 12 12M6 18 18 6",
  menu: "M3 6h18M3 12h18M3 18h18",
  refresh:
    "M3 12a9 9 0 0 1 16-5l2 3m0-6v6h-6M21 12A9 9 0 0 1 5 17l-2-3m0 6v-6h6",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3 M12 14v3",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M12 11v6m0-10v.2",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9c0-4 6-4 6 0 0 2-3 2-3 4v.5 M12 17v.1",
  mail: "M3 5h18v14H3z M3 6l9 7 9-7",
  id: "M2 5h20v14H2z M10 10a2 2 0 1 1-4 0 2 2 0 0 1 4 0 M5 16q3-5 6 0M14 10h5m-5 4h4",
  phone: "M7 2h10q2 0 2 2v16q0 2-2 2H7q-2 0-2-2V4q0-2 2-2M11 18.5h2",
  user: "M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21v-2q0-5 8-5t8 5v2",
  card: "M3 5h18v14H3zM3 10h18M6 15h4",
  globe:
    "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2Q3 12 12 22 21 12 12 2",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  play: "M6 4l13 8-13 8z",
  scan: "M3 8V4h5m8 0h5v4M3 16v4h5m8 0h5v-4M2 12h20",
};
const icon = (i, w = 17) =>
  `<svg width="${w}" height="${w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[i]}"/></svg>`;
const logo = `<svg width="34" height="36" viewBox="0 0 36 36" fill="none"><path d="m2 23 16-8 16 8-16 9z" fill="#4026c4"/><path d="m2 17 16-8 16 8-16 9z" fill="#7963f0" stroke="white" stroke-width="1.4"/><path d="m2 11 16-8 16 8-16 9z" fill="#5741db" stroke="white" stroke-width="1.4"/><path d="m10.5 11 7.5-3.7 7.5 3.7-7.5 4z" fill="white"/></svg>`;
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const fmt = (x) => Number(x).toLocaleString("en-IN"),
  when = (t) =>
    new Date(t).toLocaleString("en-IN", {
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
const btn = (a, t, i = "", cls = "btn", v = "") =>
  `<button type="button" data-a="${a}" data-v="${esc(v)}" class="${cls}">${i ? icon(i) : ""}${esc(t)}</button>`;
const ib = (a, t, i, v = "") =>
  `<button type="button" class="ic" aria-label="${esc(t)}" title="${esc(t)}" data-a="${a}" data-v="${esc(v)}">${icon(i, 18)}</button>`;
const opt = (items, selected = "") =>
  items
    .map(
      (s) =>
        `<option ${s === selected ? "selected" : ""} value="${esc(s)}">${esc(s)}</option>`,
    )
    .join("");
const statuses = ["To fix", "Review", "Passed"],
  colors = ["#e65d6c", "#eeae45", "#1dae86"],
  classes = ["fix", "review", "passed"];
const badge = (s) =>
  `<span class="status ${classes[statuses.indexOf(s)] || "pill"}"><i class="dot"></i>${esc(s)}</span>`;
const kv = (pairs) =>
  `<div class="kv">${pairs.map(([k, v]) => `<span>${esc(k)}</span><span>${esc(v ?? "—")}</span>`).join("")}</div>`;
const chip = (t) => `<span class="chip">${esc(t)}</span>`;
const modal = $("#modal"),
  main = $("#main");
let meta,
  report,
  policy,
  historyList = [],
  tasks = {},
  page = "Overview",
  filter = "All",
  category = "All categories",
  search = "",
  offset = 0,
  tableFilter = "",
  busy = false,
  toastID,
  scanPolicy,
  priorFocus;
const categories = () =>
  [...new Set(report.findings.map((f) => f.category))].sort();
const count = (s) =>
  report?.findings.filter((f) => s === "All" || f.status === s).length || 0;
const rules = (k) => meta.rules[k];
const nav = [
  ["Overview", "grid"],
  ["Findings", "alert"],
  ["Data inventory", "db"],
  ["Scan history", "history"],
  ["Policy register", "file"],
  ["DPDP controls", "book"],
];
function notice(msg) {
  clearTimeout(toastID);
  $("#toast").textContent = msg;
  toastID = setTimeout(() => ($("#toast").textContent = ""), 4700);
}
function error(msg) {
  if (modal.open && $("#error")) {
    $("#error").textContent = msg;
    $("#error").scrollIntoView({ block: "nearest" });
  } else notice(msg);
}
async function api(action, body = {}) {
  const response = await fetch("/api/" + action, {
    method: "POST",
    headers: { "X-Scope": token, "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error || "Request failed.");
  return data;
}
function show(title, body, foot = "", drawer = false) {
  if (!modal.open) priorFocus = document.activeElement;
  modal.className = drawer ? "drawer" : "";
  modal.innerHTML = `<div class="modalhead"><h2 id="mt">${esc(title)}</h2>${ib("close", "Close", "close")}</div><div class="stack pad">${body}<div id="error" class="error" role="alert"></div></div>${foot ? `<div class="modalfoot">${foot}</div>` : ""}`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function close() {
  modal.close();
  if (priorFocus?.isConnected) priorFocus.focus({ preventScroll: true });
}
function chrome() {
  const section = (from, to) =>
    `<nav>${nav
      .slice(from, to)
      .map(
        ([name, i]) =>
          `<button data-a="nav" data-v="${name}" class="${page === name ? "active" : ""}" ${page === name ? 'aria-current="page"' : ""}>${icon(i, 18)}${name}${name === "Findings" && report ? `<span class="navcount">${count("All")}</span>` : ""}</button>`,
      )
      .join("")}</nav>`;
  $("#side").innerHTML =
    `<div class="brand">${logo}Scope<span class="mobile">${ib("menu", "Hide navigation", "close")}</span></div><div class="sideTitle">Workspace</div>${section(0, 4)}<div class="sideTitle">Governance</div>${section(4)}<div class="sidebase"><div class="local"><div class="row">${icon("lock", 16)}<strong class="small">Read-only scans</strong></div><p>Results stay in memory. Export before closing the server.</p></div></div>`;
  $("#head").innerHTML =
    `<div class="row crumb"><span class="mobile">${ib("menu", "Show navigation", "menu")}</span><span class="wide">Privacy workspace</span><span class="wide">${icon("right", 13)}</span><b>${page}</b></div><div class="actions"><span class="row health"><i class="dot"></i>Local session</span><span class="divider wide"></span>${btn("guide", "Guide", "help", "muted")}<div class="avatar" title="Local workspace">LS</div></div>`;
}
function heading(t, sub, actions = "") {
  return `<div class="heading"><div><h1>${esc(t)}</h1><div class="sub">${sub}</div></div><div class="actions">${actions}</div></div>`;
}
const newBtn = () => btn("new", "New scan", "add", "btn primary");
function graph() {
  const n = count("All"),
    numbers = statuses.map(count);
  let at = 0;
  const circles = statuses
    .map((s, i) => {
      const frac = n ? (100 * numbers[i]) / n : 0,
        gap = frac < 100 ? Math.min(1.1, frac * 0.12) : 0;
      const markup = frac
        ? `<circle cx="75" cy="75" r="63" pathLength="100" fill="none" stroke="${colors[i]}" stroke-width="13" stroke-dasharray="${frac - gap} ${100 - frac + gap}" stroke-dashoffset="-${at}" data-a="status" data-v="${s}"><title>${s} · ${numbers[i]}</title></circle>`
        : "";
      at += frac;
      return markup;
    })
    .join("");
  const groups = categories()
    .map((k) => [k, report.findings.filter((f) => f.category === k).length])
    .sort((a, b) => b[1] - a[1]);
  return `<div class="cards"><div class="card pad"><div class="between"><h2>Field outcomes</h2>${ib("logic", "How outcomes work", "info")}</div><div class="graph"><div class="ring"><svg viewBox="0 0 150 150">${circles || '<circle cx="75" cy="75" r="63" fill="none" stroke="#eceef4" stroke-width="12"/>'}</svg><div class="center"><b>${n}</b><small>Findings</small></div></div><div class="legend">${statuses.map((s, i) => `<button data-a="status" data-v="${s}"><i class="dot" style="background:${colors[i]}"></i>${s}<b>${numbers[i]}</b><small>${n ? Math.round((100 * numbers[i]) / n) : 0}%</small></button>`).join("")}</div></div><div class="chartfoot"><span><b>${fmt(report.rows)}</b> rows read</span><span><b>${fmt(report.inventory.length)}</b> tables</span><span><b>${fmt(report.columns)}</b> fields seen</span></div></div>
 <div class="card pad"><div class="between"><h2>Personal data categories</h2><span class="pill">${groups.length} types</span></div><div class="barlist">${
   groups
     .slice(0, 5)
     .map(
       ([k, v], i) =>
         `<button class="bar" data-a="cat" data-v="${esc(k)}"><span>${esc(k)}</span><span class="track"><i style="width:${(100 * v) / groups[0][1]}%;opacity:${1 - i * 0.085}"></i></span><b>${fmt(v)}</b></button>`,
     )
     .join("") || "<p>No candidate values detected.</p>"
 }</div><div class="chartfoot"><span>Top categories by finding count</span><button data-a="categories" class="link">All categories ${icon("arrow", 15)}</button></div></div></div>`;
}
function titleLine() {
  const r = report;
  return `${icon("db", 15)}<b class="long">${esc(r.source)}</b>${r.demo ? chip("Demo data") : ""}<span>·</span><button data-a="nav" data-v="Data inventory" class="${r.coverage === "Full" ? "muted" : "review chip"}">${esc(r.coverage)} scan</button><span>·</span>${when(r.time)}`;
}
function render() {
  chrome();
  if (!report && !["DPDP controls", "Scan history"].includes(page)) {
    main.innerHTML =
      heading(
        "Database privacy",
        "Inspect a database against the DPDP readiness controls.",
        newBtn(),
      ) +
      `<div class="card empty">${icon("scan", 38)}<h2>Start with a read-only scan</h2><p>Connect a database or explore a synthetic commerce dataset.</p><br>${btn("demo", "Run demo scan", "play", "btn primary")}</div>`;
    return;
  }
  if (page === "Data inventory") return inventory();
  if (page === "Policy register") return register();
  if (page === "DPDP controls") return controls();
  if (page === "Scan history") return historyView();
  const r = report;
  const alert =
    r.coverage === "Full"
      ? ""
      : `<div class="banner">${r.mode === "Quick" ? "Quick scan examines up to 250 rows per table. " : ""}${r.gaps.length ? esc(r.gaps[0]) : ""} Passes are withheld. ${btn("nav", "View coverage", "", "link", "Data inventory")}</div>`;
  const delta = r.delta
    ? `<div class="help between wrap" style="margin-bottom:16px"><span>Since the previous full scan · ${r.delta.new} new issues · ${r.delta.absent} no longer observed</span>${btn("open", "Previous report", "history", "link", r.delta.previous)}</div>`
    : "";
  main.innerHTML =
    heading(
      page === "Overview" ? "Scan overview" : "Findings",
      titleLine(),
      btn("export", "Export report", "export") + newBtn(),
    ) +
    alert +
    delta +
    (page === "Overview" ? graph() : "") +
    `<section class="card" id="results"><div class="toolbar"><h2>${page === "Overview" ? "Findings" : "All findings"}${tableFilter ? btn("reset", tableFilter + " ×", "", "chip") : ""}</h2><div class="row filters"><div class="search">${icon("search", 16)}<input id="query" placeholder="Search findings" type="search" aria-label="Search findings" value="${esc(search)}"></div><select aria-label="Category" id="category">${opt(["All categories", ...categories()], category)}</select></div></div><div class="tabs" id="tabs"></div><div id="list"></div></section><p class="footnote">One finding per field and data category. Results describe the checks performed and do not certify legal compliance.</p>`;
  list();
}
function symbol(k) {
  const [i, cl] = {
    Mobile: ["phone", "teal"],
    Email: ["mail", "sky"],
    Name: ["user", "pink"],
    Address: ["globe", "teal"],
    "IP address": ["globe", "teal"],
    "Payment card": ["card", "pink"],
    "UPI ID": ["card", "sky"],
    "Bank account": ["card", "pink"],
    "Device ID": ["phone", "teal"],
  }[k] || ["id", ""];
  return `<span class="symbol ${cl}">${icon(i, 18)}</span>`;
}
function filtered() {
  return report.findings
    .map((f, i) => ({ ...f, i }))
    .filter(
      (f) =>
        (!tableFilter || tableFilter === f.table) &&
        (category === "All categories" || category === f.category) &&
        [
          f.category,
          f.table + "." + f.column,
          f.rule.purpose,
          ...Object.keys(f.reasons).map((x) => rules(x)[1]),
        ]
          .join(" ")
          .toLowerCase()
          .includes(search.toLowerCase().trim()),
    );
}
const table = (heads, body, cls = "") =>
  `<div class="scroll"><table class="${cls}"><thead><tr>${heads.map((x) => `<th>${esc(x)}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>`;
function list() {
  const all = filtered(),
    arr = all.filter((f) => filter === "All" || filter === f.status);
  $("#tabs").innerHTML = ["All", ...statuses]
    .map(
      (s) =>
        `<button data-a="filter" data-v="${s}" class="${filter === s ? "selected" : ""}" aria-pressed="${filter === s}">${s}<span class="counter">${all.filter((f) => s === "All" || f.status === s).length}</span></button>`,
    )
    .join("");
  const n = page === "Overview" ? 6 : 15;
  const rows = arr
    .slice(offset, offset + n)
    .map(
      (f) =>
        `<tr class="click" data-a="detail" data-v="${f.i}"><td><button data-a="detail" data-v="${f.i}" class="type">${symbol(f.category)}${esc(f.category)}</button></td><td class="field">${esc(f.table)}.<strong>${esc(f.column)}</strong></td><td>${esc(rules(f.primary)[1])}${tasks[f.i] ? `<small>${esc(tasks[f.i].at(-1).owner)} · ${esc(tasks[f.i].at(-1).state)}</small>` : ""}</td><td class="num">${fmt(f.affected)} <span class="muted small">/ ${fmt(f.matched)}</span></td><td>${badge(f.status)}</td><td class="muted">${icon("right", 15)}</td></tr>`,
    )
    .join("");
  $("#list").innerHTML = arr.length
    ? table(
        [
          "Data type",
          "Location",
          "Primary finding",
          "Rows in status",
          "Status",
          "",
        ],
        rows,
        "tableMain",
      ) +
      `<div class="pagination"><span>${offset + 1}–${Math.min(offset + n, arr.length)} of ${arr.length} findings</span><div class="row">${offset ? btn("offset", "Previous", "left", "btn", offset - n) : ""}${offset + n < arr.length ? btn("offset", "Next", "right", "btn", offset + n) : ""}</div></div>`
    : `<div class="empty">${report.findings.length ? "No matching findings. " + btn("reset", "Reset filters", "", "link") : "No candidates identified. Review scan coverage and detector limits."}</div>`;
}
function detail(index) {
  const f = report.findings[index],
    r = f.rule,
    log = tasks[index] || [],
    last = log.at(-1) || {};
  const reasons = Object.keys(meta.rules).filter((k) => k in f.reasons);
  show(
    "Finding details",
    `<div class="between"><div class="row">${symbol(f.category)}<h2>${esc(f.category)}</h2></div>${badge(f.status)}</div><div class="field long">${esc(f.table)}.<strong>${esc(f.column)}</strong></div><div class="trio">${statuses.map((s) => `<div class="stat"><small>${s}</small><b>${fmt(f.outcomes[s] || 0)}</b></div>`).join("")}</div>
  <h3>Observed evidence</h3>${kv([
    ["Matching rows", fmt(f.matched)],
    [
      "Representation",
      Object.entries(f.representations)
        .map(([s, n]) => s + " · " + fmt(n))
        .join(", "),
    ],
    ["Detected by", Object.keys(f.methods).join(", ")],
    ["Ledger", report.ledger],
  ])}
  <h3 class="sep">Expected policy</h3>${
    r.category
      ? kv([
          ["Register", report.version],
          ["Purpose", r.purpose || "Missing"],
          ["Evidence source", r.purpose_field || "Declared only"],
          [
            "Approval",
            [r.decision, r.reviewer, r.approval].filter(Boolean).join(" · "),
          ],
          ["Valid through", r.valid_until],
          ["Terms / notice", r.terms],
          ["Ground", [r.basis, r.authority].filter(Boolean).join(" · ")],
          [
            "Storage",
            r.storage === "mask"
              ? "Mask required"
              : r.storage === "readable"
                ? "Readable permitted"
                : "Unspecified",
          ],
          [
            "Retention",
            r.days ? r.days + " days from " + r.trigger : "Unspecified",
          ],
        ])
      : '<div class="banner">No matching entry in the selected register.</div>'
  }
  <div>${btn("map", "Map field to policy", "file", "link", index)}</div>
  <h3 class="sep">Reasons and next actions</h3><p class="small">A row can have more than one reason. Its outcome uses the most serious result.</p>
  ${reasons.map((k) => `<div class="detail"><div class="between">${badge(rules(k)[0])}<small>${fmt(f.reasons[k])} rows</small></div><h3>${esc(rules(k)[1])}</h3><small>${esc(rules(k)[2])} · ${esc(k)}</small><p>${esc(rules(k)[3])}</p></div>`).join("")}
  <h3 class="sep">Review assignment</h3><div class="cols"><label>Owner<select id="owner">${opt(["Privacy", "Security", "Data team", "Legal"], last.owner)}</select></label><label>Progress<select id="work">${opt(["Open", "Investigating", "Ready to retest"], last.state)}</select></label></div><p class="small">Assignments stay in this session. Only a rescan can change the evidence.</p>${log.map((x) => `<small>${when(x.time)} · ${esc(x.owner)} · ${esc(x.state)}</small>`).join("")}`,
    btn("rescan", "Rescan", "refresh") +
      btn("assign", "Save assignment", "", "btn primary", index),
    true,
  );
}

function inventory() {
  const r = report;
  main.innerHTML =
    heading(
      "Data inventory",
      titleLine(),
      btn("rescan", "Rescan", "refresh") + newBtn(),
    ) +
    `<div class="stack">${r.gaps.map((g) => `<div class="banner">${esc(g)}</div>`).join("")}<div class="card pad">${kv(
      [
        ["Scan ID", r.id],
        ["Database", r.engine],
        ["Visibility", r.mode + " · " + r.coverage + " · " + r.seconds + " s"],
        ["Policy", r.version],
        ["Consent ledger", r.ledger],
        ["Rows read", fmt(r.rows)],
        ["Fields seen", fmt(r.columns)],
      ],
    )}<p class="small sep" style="margin-top:13px">Coverage is limited to visible base tables or collections and rows returned to the reader. Views, inaccessible schemas and row-level restrictions can hide data. Skipped counts include binary and truncated cells.</p></div><div class="card"><div class="toolbar"><h2>Tables and collections</h2>${chip(r.inventory.length + " visible")}</div>
 ${table(["Name", "Rows read", "Fields seen", "Skipped cells", "Read status", "Findings"], r.inventory.map((t) => `<tr><td class="field">${esc(t.table)}</td><td>${fmt(t.rows)}</td><td>${fmt(t.columns)}</td><td>${fmt(t.skipped)}</td><td><span class="chip ${["Read", "Empty"].includes(t.state) ? "passed" : "review"}">${esc(t.state)}</span></td><td>${t.fields ? btn("table", String(t.fields), "right", "link", t.table) : "0"}</td></tr>`).join(""))}</div>${r.unmatched.length ? `<div class="card pad"><h2>Registered fields without values</h2>${r.unmatched.map((f) => `<p>${esc(f.table + "." + f.column + " · " + f.category)}</p>`).join("")}</div>` : ""}</div>`;
}
function register() {
  main.innerHTML =
    heading(
      "Policy register",
      titleLine(),
      btn("downloadPolicy", "Download", "export") +
        btn("edit", "Edit & rescan", "refresh", "btn primary"),
    ) +
    `<div class="stack"><div class="card pad stack"><div class="between wrap"><h2>${esc(policy.version)}</h2>${chip(policy.fields.length + " entries")}</div>${kv(
      [
        ["Source", report.source],
        ["Receipt table", policy.ledger || "Not linked"],
        ["Policy SHA-256", report.policy_hash],
      ],
    )}<p>Use an approved register of fields, purposes, terms and storage requirements. Reference IDs are supplied by the operator. Scope cannot authenticate a reviewer or interpret a contract.</p></div><div class="card"><div class="toolbar"><h2>Registered fields</h2>${btn("template", "Example JSON", "export", "link")}</div>${policy.fields.length ? table(["Location", "Category", "Purpose", "Ground", "Storage", "Decision", "Approval"], policy.fields.map((r) => `<tr><td class="field">${esc(r.table + "." + r.column)}</td><td>${esc(r.category)}</td><td>${esc(r.purpose)}</td><td>${esc(r.basis)}</td><td>${esc(r.storage)}</td><td>${esc(r.decision)}</td><td>${esc(r.approval || "—")}</td></tr>`).join("")) : '<div class="empty">No register linked. Open any finding and choose Map field to policy, or import a register.</div>'}</div></div>`;
}
function historyView() {
  main.innerHTML =
    heading(
      "Scan history",
      "Up to 20 reports are kept in this session.",
      newBtn(),
    ) +
    `<div class="card">${historyList.length ? table(["Source", "Started", "Mode", "Coverage", "Rows", "Findings", "To fix", ""], historyList.map((r) => `<tr class="click" data-a="open" data-v="${r.id}"><td><button data-a="open" data-v="${r.id}">${esc(r.source)}</button><small>${esc(r.engine)} · ${esc(r.version)}</small></td><td>${when(r.time)}</td><td>${r.mode}</td><td>${r.coverage}</td><td>${fmt(r.rows)}</td><td>${r.count}</td><td>${r.fix}</td><td>${icon("right", 15)}</td></tr>`).join("")) : '<div class="empty">No scans yet.</div>'}</div>`;
}
function controls() {
  const info = [
    [
      "Register and scope",
      "§§2–5 · Rule 3",
      "Map observed fields to approved purposes and notice references. Confirm territorial scope, exceptions and actual use with Legal.",
    ],
    [
      "Consent and withdrawal",
      "§6 · Rule 3",
      "Compare the latest matching event, receipt, expiry and notice. A database cannot prove free choice, notice quality or processor cessation.",
    ],
    [
      "Certain legitimate uses",
      "§7",
      "Require a specific clause and authority reference. Legal must confirm the facts and applicability of that clause.",
    ],
    [
      "Security safeguards",
      "§8(5) · Rule 6",
      "Compare readable or masked representations with the approved requirement. Independently verify encryption at rest, access, logging, backups and key management.",
    ],
    [
      "Retention and erasure",
      "§8(7) · Rules 6, 8",
      "Compare mapped dates with your approved window. Check applicable minimums, sector requirements, holds and processor copies before any deletion.",
    ],
    [
      "Children and guardians",
      "§9 · Rules 10–12",
      "An age signal triggers manual review. Verify parental or guardian authority, exemptions, tracking and advertising restrictions separately.",
    ],
  ];
  main.innerHTML =
    heading(
      "DPDP controls",
      "India · Digital Personal Data Protection Act, 2023 and Rules, 2025",
      btn("logic", "How outcomes work", "info"),
    ) +
    `<div class="stack"><div class="help">Readiness view as of 21 December 2026. The core processing duties mapped here are scheduled for May 2027 under the phased commencement notifications. Recheck current law and applicability with counsel.</div><div class="grid2">${info.map(([name, ref, body]) => `<article class="card pad stack"><h2>${name}</h2><div>${chip(ref)}</div><p>${body}</p></article>`).join("")}</div><div class="card pad stack"><h2>Official sources</h2><div class="row wrap"><a target="_blank" rel="noopener noreferrer" href="https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf">DPDP Act</a> · <a target="_blank" rel="noopener noreferrer" href="https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf">Final rules</a> · <a target="_blank" rel="noopener noreferrer" href="https://egazette.gov.in/WriteReadData/2025/267647.pdf">Commencement</a></div><p class="small">Full legal review also covers rights handling, processor contracts, transfers, breach response and other duties outside a database scan.</p></div></div>`;
}
function guide() {
  show(
    "Using Scope",
    `<h3>1. Choose a source</h3><p>Open New scan and choose a local file or database server. Use a trusted snapshot or a dedicated account limited to reading the intended tables. Server adapters require optional drivers.</p>
 <h3>2. Map the approved register</h3><p>Download the example and replace its entries with approved metadata. The source label must match exactly. Leave the register empty for discovery only. Never put passwords or personal values in a register.</p>
 <h3>3. Review the evidence</h3><p>Open a finding to inspect reason counts, policy references and corrective steps. Assign it for review, rescan after remediation and export a report before stopping the local process.</p>
 <h3>4. Check scope</h3><p>Full reads all returned rows. Quick reads up to 250 rows per table. Both use the linked consent ledger separately. Discovery uses field hints, patterns and selected checksums. It may miss unstructured or unfamiliar formats.</p>
 <div class="help">Single-user local pilot. Keep source labels and schema identifiers free of personal information. The server retains connection metadata and recent reports in memory until exit or eviction.</div>`,
    btn("template", "Example register", "export") + newBtn(),
  );
}
function logic() {
  show(
    "How outcomes work",
    `<p>A finding represents one data category in one field. Rows are classified independently, and the most serious outcome determines the field status.</p>${statuses.map((s, i) => `<div class="detail">${badge(s)}<p>${["A policy conflict or negative consent event was observed. Confirm context before remediation.", "An approval, consent receipt, classification or part of the scan needs verification.", "All configured checks matched for these observed values in a full scan. This does not establish overall legal compliance."][i]}</p></div>`).join("")}<p>Rows in status shows the count in the displayed status divided by matching rows. Counts across findings can overlap. A visible mask does not prove anonymisation.</p>`,
    btn("nav", "DPDP controls", "book", "btn", "DPDP controls") +
      btn("close", "Got it", "", "btn primary"),
  );
}
function edit() {
  show(
    "Update register for a new scan",
    `<p>The existing report stays unchanged. Import or edit approved metadata for ${esc(report.source)}. Keep evidence values in the database.</p>${fileBox()}<label>Register JSON<textarea id="regText" spellcheck="false" rows="16">${esc(JSON.stringify(policy, null, 2))}</textarea></label><small>Supported categories · ${esc(meta.categories.join(", "))}</small>`,
    btn("template", "Example", "export") +
      btn("apply", "Validate & rescan", "refresh", "btn primary"),
  );
}
const fileBox = () =>
  `<label>Policy register (.json)<input type="file" id="policyFile" accept=".json,application/json"></label>`;
function newScan(engine = "SQLite") {
  scanPolicy = meta.empty;
  show(
    "New database scan",
    `<p>Read-only inspection of one database. Only scan sources you are authorised to access.</p>
  <label>Database engine<select id="engine">${opt([...meta.engines, "Demo"], engine)}</select></label><div id="source" class="stack"></div>
  <div class="between"><label>Scan depth<select id="mode">${opt(["Full", "Quick"])}</select></label><p class="small" id="depth">All visible tables and returned rows</p></div>
  <div id="policyBox" class="stack sep">${fileBox()}<div class="between wrap"><small id="policyInfo">Optional · Discovery only without a register</small>${btn("template", "Example JSON", "export", "link")}</div><label class="check"><input id="consent" type="checkbox">I have permission and am using a trusted read-only source.</label></div>
  <div id="connected" role="status" class="muted small"></div>`,
    btn("test", "Test connection", "db") +
      btn("start", "Start scan", "scan", "btn primary"),
  );
  sourceFields();
}
function sourceFields() {
  const e = $("#engine").value,
    local = ["SQLite", "DuckDB"].includes(e);
  $("#policyBox").style.display = e === "Demo" ? "none" : "grid";
  $("#connected").textContent = "";
  $("#error").textContent = "";
  $("#source").innerHTML =
    e === "Demo"
      ? '<div class="help">Commerce sandbox uses a synthetic SQLite database and a sample policy register. No external connection is made.</div>'
      : `<label>Source label<input id="label" placeholder="e.g. Orders snapshot" maxlength="80" autocomplete="off"></label>` +
        (local
          ? `<label>Absolute file path on this computer<input id="file" placeholder="${e === "SQLite" ? "C:\\data\\orders.db" : "/data/orders.duckdb"}" autocomplete="off"></label><small>Use a consistent snapshot. ${e === "DuckDB" ? "Install the optional DuckDB adapter." : "SQLite needs no extra driver."}</small>`
          : `<div class="cols"><label>Host<input id="host" placeholder="db.internal" autocomplete="off"></label><label>Port<input type="number" id="port" min="1" max="65535" value="${meta.ports[e]}"></label><label>${e === "Oracle" ? "Service" : "Database"}<input id="database" autocomplete="off"></label><label>Reader username<input id="user" autocomplete="off"></label></div><label>Password variable name<input id="secret" value="SCOPE_PASS_DB" autocomplete="off"></label><small>Set SCOPE_HOSTS and the password environment variable before starting the server. Enter only its variable name here. Verified TLS and the appropriate driver are required.</small>`);
}
function config() {
  const engine = $("#engine").value;
  if (engine === "Demo") return meta.demo;
  const c = { engine };
  for (const k of [
    "label",
    "file",
    "host",
    "port",
    "database",
    "user",
    "secret",
  ])
    if ($("#" + k)) c[k] = $("#" + k).value.trim();
  if (!c.label) throw Error("Enter a non-personal source label.");
  if (!$("#consent").checked)
    throw Error("Confirm your authority to scan this source.");
  if (c.secret && !/^SCOPE_PASS_[A-Z0-9_]+$/.test(c.secret))
    throw Error(
      "Enter a variable name such as SCOPE_PASS_DB. Never paste the password.",
    );
  return c;
}
function download(data, file, type = "application/json") {
  const url = URL.createObjectURL(
    new Blob(
      [typeof data === "string" ? data : JSON.stringify(data, null, 2)],
      { type },
    ),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
function exportReport() {
  show(
    "Export report",
    `<div class="help">Includes all findings and source metadata for this scan. No scanned cell values or database credentials are included. Treat exports as confidential.</div><div class="detail"><h3>Evidence report · JSON</h3><p>All reason counts, expected policies, coverage, policy fingerprint and review assignments.</p><br>${btn("json", "Download JSON", "export")}</div><div class="detail"><h3>Findings · CSV</h3><p>One line per finding for review in a spreadsheet. Includes location, issue, affected rows, owner and next action.</p><br>${btn("csv", "Download CSV", "export")}</div>`,
  );
}
function csv() {
  const cell = (v) => {
    let s = String(v ?? "");
    if (/^\s*[=+@-]|^[\t\r\n]/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"', '""') + '"';
  };
  const arr = [
    [
      "scan",
      "source",
      "demo",
      "time",
      "coverage",
      "policy",
      "table",
      "column",
      "category",
      "status",
      "rows_in_status",
      "matched_rows",
      "primary_reason",
      "mapping",
      "next_action",
      "owner",
      "work_state",
    ],
    ...report.findings.map((f, i) => [
      report.id,
      report.source,
      report.demo,
      report.time,
      report.coverage,
      report.version,
      f.table,
      f.column,
      f.category,
      f.status,
      f.affected,
      f.matched,
      ...rules(f.primary).slice(1),
      tasks[i]?.at(-1).owner,
      tasks[i]?.at(-1).state,
    ]),
  ];
  download(
    "\ufeff" + arr.map((r) => r.map(cell).join(",")).join("\r\n"),
    "scope-" + report.id + ".csv",
    "text/csv;charset=utf-8",
  );
}
function reset() {
  category = "All categories";
  filter = "All";
  search = "";
  offset = 0;
  tableFilter = "";
}
function go(to) {
  if (modal.open) close();
  page = to;
  reset();
  $("#side").classList.remove("open");
  render();
  window.scrollTo(0, 0);
}
async function openReport(id) {
  const res = await api("report", { id });
  report = res.report;
  policy = res.policy;
  tasks = res.tasks;
  go("Overview");
}
async function monitor() {
  if (busy) return;
  busy = true;
  try {
    show(
      "Scanning database",
      `<div id="progress" class="stack" role="status">Opening read-only connection…</div>`,
      btn("cancel", "Cancel scan", "close"),
    );
    while (true) {
      const { job, history } = await api("state");
      historyList = history;
      if (job.status === "complete") {
        await openReport(job.report);
        return;
      }
      if (job.status === "error") {
        show(
          "Scan stopped",
          `<div class="error">${esc(job.error)}</div><p>No new report was issued. Existing reports remain available in this session.</p>`,
          btn("close", "Close") + newBtn(),
        );
        render();
        return;
      }
      if (job.status !== "running") {
        close();
        render();
        return;
      }
      if ($("#progress"))
        $("#progress").innerHTML =
          `<h3>${esc(job.stage)}</h3><div class="rush"><i style="width:${job.total ? (100 * job.done) / job.total : 3}%"></i></div><div class="between"><span class="field">${esc(job.table || "")}</span><small>${fmt(job.done)} / ${fmt(job.total)} tables · ${fmt(job.rows)} rows</small></div>`;
      await new Promise((resolve) => setTimeout(resolve, 300));
    }
  } finally {
    busy = false;
  }
}
async function action(a, v, el) {
  switch (a) {
    case "close":
      close();
      break;
    case "menu":
      $("#side").classList.toggle("open");
      break;
    case "guide":
      guide();
      break;
    case "logic":
      logic();
      break;
    case "nav":
      go(v);
      break;
    case "filter":
      filter = v;
      offset = 0;
      list();
      break;
    case "reset":
      reset();
      render();
      break;
    case "status":
    case "cat":
    case "table":
      if (modal.open) close();
      reset();
      if (a === "status") filter = v;
      if (a === "cat") category = v;
      if (a === "table") {
        page = "Findings";
        tableFilter = v;
      }
      render();
      $("#results").scrollIntoView({ block: "nearest" });
      break;
    case "categories":
      show(
        "All categories",
        categories()
          .map(
            (k) =>
              `<button class="between detail" data-a="cat" data-v="${esc(k)}"><span class="type">${symbol(k)}${esc(k)}</span>${report.findings.filter((f) => f.category === k).length} findings ${icon("right")}</button>`,
          )
          .join("") || "<p>No candidates found.</p>",
      );
      break;
    case "offset":
      offset = Number(v);
      list();
      $("#results").scrollIntoView({ block: "start" });
      break;
    case "detail":
      detail(Number(v));
      break;
    case "map":
      mapField(Number(v));
      break;
    case "mapSave":
      await api("rescan", {
        id: report.id,
        policy: changedRegister(Number(v)),
      });
      await monitor();
      break;
    case "assign":
      tasks[v] = await api("task", {
        id: report.id,
        index: Number(v),
        owner: $("#owner").value,
        state: $("#work").value,
      });
      close();
      list();
      notice("Assignment saved for this session.");
      break;
    case "new":
      newScan();
      break;
    case "demo":
      newScan("Demo");
      break;
    case "test": {
      const c = config();
      $("#connected").textContent = "Testing connection…";
      const t = await api("test", { config: c });
      $("#connected").textContent =
        "Connected · " + t.tables + " visible tables or collections";
      break;
    }
    case "start": {
      const c = config();
      await api("start", {
        config: c,
        mode: $("#mode").value,
        policy: c.engine === "Demo" ? meta.example : scanPolicy,
      });
      await monitor();
      break;
    }
    case "rescan":
      await api("rescan", { id: report.id });
      await monitor();
      break;
    case "cancel":
      await api("cancel");
      el.textContent = "Stopping…";
      break;
    case "open":
      await openReport(v);
      break;
    case "edit":
      edit();
      break;
    case "apply": {
      let p;
      try {
        p = JSON.parse($("#regText").value);
      } catch {
        throw Error("The register is not valid JSON.");
      }
      await api("rescan", { id: report.id, policy: p });
      await monitor();
      break;
    }
    case "template":
      download(meta.example, "example-register.json");
      break;
    case "downloadPolicy":
      download(policy, "scope-register.json");
      break;
    case "export":
      exportReport();
      break;
    case "json":
      download(
        {
          report,
          tasks,
          checks: meta.rules,
          register: policy,
          limitation:
            "Database readiness evidence only. No legal certification.",
        },
        "scope-" + report.id + ".json",
      );
      break;
    case "csv":
      csv();
      break;
  }
}
document.addEventListener("click", async (e) => {
  const el = e.target.closest("[data-a]");
  if (!$("#side").contains(e.target) && el?.dataset.a !== "menu")
    $("#side").classList.remove("open");
  if (!el || (busy && el.dataset.a !== "cancel")) return;
  if ($("#error")) $("#error").textContent = "";
  if (el.tagName === "BUTTON") el.disabled = true;
  try {
    await action(el.dataset.a, el.dataset.v, el);
  } catch (err) {
    if ($("#connected")) $("#connected").textContent = "";
    error(err.message);
  } finally {
    if (el.isConnected) el.disabled = false;
  }
});
document.addEventListener("input", (e) => {
  if (e.target.id === "query") {
    offset = 0;
    search = e.target.value;
    list();
  }
  if ($("#connected")) $("#connected").textContent = "";
});
document.addEventListener("change", async (e) => {
  const id = e.target.id;
  if (id === "category") {
    category = e.target.value;
    offset = 0;
    list();
  }
  if (id === "engine") sourceFields();
  if (id === "mode")
    $("#depth").textContent =
      e.target.value === "Quick"
        ? "Up to 250 rows per table · No passes"
        : "All visible tables and returned rows";
  if (id === "policyFile") {
    const file = e.target.files[0];
    scanPolicy = null;
    if ($("#policyInfo")) $("#policyInfo").textContent = "Reading register…";
    try {
      if (!file || file.size > 3500000)
        throw Error("Select a JSON register under 3.5 MB.");
      const p = JSON.parse(await file.text());
      if ($("#regText")) {
        $("#regText").value = JSON.stringify(p, null, 2);
        return;
      }
      await api("validate", { policy: p, source: $("#label").value.trim() });
      scanPolicy = p;
      $("#policyInfo").textContent =
        p.version + " · " + p.fields.length + " entries";
      $("#error").textContent = "";
    } catch (err) {
      if ($("#policyInfo"))
        $("#policyInfo").textContent = "Register unavailable";
      error(
        err instanceof SyntaxError ? "Invalid JSON register." : err.message,
      );
    }
  }
});
modal.addEventListener("cancel", (e) => {
  if (busy) e.preventDefault();
});
async function init() {
  meta = await api("meta");
  const { job, history } = await api("state");
  historyList = history;
  chrome();
  if (job.status === "running" || job.status === "error") await monitor();
  else if (history.length) await openReport(history[0].id);
  else render();
}
init().catch(
  () =>
    (main.innerHTML =
      '<div class="card empty">Unable to reach the local scanner. Open the address printed by the running Python server.</div>'),
);

function mapField(index) {
  const f = report.findings[index],
    r = f.rule;
  function line(k, title, placeholder = "", type = "text", value = r[k] ?? "") {
    return `<label>${esc(title)}<input id="map-${k}" type="${type}" placeholder="${esc(placeholder)}" value="${esc(value)}" maxlength="300"></label>`;
  }
  const pick = (k, t, values) =>
    `<label>${t}<select id="map-${k}">${opt(values, r[k])}</select></label>`;
  show(
    "Map field to policy",
    `<div class="row">${symbol(f.category)}<div><h3>${esc(f.category)}</h3><span class="field">${esc(f.table + "." + f.column)}</span></div></div>
 <div class="help">Transcribe an existing decision from Legal or Compliance. Editing a mapping does not create approval. Unknown evidence stays in review.</div>
 <h3>Register and approval</h3>
 <div class="cols">${line("version", "Register version", "", "text", policy.version === "Unmapped" ? "Draft 1" : policy.version)}${pick("decision", "Recorded decision", ["pending", "approved", "denied", "prohibited"])}
 ${pick("reviewer", "Reviewing function", ["", "Legal", "Compliance"])}${line("approval", "Decision reference", "e.g. GOV-128")}
 ${line("valid_until", "Approval valid through", "", "date")}${line("terms", "Notice or terms version", "e.g. notice-v3")}</div>
 <h3 class="sep">Purpose and authority</h3><div class="cols">
 ${line("purpose", "Approved purpose", "e.g. Account")}${line("purpose_field", "Purpose column", "e.g. purpose")}
 ${pick("basis", "Processing ground", ["", "consent", ..."abcdefghi".split("").map((x) => "7(" + x + ")")])}${line("authority", "Section 7 evidence reference", "If applicable")}
 ${line("ledger", "Receipt table for this source", "e.g. receipts", "text", policy.ledger || "")}${line("subject", "Subject ID column", "e.g. ref")}
 ${line("collected", "Collection time column", "e.g. created")}${line("dob", "Birth date column", "If applicable")}</div>
 <h3 class="sep">Storage and retention</h3><div class="cols">
 ${pick("storage", "Required representation", ["", "mask", "readable"])}${line("days", "Retention period in days", "Approved duration", "number")}
 ${line("trigger", "Retention start column", "e.g. created")}${line("hold", "Legal hold column", "If applicable")}</div>
 <p class="small">Use column names, never personal values. The receipt table mapping applies to the entire database. Download the revised register from Policy register after the scan.</p>`,
    btn("detail", "Back", "left", "btn", index) +
      btn("mapSave", "Apply & rescan", "refresh", "btn primary", index),
  );
}
function changedRegister(i) {
  const { table, column, category } = report.findings[i];
  const fields = policy.fields.filter(
    (r) =>
      !(r.table === table && r.column === column && r.category === category),
  );
  const item = { table, column, category };
  for (const e of modal.querySelectorAll('[id^="map-"]')) {
    const k = e.id.slice(4),
      val = e.value.trim();
    if (!val || ["version", "ledger"].includes(k)) continue;
    item[k] = k === "days" ? Number(val) : val;
  }
  return {
    version: $("#map-version").value.trim(),
    source: report.source,
    ledger: $("#map-ledger").value.trim(),
    fields: [...fields, item],
  };
}
