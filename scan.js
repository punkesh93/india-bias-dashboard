(function () {
  "use strict";
  const esc = (s = "") => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = (v, d = 0) => (v == null || isNaN(v) ? "–" : Number(v).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }));
  const pct = (v) => (v == null ? "" : (v > 0 ? "+" : "") + num(v, 2) + "%");
  const X = { scan: null, news: null };
  async function get(p) { try { const r = await fetch(`${p}?v=${Date.now()}`); return r.ok ? await r.json() : null; } catch (e) { return null; } }
  const LAB = { rejection: ["Trap 🪤", "rej"], held: ["Breakout held 🚀", "held"] };
  const SIDE = { PDH: "prev-day high", PDL: "prev-day low", PWH: "last week's high", PWL: "last week's low" };
  const SIDE_HI = { PDH: "kal ka high", PDL: "kal ka low", PWH: "last week ka high", PWL: "last week ka low" };
  const ago = (iso) => { if (!iso) return ""; const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60000)); return m < 60 ? `${m}m ago` : m < 1440 ? `${Math.round(m / 60)}h ago` : `${Math.round(m / 1440)}d ago`; };
  const pick = (rows, f) => rows.filter((r) => r[f] && (r[f].kind === "rejection" || r[f].kind === "held"))
    .sort((a, b) => (a[f].kind === b[f].kind ? Math.abs(b[f].move || 0) - Math.abs(a[f].move || 0) : a[f].kind === "rejection" ? -1 : 1));

  function valText(v) {
    if (!v || !v.daily) return "Stock-level statistics are being computed.";
    const f = (x, w) => (x.verdict === "Holds"
      ? `${w}: after a trap the ${w === "Daily" ? "day" : "week"} closed back inside ${x.rej} vs ${x.brk} when the break held (${x.rej_n} vs ${x.brk_n} cases) — validated.`
      : `${w}: not validated on stocks (${x.rej} vs ${x.brk}, z ${x.z}) — treat as situations, not statistics.`);
    return `Tested on ${v.stocks} large caps. ${f(v.daily, "Daily")} ${v.weekly ? f(v.weekly, "Weekly") : ""} Stocks move together, so the bar is stricter (z ≥ 3).`;
  }

  function heavyCard() {
    const H = X.heavy;
    if (!H || !H.today || !H.today.n) return "";
    const t = H.today;
    const rows = t.rows.map((r) => `<tr><td><b>${esc(r.sym)}</b></td><td>${r.green ? "🟢" : "🔴"}</td><td>${esc(r.sit)}</td><td>${pct(r.move)}</td></tr>`).join("");
    const tests = (H.tests || []).map((x) => `<li>${esc(x.title)}: ${esc(x.summary || "")} — <b>${esc(x.bias)}</b></li>`).join("");
    return `<div class="card" style="margin-bottom:12px"><h3>Top ${t.n} Sensex heavyweights · ${esc(t.date || "")}</h3>
      <div class="ohlc"><span>Green first hour <b>${t.green}/${t.n}</b></span><span>Held above yesterday's high <b>${t.up}</b></span><span>Held below yesterday's low <b>${t.down}</b></span></div>
      <p class="body"><b>Read: ${esc(H.lean || "No clear edge")}</b> — ${esc(H.lean_why || "")}</p>
      <div class="scroll"><table class="bt-t"><tr><th>Stock</th><th>1st hour</th><th>Situation</th><th>Move</th></tr>${rows}</table></div>
      <details class="ctx-wrap"><summary>Tested heavyweight patterns (stats)</summary><ul class="plain">${tests}</ul></details>
      <p class="sub">Tested on 2 years of hourly data: does heavyweight confirmation or divergence at 10:15 say whether Sensex closes above or below its 10:15 price? A lean is shown only with ≥40 cases, |z| ≥ 2 and both halves agreeing.</p></div>`;
  }
  function heavySimple() {
    const H = X.heavy, t = H.today;
    return `<div class="s-card"><div class="s-h">Sensex heavyweights 🏋️ (pehla ghanta)</div>
      <p class="body"><b>${t.green}/${t.n}</b> bade stocks green · kal ke high ke upar hold: <b>${t.up}</b> · kal ke low ke neeche hold: <b>${t.down}</b></p>
      <p class="body"><b>${esc(H.lean_hi || "No clear edge ↔️")}</b> — ${esc(H.lean_why_hi || "")}</p>
      <p class="hint">Sensex inhi stocks se chalta hai. Lean sirf tab dikhta hai jab 2 saal ke data mein clear edge mila ho.</p></div>`;
  }
  function renderScanner() {
    const box = document.getElementById("scanner"); if (!box) return;
    const S = X.scan;
    const head = `<div class="sec-head"><h2>Sensex heavyweights</h2><p>What Sensex's biggest stocks did in the first hour — do they confirm the index or diverge? The full large-cap list is folded below.</p></div>`;
    if (!S || !S.rows) { box.innerHTML = head + `<div class="card muted">Scanner data not built yet.</div>`; return; }
    const D = pick(S.rows, "daily"), W = pick(S.rows, "weekly");
    const dRow = (r) => { const d = r.daily, l = LAB[d.kind];
      return `<tr><td><b>${esc(r.sym)}</b></td><td><span class="trap-k ${l[1]}">${l[0]}</span></td><td>${SIDE[d.side] || "–"} ${num(d.level, 1)}</td><td>${num(d.fh_low, 1)}–${num(d.fh_high, 1)}</td><td>${pct(d.move)}</td><td>${d.complete ? (d.back_inside ? "back inside ✓" : "beyond") : "in progress"}</td></tr>`; };
    const wRow = (r) => { const w = r.weekly, l = LAB[w.kind];
      return `<tr><td><b>${esc(r.sym)}</b></td><td><span class="trap-k ${l[1]}">${l[0]}</span></td><td>${SIDE[w.side] || "–"} ${num(w.level, 1)}</td><td>${num(w.close, 1)}</td><td>${w.back_inside ? "back inside" : "beyond"}</td></tr>`; };
    const any = S.rows.find((r) => r.daily && r.daily.date);
    box.innerHTML = head + heavyCard() + `<details class="ctx-wrap"><summary>All ${S.scanned} large caps — first-hour and weekly sweeps</summary><div class="ix-grid">
      <div class="card"><h3>Today (first hour) · ${esc(any ? any.daily.date : "–")}</h3>${D.length
        ? `<div class="scroll"><table class="bt-t"><tr><th>Stock</th><th>Situation</th><th>Level</th><th>First hour</th><th>Move</th><th>Status</th></tr>${D.map(dRow).join("")}</table></div>`
        : `<p class="muted">No large cap swept yesterday's high/low in the first hour.</p>`}</div>
      <div class="card"><h3>This week (first day)</h3>${W.length
        ? `<div class="scroll"><table class="bt-t"><tr><th>Stock</th><th>Situation</th><th>Level</th><th>Close</th><th>Now</th></tr>${W.map(wRow).join("")}</table></div>`
        : `<p class="muted">No weekly sweeps this week.</p>`}</div>
    </div><p class="sub" style="margin-top:8px">${esc(valText(S.validation))}</p></details>`;
  }

  function renderNews() {
    const box = document.getElementById("news"); if (!box) return;
    const N = X.news;
    const head = `<div class="sec-head"><h2>News · context</h2><p>Latest headlines that move Indian markets — Fed and US rates, dollar/rupee, RBI, FII flows, crude, global risk, India markets. Headlines and links only. Context, not signals.</p></div>`;
    if (!N || !N.items || !N.items.length) { box.innerHTML = head + `<div class="card muted">No headlines yet.</div>`; return; }
    const order = ["Fed / US rates", "Dollar / Rupee", "RBI / India macro", "FII flows", "Crude oil", "Global risk", "India markets"];
    const groups = order.map((t) => [t, N.items.filter((x) => (x.tags || [])[0] === t).slice(0, 5)]).filter((g) => g[1].length);
    box.innerHTML = head + `<div class="bt-grid">${groups.map(([t, l]) => `<div class="card"><h3>${esc(t)}</h3>${l.map((x) =>
      `<div class="news-i"><a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.title)}</a><small>${esc(x.source)} · ${ago(x.time)}</small></div>`).join("")}</div>`).join("")}</div>
      ${N.failed && N.failed.length ? `<p class="sub">Unavailable right now: ${esc(N.failed.join(", "))}</p>` : ""}`;
  }

  window.MP_SCAN = {
    simple() {
      let h = "";
      const S = X.scan;
      if (X.heavy && X.heavy.today && X.heavy.today.n) {
        h += ""; // heavyweights shown in story
      } else if (S && S.rows) {
        const D = pick(S.rows, "daily").slice(0, 6), v = S.validation && S.validation.daily;
        h += `<div class="s-card"><div class="s-h">Stocks scanner 🔎 (aaj ka first hour)</div>${D.length
          ? `<ul class="ticks">${D.map((r) => `<li><b>${esc(r.sym)}</b> — ${SIDE_HI[r.daily.side] || ""} ${num(r.daily.level, 1)} ${r.daily.kind === "rejection" ? "sweep + rejection 🪤" : "break + hold 🚀"}</li>`).join("")}</ul>`
          : `<p class="body">Aaj kisi large-cap stock ne pehle ghante mein kal ka high/low sweep nahi kiya.</p>`}
          <p class="hint">${v && v.verdict === "Holds" ? `Stocks pe tested: trap ke baad ${v.rej} din range ke andar close (hold par ${v.brk}).` : "Stocks pe yeh stat abhi validate nahi hua — sirf situation dekho."}</p></div>`;
      }
      const N = X.news;
      if (N && N.items && N.items.length) {
        const top = N.items.filter((x) => (x.w || 0) >= 3).sort((a, b) => (b.w || 0) - (a.w || 0) || (a.time < b.time ? 1 : -1)).slice(0, 5);
        const L = top.length ? top : N.items.slice(0, 5);
        h += `<div class="s-card"><div class="s-h">Aaj ki khabar 📰 (context)</div>${L.map((x) =>
          `<div class="news-i"><span class="ntag">${esc((x.tags || [])[0] || "")}</span><a href="${esc(x.link)}" target="_blank" rel="noopener">${esc(x.title)}</a><small>${esc(x.source)} · ${ago(x.time)}</small></div>`).join("")}
          <p class="hint">Sirf headlines — signal nahi. Dollar, US rates aur crude ka asar rupee aur FII flows pe padta hai.</p></div>`;
      }
      return h;
    },
  };

  (async function () {
    [X.scan, X.news, X.heavy] = await Promise.all([get("data/scan.json"), get("data/news.json"), get("data/heavy.json")]);
    renderScanner(); renderNews();
    if (window.MP_RENDER) window.MP_RENDER();
  })();
})();
