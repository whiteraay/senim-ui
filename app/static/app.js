/* ADAL AI frontend — vanilla JS, talks to the FastAPI JSON API. All dynamic text is set via textContent. */
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const el = (tag, props = {}, ...kids) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "class") n.className = v;
      else if (k === "text") n.textContent = v;
      else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
      else if (v !== null && v !== undefined) n.setAttribute(k, v);
    }
    kids.flat().forEach((c) => c != null && n.append(c));
    return n;
  };
  const RISK_COLOR = { red: "#D1384A", yellow: "#E0A32E", green: "#5FA37A", insufficient_data: "#6F7F94", not_applicable: "#7C8B99" };
  const riskLabel = (r) => String(r || "").toUpperCase();
  const fmt = (n) => (n == null ? "—" : Number(n).toLocaleString("en-US").replace(/,/g, " "));
  const state = { lang: "Auto", view: "buyer", spec: { risk: new Set(), match: new Set(), flag: new Set(), q: "", sort: "flag_count", asc: false } };

  async function api(path, opts) {
    const r = await fetch(path, opts);
    if (!r.ok) {
      let d = r.statusText;
      try { const j = await r.json(); d = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch (_) {}
      throw new Error(d);
    }
    return r;
  }

  /* ---------- masthead ---------- */
  $("#lang").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    state.lang = b.dataset.v;
    $("#lang").querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
  });
  $("#nav").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    setView(b.dataset.view);
  });
  function setView(v) {
    state.view = v;
    $("#nav").querySelectorAll("button").forEach((x) => x.setAttribute("aria-selected", String(x.dataset.view === v)));
    document.querySelectorAll(".view").forEach((s) => s.classList.toggle("active", s.id === "view-" + v));
    if (v === "specialist") loadSpecialist();
  }

  /* ---------- verdict dossier (shared by buyer + specialist panel) ---------- */
  function verdictCard(card) {
    const c = card.color || RISK_COLOR[card.risk];
    const poster = el("div", { class: "poster", style: `--c:${c}` },
      el("span", { class: "meta", text: "Risk verdict" }),
      el("div", { class: "stamp", text: card.label }),
      el("div", { class: "kv" },
        kv("Match status", card.match_status),
        kv("Confidence", card.match_confidence),
        kv("Scope", card.construction_scope),
        kv("Price kind", card.price_kind),
        card.complex_id ? kv("Registry ID", card.complex_id) : null));
    const pb = card.price_block;
    const price = pb
      ? el("div", { class: "pricebox" },
          stat("Listing ₸ / m²", fmt(pb.price_per_m2)),
          stat(`District ${pb.district_id || ""} median`, fmt(pb.median_kzt_m2)),
          stat("Ratio to median", pb.ratio_to_median != null ? (pb.ratio_to_median * 100).toFixed(0) + "%" : "—"))
      : el("div", { class: "pricebox none", text: "No district price comparison — requires a full price, area, district and date." });
    const flags = el("div", { class: "flags" },
      card.flags.length ? card.flags.map((f) => el("span", { class: "flag", text: f })) : el("span", { class: "meta", text: "No flags triggered" }));
    return [poster, price, flags];
  }
  const kv = (k, v) => el("div", {}, el("div", { class: "meta", text: k }), el("div", { class: "v", text: v == null || v === "" ? "—" : String(v) }));
  const stat = (k, v) => el("div", {}, el("div", { class: "meta", text: k }), el("div", { class: "big", text: v }));

  function guidance(ru, kk) {
    const body = el("div", { class: "advice", text: ru });
    const pills = el("div", { class: "pills" });
    const tabs = { RU: ru, KK: kk };
    Object.keys(tabs).forEach((k, i) => pills.append(el("button", { "aria-selected": String(i === 0), text: k, onclick: (e) => {
      pills.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b === e.currentTarget)));
      body.textContent = tabs[k];
    } })));
    return el("div", { class: "block" }, el("span", { class: "meta", text: "Due diligence · seller verification" }), el("div", { class: "tabs", style: "margin-top:14px" }, pills), body);
  }

  function evidenceList(items) {
    const wrap = el("div", { class: "block" }, el("span", { class: "meta", text: "02 / Evidence & flags" }));
    if (!items.length) { wrap.append(el("p", { class: "advice", text: "No supporting evidence items recorded." })); return wrap; }
    items.forEach((it) => {
      const d = el("details", { class: "ev" }, el("summary", {}, el("span", { class: "mono", text: String(it.index).padStart(2, "0") }), el("span", { class: "flag", text: it.flag || "record" }), el("span", { class: "meta", text: it.type || "" })));
      if (it.quote) d.append(el("div", { class: "quote", text: it.quote }));
      const { index, ...rest } = it;
      d.append(el("pre", { text: JSON.stringify(rest, null, 2) }));
      if (it.index === 1) d.open = true;
      wrap.append(d);
    });
    return wrap;
  }

  function highlighted(segments) {
    const p = el("p", { class: "rawtext" });
    segments.forEach((s) => p.append(s.flag ? el("mark", { class: "hl", title: s.flag, text: s.text }) : document.createTextNode(s.text)));
    return el("div", { class: "block" }, el("span", { class: "meta", text: "Advertisement · matched evidence highlighted" }), p);
  }

  function renderBuyer(res) {
    const d = $("#dossier");
    d.className = "dossier"; d.replaceChildren(...verdictCard(res.card), highlighted(res.segments), guidance(res.advice_ru, res.advice_kk), evidenceList(res.evidence));
    $("#detected").textContent = "Detected language: " + res.detected_language;
    d.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  /* ---------- buyer actions ---------- */
  async function analyze() {
    const text = $("#text").value;
    $("#toast").textContent = "";
    if (!text.trim()) { $("#toast").textContent = "Paste an advertisement first."; return; }
    const btn = $("#analyze"); btn.disabled = true; btn.textContent = "Analyzing…";
    try {
      const body = {
        text, language: state.lang, date: $("#date").value, district_id: $("#district").value, complex_id: $("#complex").value,
        price_kzt: $("#price").value ? parseInt($("#price").value, 10) : null, area_m2: $("#area").value ? parseFloat($("#area").value) : null,
      };
      const r = await api("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      renderBuyer(await r.json());
    } catch (e) { $("#toast").textContent = e.message; }
    finally { btn.disabled = false; btn.textContent = "Analyze advertisement"; }
  }
  $("#analyze").addEventListener("click", analyze);
  $("#clear").addEventListener("click", () => {
    ["text", "price", "area", "district", "complex"].forEach((i) => ($("#" + i).value = ""));
    $("#date").value = "2026-11-28"; $("#detected").textContent = "";
    $("#dossier").className = "dossier empty"; $("#dossier").replaceChildren(el("span", { text: "The verdict dossier appears here." }));
  });

  async function loadSamples() {
    try {
      const { samples } = await (await api("/api/samples")).json();
      const box = $("#samples");
      samples.forEach((s) => box.append(el("button", { class: "sample", style: `--c:${RISK_COLOR[s.risk]}`, onclick: () => {
        $("#text").value = s.text; $("#date").value = s.date || "2026-11-28"; $("#price").value = s.price_kzt || "";
        $("#area").value = s.area_m2 || ""; $("#district").value = s.district_id || ""; $("#complex").value = s.complex_id || "";
        analyze();
      } }, el("span", { class: "tag", text: riskLabel(s.risk) }), el("span", { class: "snip", text: s.text }), el("span", { class: "meta", text: `${s.id} · ${s.language || ""}` }))));
    } catch (_) {}
  }

  /* ---------- specialist ---------- */
  const COLS = [["listing_id", "Listing"], ["complex_id", "Complex"], ["match_status", "Match"], ["match_confidence", "Conf."], ["construction_scope", "Scope"], ["price_kind", "Price kind"], ["risk", "Risk"], ["flags", "Flags"], ["evidence_count", "Ev."]];
  const SORTABLE = new Set(["listing_id", "match_confidence", "risk", "evidence_count"]);

  function specQuery(extra = "") {
    const p = new URLSearchParams();
    const s = state.spec;
    s.risk.forEach((v) => p.append("risk", v)); s.match.forEach((v) => p.append("match", v)); s.flag.forEach((v) => p.append("flag", v));
    if (s.q) p.set("q", s.q); p.set("sort", s.sort); p.set("asc", String(s.asc));
    return p.toString();
  }

  function chips(boxId, values, set) {
    const box = $(boxId); box.replaceChildren();
    values.forEach((v) => box.append(el("button", { class: "chip", "aria-pressed": String(set.has(v)), text: v, onclick: () => { set.has(v) ? set.delete(v) : set.add(v); loadSpecialist(); } })));
  }

  async function loadSpecialist() {
    try {
      const data = await (await api("/api/specialist?" + specQuery())).json();
      const m = data.metrics;
      $("#metrics").replaceChildren(...[["Total listings", m.total, null], ["Red", m.red, "red"], ["Yellow", m.yellow, "yellow"], ["Green", m.green, "green"], ["Match rate", (m.match_rate * 100).toFixed(1) + "%", null]]
        .map(([k, v, c]) => el("div", { class: "metric" }, el("span", { class: "meta", text: k }), el("div", { class: "num", text: String(v), style: c ? `color:${RISK_COLOR[c]}` : null }))));
      chips("#f-risk", data.facets.risks, state.spec.risk); chips("#f-match", data.facets.matches, state.spec.match); chips("#f-flag", data.facets.flags, state.spec.flag);
      $("#matching").textContent = `${data.matching} matching listings`;
      $("#export").href = "/api/specialist/export.xlsx?" + specQuery();
      $("#thead").replaceChildren(el("tr", {}, ...COLS.map(([k, label]) => el("th", { onclick: () => {
        if (!SORTABLE.has(k)) return;
        state.spec.asc = state.spec.sort === k ? !state.spec.asc : false; state.spec.sort = k; loadSpecialist();
      } , text: label + (state.spec.sort === k ? (state.spec.asc ? " ↑" : " ↓") : "") }))));
      $("#tbody").replaceChildren(...data.rows.map((r) => el("tr", { onclick: () => openPanel(r.listing_id) },
        ...COLS.map(([k]) => {
          if (k === "risk") return el("td", {}, el("span", { class: "riskdot", style: `--c:${RISK_COLOR[r.risk]}`, text: riskLabel(r.risk) }));
          return el("td", { text: r[k] == null || r[k] === "" ? "—" : String(r[k]) });
        }))));
      $("#none").hidden = data.rows.length > 0;
    } catch (e) { $("#matching").textContent = e.message; }
  }
  let qTimer;
  $("#q").addEventListener("input", (e) => { clearTimeout(qTimer); qTimer = setTimeout(() => { state.spec.q = e.target.value; loadSpecialist(); }, 220); });
  $("#reset").addEventListener("click", () => {
    Object.assign(state.spec, { q: "", sort: "flag_count", asc: false }); ["risk", "match", "flag"].forEach((k) => state.spec[k].clear());
    $("#q").value = ""; loadSpecialist();
  });

  async function openPanel(id) {
    try {
      const d = await (await api("/api/specialist/" + encodeURIComponent(id))).json();
      $("#panel-title").textContent = "Evidence dossier · " + id;
      $("#panel-body").replaceChildren(...verdictCard(d.card), guidance(d.advice_ru, d.advice_kk), evidenceList(d.evidence));
      document.body.classList.add("panel-open"); $("#panel").setAttribute("aria-hidden", "false");
    } catch (e) { $("#matching").textContent = e.message; }
  }
  const closePanel = () => { document.body.classList.remove("panel-open"); $("#panel").setAttribute("aria-hidden", "true"); };
  $("#panel-close").addEventListener("click", closePanel); $("#scrim").addEventListener("click", closePanel);
  document.addEventListener("keydown", (e) => e.key === "Escape" && closePanel());

  loadSamples();
})();
