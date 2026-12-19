(function () {
  "use strict";
  const esc = (s = "") => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const KEYS = ["SENSEX", "NIFTY", "BANKNIFTY"];
  const NAME = { SENSEX: "Sensex", NIFTY: "Nifty 50", BANKNIFTY: "Bank Nifty" };
  let N = null;
  const keyNow = () => { try { const k = localStorage.getItem("mp_key"); return KEYS.includes(k) ? k : "SENSEX"; } catch (e) { return "SENSEX"; } };
  async function get(p) { try { const r = await fetch(`${p}?v=${Date.now()}`); return r.ok ? await r.json() : null; } catch (e) { return null; } }
  function render() {
    const box = document.getElementById("kahani"); if (!box) return;
    const k = keyNow(), I = N && N.instruments && (N.instruments[k] || N.instruments.SENSEX);
    if (!I) { box.innerHTML = ""; return; }
    const t = N.tests || {};
    const tl = (x) => (x ? `<li>${esc(x.title)}: ${esc(x.summary)} — <b>${esc(x.verdict)}</b></li>` : "");
    const cls = I.tone === "up" ? "up" : I.tone === "down" ? "down" : "flat";
    box.innerHTML = `<div class="sec-head"><h2>Story · ${NAME[k] || k}</h2><p>What the market is doing on the daily chart, why, and what would change the view. A reading, not a forecast.</p></div>
      <div class="card" style="margin-bottom:12px"><div class="big-verdict ${({ up: "up", down: "down" })[(I.clarity || {}).state] || "flat"}" style="font-size:24px">${esc((I.clarity || {}).head || "")}</div><p class="body">${esc((I.clarity || {}).why || "")}</p></div>
      <div class="card" style="margin-bottom:12px"><div id="proChart" class="map-chart"></div></div>
      <div class="card"><div class="big-verdict ${cls}" style="font-size:18px">Bigger trend: ${esc(I.verdict)}</div><p class="body">${esc(I.summary)}</p>
        <div class="ix-grid" style="margin-top:8px">
          <div><h3>Why</h3><ul class="plain">${I.why.slice(0, 3).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>${I.why.length > 3 ? `<details class="ctx-wrap"><summary>${I.why.length - 3} more reasons</summary><ul class="plain">${I.why.slice(3).map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>` : ""}</div>
          <div><h3>Watch next</h3><ul class="plain">${I.watch.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
        </div>
        <details class="ctx-wrap"><summary>How these ICT ideas tested on Indian data</summary><ul class="plain">${tl(t.quarters)}${tl(t.smt_high)}${tl(t.smt_low)}</ul></details>
      </div>`;
    if (window.MP_MAP) window.MP_MAP.draw(document.getElementById("proChart"), k, 380);
  }
  window.MP_STORY = () => N;
  (async function () {
    N = await get("data/narrative.json");
    render();
    if (window.MP_RENDER) window.MP_RENDER();
    document.addEventListener("click", (e) => { if (e.target.closest("#idxbar button")) setTimeout(render, 0); });
  })();
})();
