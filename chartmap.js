(function () {
  "use strict";
  const KEYS = ["SENSEX", "NIFTY", "BANKNIFTY"];
  const X = { intra: null, traps: null };
  const charts = {};
  const keyNow = () => { try { const k = localStorage.getItem("mp_key"); return KEYS.includes(k) ? k : "SENSEX"; } catch (e) { return "SENSEX"; } };
  async function get(p) { try { const r = await fetch(`${p}?v=${Date.now()}`); return r.ok ? await r.json() : null; } catch (e) { return null; } }
  const day = (t) => new Date(t * 1000).toISOString().slice(0, 10);
  const weekKey = (t) => { const d = new Date(t * 1000); const back = (d.getUTCDay() + 6) % 7; return new Date(d.getTime() - back * 864e5).toISOString().slice(0, 10); };
  const SHORT = { "1-year high": "1Y high", "1-year low": "1Y low", "Last session high": "Day high", "Last session low": "Day low",
                  "This week's high": "Week high", "This week's low": "Week low", "Last week's high": "Last wk high", "Last week's low": "Last wk low",
                  "Last month's high": "Last mo high", "Last month's low": "Last mo low", "Last quarter's high": "Last qtr high", "Last quarter's low": "Last qtr low" };
  const light = () => document.documentElement.classList.contains("light");

  function draw(el, key, height) {
    if (!el || !window.LightweightCharts) return;
    const I = X.intra && X.intra.instruments && X.intra.instruments[key];
    const T = (X.traps && X.traps.instruments && X.traps.instruments[key]) || {};
    if (charts[el.id]) { try { charts[el.id].remove(); } catch (e) {} delete charts[el.id]; }
    el.innerHTML = "";
    if (!I || !I.bars || I.bars.length < 10) return;
    const L = light();
    const chart = LightweightCharts.createChart(el, {
      autoSize: true, height,
      layout: { background: { type: "solid", color: L ? "#e3e3e3" : "transparent" }, textColor: L ? "#555" : "#8a96ad", fontSize: 11 },
      grid: { vertLines: { color: L ? "rgba(0,0,0,.04)" : "rgba(148,163,184,.06)" }, horzLines: { color: L ? "rgba(0,0,0,.04)" : "rgba(148,163,184,.06)" } },
      rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false, timeVisible: true, secondsVisible: false },
      crosshair: { mode: 0 }, handleScroll: false, handleScale: false,
    });
    charts[el.id] = chart;
    const down = L ? "#1a1a1a" : "#ef4444";
    const cs = chart.addCandlestickSeries({ upColor: "#4caf50", downColor: down, wickUpColor: "#4caf50", wickDownColor: down, borderVisible: false,
                                            priceLineColor: "#4caf50", priceLineStyle: 1 });
    const bars = I.bars.map((b) => ({ time: b.t, open: b.o, high: b.h, low: b.l, close: b.c }));
    cs.setData(bars);
    const tN = bars[bars.length - 1].time, close = bars[bars.length - 1].close;
    const seg = (from, to, price, color, title, style, width) => {
      const s = chart.addLineSeries({ color, lineWidth: width || 1, lineStyle: style || 0, priceLineVisible: false, lastValueVisible: !!title,
                                      title: title || "", crosshairMarkerVisible: false });
      s.setData([{ time: from, value: price }, { time: to, value: price }]);
    };
    const seen = {};
    bars.forEach((b) => { const w = weekKey(b.time); if (!seen[w]) { seen[w] = 1; seg(b.time, tN, b.open, "#3d3db8", "Weekly open", 0, 1); } });
    const F = T.focus || {};
    const yh = (F.range1y || {}).high, yl = (F.range1y || {}).low;
    if (yh && Math.abs(yh / close - 1) < 0.035) seg(bars[0].time, tN, yh, "#c62828", "1Y high", 0, 1);
    if (yl && Math.abs(yl / close - 1) < 0.035) seg(bars[0].time, tN, yl, "#c62828", "1Y low", 0, 1);
    [...(F.above || []).slice(0, 2), ...(F.below || []).slice(0, 2)].forEach((x) => {
      if (/^1-year/.test(x.name)) return;
      cs.createPriceLine({ price: x.price, color: L ? "#8a8a8a" : "#64748b", lineStyle: 2, lineWidth: 1, axisLabelVisible: true, title: SHORT[x.name] || x.name });
    });
    const d = T.daily || {};
    const mk = [];
    const todays = bars.filter((b) => day(b.time) === d.date);
    if (d.fh_high && todays.length >= 4) {
      seg(todays[0].time, todays[3].time, d.fh_high, "#9c27b0", "", 0, 2);
      seg(todays[0].time, todays[3].time, d.fh_low, "#9c27b0", "", 0, 2);
    }
    if ((d.kind === "rejection" || d.kind === "held") && todays.length) {
      const up = d.side === "PDH";
      const hit = todays.find((b) => (up ? b.high > d.pdh : b.low < d.pdl));
      if (hit) mk.push({ time: hit.time, position: up ? "aboveBar" : "belowBar", color: d.kind === "rejection" ? "#c62828" : "#2e7d32",
                         shape: up ? "arrowDown" : "arrowUp", text: d.kind === "rejection" ? "Fake move" : "Real move" });
    }
    const w = T.weekly || {};
    if ((w.kind === "rejection" || w.kind === "held") && w.level) {
      const wk = weekKey(tN), up = w.side === "PWH";
      const hit = bars.find((b) => weekKey(b.time) === wk && (up ? b.high > w.level : b.low < w.level));
      if (hit) mk.push({ time: hit.time, position: up ? "aboveBar" : "belowBar", color: w.kind === "rejection" ? "#c62828" : "#2e7d32",
                         shape: up ? "arrowDown" : "arrowUp", text: w.kind === "rejection" ? "Weekly sweep" : "Weekly break" });
    }
    mk.sort((a, b) => a.time - b.time);
    if (mk.length) cs.setMarkers(mk);
    chart.timeScale().fitContent();
  }

  function drawAll() {
    draw(document.getElementById("zenChart"), keyNow(), 300);
    draw(document.getElementById("proChart"), keyNow(), 380);
  }
  window.MP_MAP = { draw, drawAll };

  // theme toggle (light = default, like the TradingView chart)
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#themeBtn")) return;
    const on = document.documentElement.classList.toggle("light");
    try { localStorage.setItem("mp_theme", on ? "light" : "dark"); } catch (err) {}
    drawAll();
  });

  (async function () {
    [X.intra, X.traps] = await Promise.all([get("data/intraday.json"), get("data/traps.json")]);
    drawAll();
    document.addEventListener("click", (e) => { if (e.target.closest("#idxbar button")) setTimeout(drawAll, 50); });
  })();
})();
