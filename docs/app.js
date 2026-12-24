(() => {
  "use strict";
  const D = window.TOUR_DATA;
  const BIRDS = D.birds;
  const BY_CODE = Object.fromEntries(BIRDS.map(b => [b.c, b]));
  const STOP = Object.fromEntries(D.stops.map(s => [s.id, s]));
  const TIER = ["Rare in Jan", "Scarce", "Possible", "Likely"];
  const $ = s => document.querySelector(s);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---------- storage (safe) ----------
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } },
  };
  const DEFAULTS = { group: "day", value: "all", like: 2, seen: "all", target: false, endemic: false, hide: false, ck: false, sort: "shuffle", mode: "photo" };
  let S = Object.assign({}, DEFAULTS, store.get("abc_settings", {}));
  if (!S.v2) { S.sort = "shuffle"; S.v2 = true; store.set("abc_settings", S); } // flashcards default to random order
  let P = store.get("abc_progress", {}); // code -> box (0..3); 3 = mastered
  const saveS = () => store.set("abc_settings", S);
  const saveP = () => store.set("abc_progress", P);

  // day lookup: which tour days each stop is visited
  const STOP_DAYS = {};
  D.days.forEach(d => d.stops.forEach(s => (STOP_DAYS[s] = STOP_DAYS[s] || []).push(d.day)));

  // ---------- filtering ----------
  function scopeStops(st = S) {
    if (st.value === "all") return D.stops.map(s => s.id);
    if (st.group === "day") return D.days.find(d => d.day === +st.value).stops;
    if (st.group === "stop") return [+st.value];
    return D.stops.filter(s => s.region === st.value).map(s => s.id);
  }
  function scopeTier(b, st = S) {
    let t = -1;
    for (const s of scopeStops(st)) if (b.st[s] !== undefined) t = Math.max(t, b.st[s]);
    if (st.group === "day" && st.value !== "all" && b.t.includes(+st.value)) t = Math.max(t, 1);
    // on the tour checklist but no eBird January data at the hotspots: count as scarce for the whole trip
    if (t < 0 && b.ck && !Object.keys(b.st).length && st.value === "all") t = 1;
    return t;
  }
  function isTarget(b, st = S) {
    if (st.group === "day" && st.value !== "all") return b.t.includes(+st.value);
    if (st.value === "all") return b.t.length > 0;
    const days = new Set(scopeStops(st).flatMap(s => STOP_DAYS[s] || []));
    return b.t.some(d => days.has(d));
  }
  function filtered(st = S) {
    return BIRDS.filter(b => {
      const t = scopeTier(b, st);
      if (t < 0 || t < st.like) return false;
      if (st.seen === "new" && b.seen) return false;
      if (st.seen === "seen" && !b.seen) return false;
      if (st.target && !isTarget(b, st)) return false;
      if (st.endemic && !b.e) return false;
      if (st.ck && !b.ck) return false;
      if (st.hide && (P[b.c] || 0) >= 3) return false;
      return true;
    });
  }
  function sorted(list, forBrowse = false) {
    const l = list.slice();
    if (forBrowse && S.sort === "shuffle") return l.sort((a, b) => a.o - b.o);
    if (S.sort === "az") l.sort((a, b) => a.n.localeCompare(b.n));
    else if (S.sort === "like") l.sort((a, b) => scopeTier(b) - scopeTier(a) || a.o - b.o);
    else if (S.sort === "shuffle") for (let i = l.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [l[i], l[j]] = [l[j], l[i]]; }
    else l.sort((a, b) => a.o - b.o);
    return l;
  }
  function scopeLabel(st = S) {
    if (st.value === "all") return "Whole trip";
    if (st.group === "day") { const d = D.days.find(x => x.day === +st.value); return `Day ${d.day} · ${d.date} – ${d.title}`; }
    if (st.group === "stop") return STOP[+st.value].name;
    return st.value;
  }

  // ---------- rendering helpers ----------
  const img = (b, cls = "") => b.img
    ? `<img class="${cls}" src="img/${b.c}.jpg" alt="${esc(b.n)}" loading="lazy" decoding="async">`
    : `<div class="noimg">No photo yet</div>`;
  const bars = t => `<span class="lk l${t}" title="${TIER[t]}"><i></i><i></i><i></i></span>`;
  function tags(b) {
    const out = [];
    out.push(b.seen ? `<span class="tag seen">✓ Seen before</span>` : `<span class="tag lifer">★ Lifer</span>`);
    if (b.e === "E") out.push(`<span class="tag e">Endemic</span>`);
    if (b.e === "NE") out.push(`<span class="tag e">Near-endemic</span>`);
    if (b.t.length) out.push(`<span class="tag t">Target · Day ${b.t.join(", ")}</span>`);
    out.push(b.ck ? `<span class="tag ck">On tour checklist</span>` : `<span class="tag iucn">Not on tour checklist</span>`);
    if (b.intro) out.push(`<span class="tag iucn">Introduced</span>`);
    if (["nt", "vu", "en", "cr"].includes(b.iucn)) out.push(`<span class="tag iucn">IUCN ${b.iucn.toUpperCase()}</span>`);
    const box = P[b.c] || 0;
    if (box >= 3) out.push(`<span class="tag iucn">Mastered</span>`);
    return out.join("");
  }
  function whereList(b) {
    const inScope = new Set(scopeStops());
    const rows = Object.entries(b.st).map(([s, t]) => ({ s: +s, t }))
      .sort((a, c) => (inScope.has(c.s) - inScope.has(a.s)) || c.t - a.t || a.s - c.s);
    if (!rows.length) return `<p class="credit" style="font-size:13px">On the tour checklist, but no January eBird records at the tour hotspots, so it's possible somewhere along the route, not tied to a day.</p>`;
    return `<ul class="where">${rows.map(r => `
      <li style="${inScope.has(r.s) ? "" : "opacity:.6"}">${bars(r.t)}
        <span class="loc">${esc(STOP[r.s].name)}</span>
        <span class="days">Day ${STOP_DAYS[r.s].join(", ")}</span></li>`).join("")}</ul>`;
  }
  function backFace(b) {
    return `<div class="photo">${img(b)}</div>
      <div class="info">
        <h2>${esc(b.n)}</h2>
        <div class="sci">${esc(b.s)}</div>
        <div class="tags">${tags(b)}</div>
        ${whereList(b)}
        <div class="credit">Photo: ${esc(b.a || "—")} via iNaturalist ·
          <a href="https://ebird.org/species/${b.c}" target="_blank" rel="noopener">eBird</a>${b.w ? ` · <a href="${esc(b.w)}" target="_blank" rel="noopener">Wikipedia</a>` : ""}</div>
      </div>`;
  }

  // ---------- scope bar ----------
  function renderScope() {
    const list = filtered();
    const lifers = list.filter(b => !b.seen).length;
    const like = ["Rare too", "Scarce+", "Possible+", "Likely"][S.like];
    const extra = [S.ck && "tour checklist", S.target && "targets", S.endemic && "endemics", S.seen === "new" && "lifers only", S.seen === "seen" && "seen only", S.hide && "hiding mastered"].filter(Boolean);
    $("#scope").innerHTML = `<b>${esc(scopeLabel())}</b> · ${like}${extra.length ? " · " + extra.join(", ") : ""} · <b>${list.length}</b> birds (${lifers} lifers)`;
  }

  // ---------- study ----------
  let queue = [], idx = 0, flipped = false, stats = { good: 0, again: 0 };
  function startDeck() {
    queue = sorted(filtered()).map(b => b.c);
    idx = 0; stats = { good: 0, again: 0 };
    renderScope();
    showCard();
  }
  function showCard() {
    const done = idx >= queue.length;
    $("#done").hidden = !done;
    $("#card-wrap").hidden = done;
    $("#actions").hidden = done;
    $("#bar").style.width = queue.length ? (100 * idx / queue.length) + "%" : "0";
    if (done) {
      $("#done-text").textContent = queue.length
        ? `${stats.good} known · ${stats.again} to review again. Mastered overall: ${Object.values(P).filter(v => v >= 3).length}/${BIRDS.length}.`
        : "No birds match these filters. Open the filter menu to widen them.";
      $("#deckinfo").textContent = "";
      return;
    }
    const b = BY_CODE[queue[idx]];
    flipped = false;
    const card = $("#card");
    card.style.transition = "none";          // snap back without showing the old answer
    card.classList.remove("flipped");
    $("#back").innerHTML = "";
    void card.offsetWidth;
    card.style.transition = "";
    $("#btn-reveal").textContent = "Show answer";
    $("#front").innerHTML = S.mode === "photo"
      ? `<div class="photo">${img(b)}</div><div class="hint">Tap the card to reveal · swipe → if you knew it</div>`
      : `<div class="namefront"><div><h2>${esc(b.n)}</h2><i>${esc(b.s)}</i><p class="hint">Picture it, then tap to check</p></div></div>`;
    const box = P[b.c] || 0;
    $("#deckinfo").innerHTML = `<span>${idx + 1} / ${queue.length}</span><span>${"●".repeat(box)}${"○".repeat(3 - box)} mastery</span>`;
    $("#btn-reveal").hidden = false;
    $("#btn-again").disabled = $("#btn-good").disabled = true;
    // preload next images
    for (let k = 1; k <= 3; k++) { const n = BY_CODE[queue[idx + k]]; if (n && n.img) new Image().src = `img/${n.c}.jpg`; }
  }
  function flip() {
    if (idx >= queue.length) return;
    const b = BY_CODE[queue[idx]];
    $("#back").innerHTML = backFace(b);
    flipped = !flipped;
    $("#card").classList.toggle("flipped", flipped);
    $("#btn-reveal").textContent = flipped ? (S.mode === "photo" ? "Show photo" : "Show name") : "Show answer";
    $("#btn-again").disabled = $("#btn-good").disabled = false;
  }
  function grade(ok) {
    if (idx >= queue.length) return;
    if (!flipped) { flip(); return; }
    const c = queue[idx];
    if (ok) { P[c] = Math.min(3, (P[c] || 0) + 1); stats.good++; idx++; }
    else {
      P[c] = 0; stats.again++;
      queue.splice(idx, 1);
      queue.splice(Math.min(queue.length, idx + 4), 0, c); // see it again in a few cards
    }
    saveP();
    showCard();
  }
  $("#card").addEventListener("click", flip);
  $("#btn-reveal").addEventListener("click", flip);
  $("#btn-good").addEventListener("click", () => grade(true));
  $("#btn-again").addEventListener("click", () => grade(false));
  $("#btn-restart").addEventListener("click", startDeck);
  // swipe
  let sx = null, sy = null;
  $("#card").addEventListener("touchstart", e => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, { passive: true });
  $("#card").addEventListener("touchend", e => {
    if (sx === null) return;
    const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    sx = null;
    if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 1.5) { e.preventDefault(); if (flipped) grade(dx > 0); else flip(); }
  });
  document.addEventListener("keydown", e => {
    if (!$("#tab-study").classList.contains("active") || $("#sheet").classList.contains("open")) return;
    if (e.key === " " || e.key === "Enter") { e.preventDefault(); flip(); }
    if (e.key === "ArrowRight") grade(true);
    if (e.key === "ArrowLeft") grade(false);
  });

  // ---------- browse ----------
  function renderGrid() {
    const q = $("#search").value.trim().toLowerCase();
    const list = q ? sorted(BIRDS.filter(b => b.n.toLowerCase().includes(q) || b.s.toLowerCase().includes(q)), true) : sorted(filtered(), true);
    $("#grid").innerHTML = `<div class="legend" style="grid-column:1/-1">
        <span><i class="dot seen"></i>seen before</span><span><i class="dot lifer"></i>lifer</span>
        <span><i class="dot e"></i>endemic</span><span><i class="dot t"></i>itinerary target</span>
        <span>${list.length} birds${q ? " (all trip birds)" : ""}</span></div>` +
      list.map(b => `<button class="tile" data-c="${b.c}">
        <div class="th">${b.img ? `<img src="img/${b.c}.jpg" alt="" loading="lazy" decoding="async">` : ""}</div>
        <div class="nm">${esc(b.n)}<div class="mini">
          <i class="dot ${b.seen ? "seen" : "lifer"}"></i>${b.e ? '<i class="dot e"></i>' : ""}${b.t.length ? '<i class="dot t"></i>' : ""}
          ${scopeTier(b) >= 0 ? bars(scopeTier(b)) : ""}</div></div></button>`).join("");
  }
  $("#search").addEventListener("input", renderGrid);
  $("#grid").addEventListener("click", e => {
    const t = e.target.closest(".tile"); if (!t) return;
    const b = BY_CODE[t.dataset.c];
    $("#modal").innerHTML = `<div class="face back"><button class="icon-btn close" aria-label="Close">✕</button>${backFace(b)}</div>`;
    $("#modal").hidden = $("#modal-bg").hidden = false;
  });
  const closeModal = () => { $("#modal").hidden = $("#modal-bg").hidden = true; };
  $("#modal-bg").addEventListener("click", closeModal);
  $("#modal").addEventListener("click", e => { if (e.target.closest(".close")) closeModal(); });

  // ---------- trip ----------
  function renderTrip() {
    const rows = D.days.map(d => {
      const st = Object.assign({}, S, { group: "day", value: String(d.day), seen: "all", target: false, endemic: false, hide: false, ck: false });
      const list = filtered(st);
      const lifers = list.filter(b => !b.seen).length;
      return `<button class="daycard" data-day="${d.day}">
        <div class="num">${d.day}</div>
        <div><div class="t1">${esc(d.title)}</div><div class="t2">${d.date} · ${d.stops.map(s => esc(STOP[s].name)).join(" + ")}</div></div>
        <div class="stat"><b>${list.length}</b>${lifers} lifers</div></button>`;
    }).join("");
    const mastered = Object.values(P).filter(v => v >= 3).length;
    $("#trip").innerHTML = `<p style="color:var(--muted);margin:4px 0 12px">Epic Andes &amp; Anaime · Jan 4–17, 2027 · ${BIRDS.length} species recorded at tour sites (${BIRDS.filter(b => b.ck).length} on the tour checklist) ·
      ${BIRDS.filter(b => !b.seen).length} would be lifers · ${mastered} mastered. Counts below follow your likelihood setting. Tap a day to study it.</p>` + rows;
    $("#credits").innerHTML = `Data: ${esc(D.source)}, built ${D.built}. Likelihood comes from eBird January frequency at each site.
      Photos: iNaturalist contributors (credited on each card). Seen-before status comes from your eBird life list.`;
  }
  $("#trip").addEventListener("click", e => {
    const t = e.target.closest(".daycard"); if (!t) return;
    S.group = "day"; S.value = t.dataset.day; saveS();
    switchTab("study"); startDeck();
  });

  // ---------- tabs ----------
  function switchTab(name) {
    document.querySelectorAll(".tabs button").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
    document.querySelectorAll(".tab").forEach(t => t.classList.toggle("active", t.id === "tab-" + name));
    if (name === "browse") renderGrid();
    if (name === "trip") renderTrip();
  }
  document.querySelector(".tabs").addEventListener("click", e => { const b = e.target.closest("button"); if (b) switchTab(b.dataset.tab); });

  // ---------- filter sheet ----------
  let draft = null;
  function openSheet() {
    draft = Object.assign({}, S);
    renderSheet();
    $("#sheet").classList.add("open"); $("#sheet").setAttribute("aria-hidden", "false");
    $("#sheet-bg").hidden = false;
  }
  function closeSheet() {
    $("#sheet").classList.remove("open"); $("#sheet").setAttribute("aria-hidden", "true");
    $("#sheet-bg").hidden = true;
  }
  function seg(id, key) {
    document.querySelectorAll(`${id} button`).forEach(b => b.classList.toggle("on", String(draft[key]) === b.dataset.v));
  }
  function renderSheet() {
    seg("#f-group", "group"); seg("#f-like", "like"); seg("#f-seen", "seen"); seg("#f-sort", "sort"); seg("#f-mode", "mode");
    $("#f-ck").checked = draft.ck; $("#f-target").checked = draft.target; $("#f-endemic").checked = draft.endemic; $("#f-hide").checked = draft.hide;
    let opts = [{ v: "all", l: "Whole trip" }];
    if (draft.group === "day") opts = opts.concat(D.days.map(d => ({ v: String(d.day), l: `Day ${d.day}`, s: d.title })));
    if (draft.group === "stop") opts = opts.concat(D.stops.map(s => ({ v: String(s.id), l: s.name })));
    if (draft.group === "region") opts = opts.concat(D.regions.map(r => ({ v: r, l: r })));
    $("#f-value").innerHTML = opts.map(o => `<button data-v="${esc(o.v)}" class="${String(draft.value) === o.v ? "on" : ""}" title="${esc(o.s || "")}">${esc(o.l)}${o.s ? `<small>${esc(o.s)}</small>` : ""}</button>`).join("");
    $("#f-count").textContent = `${filtered(draft).length} birds`;
  }
  function bindSeg(id, key, num) {
    $(id).addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      draft[key] = num ? +b.dataset.v : b.dataset.v;
      if (key === "group") draft.value = "all";
      renderSheet();
    });
  }
  bindSeg("#f-group", "group"); bindSeg("#f-like", "like", true); bindSeg("#f-seen", "seen"); bindSeg("#f-sort", "sort"); bindSeg("#f-mode", "mode");
  bindSeg("#f-value", "value");
  ["ck", "target", "endemic", "hide"].forEach(k => $("#f-" + k).addEventListener("change", e => { draft[k] = e.target.checked; renderSheet(); }));
  $("#btn-filter").addEventListener("click", openSheet);
  $("#scope").addEventListener("click", openSheet);
  $("#btn-close").addEventListener("click", closeSheet);
  $("#sheet-bg").addEventListener("click", closeSheet);
  $("#btn-apply").addEventListener("click", () => {
    S = draft; saveS(); closeSheet();
    switchTab("study"); startDeck();
  });
  $("#btn-reset").addEventListener("click", () => {
    if (confirm("Reset all mastery progress?")) { P = {}; saveP(); startDeck(); closeSheet(); }
  });

  // ---------- offline ----------
  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  } else {
    $("#btn-offline").disabled = true;
    $("#offline-text").textContent = "Offline saving works once the app is opened from a web address (http/https), not a local file.";
  }
  $("#btn-offline").addEventListener("click", async () => {
    if (!("caches" in window)) return;
    const btn = $("#btn-offline"); btn.disabled = true;
    const cache = await caches.open("abc-img-v1");
    const urls = BIRDS.filter(b => b.img).map(b => `img/${b.c}.jpg`);
    let n = 0, fail = 0;
    const work = urls.slice();
    async function worker() {
      while (work.length) {
        const u = work.pop();
        try {
          if (!(await cache.match(u))) { const r = await fetch(u); if (r.ok) await cache.put(u, r); else fail++; }
        } catch { fail++; }
        n++;
        if (n % 10 === 0 || n === urls.length) $("#offline-text").textContent = `Saving photos… ${n}/${urls.length}`;
      }
    }
    await Promise.all([worker(), worker(), worker(), worker()]);
    $("#offline-text").textContent = fail ? `Saved ${n - fail}/${urls.length}. ${fail} failed, so tap again to retry.` : `All ${urls.length} photos saved for offline use.`;
    btn.disabled = false; btn.textContent = "Re-check photos";
  });

  startDeck();
})();
