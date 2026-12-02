(function () {
  "use strict";
  const KEYS = ["SENSEX", "NIFTY", "BANKNIFTY"];
  const NAMES = { SENSEX: "Sensex", NIFTY: "Nifty 50", BANKNIFTY: "Bank Nifty" };
  const X = { intra: null, traps: null };
  const charts = {};
  const keyNow = () => { try { const k = localStorage.getItem("mp_key"); return KEYS.includes(k) ? k : "SENSEX"; } catch (e) { return "SENSEX"; } };
  async function get(p) { try { const r = await fetch(`${p}?v=${Date.now()}`); return r.ok ? await r.json() : null; } catch (e) { return null; } }
  const day = (t) => new Date(t * 1000).toISOString().slice(0, 10);
  const weekKey = (t) => { const d = new Date(t * 1000); const back = (d.getUTCDay() + 6) % 7; return new Date(d.getTime() - back * 864e5).toISOString().slice(0, 10); };
  const fmt = (x) => Number(x).toLocaleString("en-IN", { maximumFractionDigits: 2 });
  const SHORT = { "1-year high": "1Y high", "1-year low": "1Y low", "Last session high": "Day high", "Last session low": "Day low",
                  "This week's high": "Week high", "This week's low": "Week low", "Last week's high": "Last wk high", "Last week's low": "Last wk low",
                  "Last month's high": "Last mo high", "Last month's low": "Last mo low", "Last quarter's high": "Last qtr high", "Last quarter's low": "Last qtr low" };
  const light = () => document.documentElement.classList.contains("light");

  function draw(el, key, full) {
    if (!el || !window.LightweightCharts) return;
    const I = X.intra && X.intra.instruments && X.intra.instruments[key];
    const T = (X.traps && X.traps.instruments && X.traps.instruments[key]) || {};
    if (charts[el.id]) { try { charts[el.id].remove(); } catch (e) {} delete charts[el.id]; }
    el.innerHTML = "";
    if (!I || !I.bars || I.bars.length < 10) return;
    el.style.position = "relative";
    const L = light();
    const chart = window.MP_CREATE(LightweightCharts.createChart, el, {
      autoSize: true,
      layout: { background: { type: "solid", color: L ? "#e3e3e3" : "transparent" }, textColor: L ? "#555" : "#8a96ad", fontSize: 11 },
      grid: { vertLines: { color: L ? "rgba(0,0,0,.04)" : "rgba(148,163,184,.06)" }, horzLines: { color: L ? "rgba(0,0,0,.04)" : "rgba(148,163,184,.06)" } },
      rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false, timeVisible: true, secondsVisible: false, rightOffset: 3, fixLeftEdge: true, fixRightEdge: true, lockVisibleTimeRangeOnResize: true },
      crosshair: { mode: 0 },
      handleScroll: full ? true : { mouseWheel: false, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: false },
      handleScale: full ? true : { mouseWheel: false, pinch: true, axisPressedMouseMove: { time: true, price: true }, axisDoubleClickReset: { time: true, price: true } },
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
    // weekly opens: only real week starts (skip a partial first week)
    const seen = {}, firstWeek = weekKey(bars[0].time), firstIsMonday = new Date(bars[0].time * 1000).getUTCDay() === 1;
    bars.forEach((b) => {
      const w = weekKey(b.time);
      if (seen[w]) return;
      seen[w] = 1;
      if (w === firstWeek && !firstIsMonday) return;
      seg(b.time, tN, b.open, "#3d3db8", "Weekly open", 0, 1);
    });
    // nearest unfilled 15-min FVG above / below (ICT idea, not proven) + today's unfilled opening gap (tested: draws price)
    const fv = [];
    for (let i = 2; i < bars.length; i++) {
      const a = bars[i - 2], c = bars[i];
      if (c.low > a.high && (c.low - a.high) / c.close > 0.0005) fv.push({ t: a.time, lo: a.high, hi: c.low, i });
      if (c.high < a.low && (a.low - c.high) / c.close > 0.0005) fv.push({ t: a.time, lo: c.high, hi: a.low, i });
    }
    const openG = fv.filter((g) => { const l = bars.slice(g.i + 1); return !l.length || !(Math.min(...l.map((b) => b.low)) <= g.lo && Math.max(...l.map((b) => b.high)) >= g.hi); });
    const up = openG.filter((g) => g.lo > close).sort((x, y) => x.lo - y.lo)[0];
    const dn = openG.filter((g) => g.hi < close).sort((x, y) => y.hi - x.hi)[0];
    [up, dn].forEach((g) => { if (g) { seg(g.t, tN, g.hi, "#d4a24c", "FVG", 1, 1); seg(g.t, tN, g.lo, "#d4a24c", "", 1, 1); } });
    const lastDay = day(tN), tb = bars.filter((b) => day(b.time) === lastDay), pb = bars.filter((b) => day(b.time) < lastDay);
    if (tb.length && pb.length) {
      const pc = pb[pb.length - 1].close, o = tb[0].open;
      const filled = tb.some((b) => b.low <= pc && b.high >= pc);
      if (Math.abs(o - pc) / pc > 0.0015 && !filled) seg(tb[0].time, tN, pc, "#0d9488", "Gap fill", 2, 1);
    }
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
    requestAnimationFrame(() => chart.timeScale().fitContent());
    setTimeout(() => chart.timeScale().fitContent(), 400);

    // toolbar: OHLC readout + reset + expand
    const tools = document.createElement("div");
    tools.className = "ct-tools";
    tools.innerHTML = `<span class="ct-ohlc"></span><span class="ct-btns"><button class="ct-reset" data-id="${el.id}" title="Reset view">Reset</button>${full ? "" : `<button class="ct-expand" data-key="${key}" title="Full screen">⤢ Expand</button>`}</span>`;
    el.appendChild(tools);
    const ohlc = tools.querySelector(".ct-ohlc");
    const last = bars[bars.length - 1];
    const show = (b) => { ohlc.textContent = b ? `O ${fmt(b.open)}  H ${fmt(b.high)}  L ${fmt(b.low)}  C ${fmt(b.close)}` : ""; };
    show(last);
    chart.subscribeCrosshairMove((p) => { const b = p && p.seriesData && p.seriesData.get(cs); show(b || last); });
  }

  function drawAll() {
    draw(document.getElementById("zenChart"), keyNow(), false);
    draw(document.getElementById("proChart"), keyNow(), false);
    const ov = document.getElementById("chartFull");
    if (ov && ov.classList.contains("on")) draw(document.getElementById("cfChart"), ov.dataset.key || keyNow(), true);
  }

  function openFull(key) {
    let ov = document.getElementById("chartFull");
    if (!ov) {
      ov = document.createElement("div");
      ov.id = "chartFull";
      ov.innerHTML = '<div class="cf-bar"><b id="cfTitle"></b><span><button id="cfClose" title="Close">✕ Close</button></span></div><div id="cfChart"></div>';
      document.body.appendChild(ov);
    }
    ov.dataset.key = key;
    ov.classList.add("on");
    document.body.style.overflow = "hidden";
    document.getElementById("cfTitle").textContent = `${NAMES[key] || key} · 15 min · last 10 sessions`;
    requestAnimationFrame(() => draw(document.getElementById("cfChart"), key, true));
  }
  function closeFull() {
    const ov = document.getElementById("chartFull");
    if (!ov) return;
    if (charts.cfChart) { try { charts.cfChart.remove(); } catch (e) {} delete charts.cfChart; }
    ov.classList.remove("on");
    document.body.style.overflow = "";
  }

  window.MP_MAP = { draw: (el, key) => draw(el, key, false), drawAll };

  document.addEventListener("click", (e) => {
    const ex = e.target.closest(".ct-expand");
    if (ex) { openFull(ex.dataset.key); return; }
    const rs = e.target.closest(".ct-reset");
    if (rs && charts[rs.dataset.id]) { charts[rs.dataset.id].timeScale().fitContent(); charts[rs.dataset.id].priceScale("right").applyOptions({ autoScale: true }); return; }
    if (e.target.closest("#cfClose")) { closeFull(); return; }
    if (e.target.closest("#themeBtn")) {
      const on = document.documentElement.classList.toggle("light");
      try { localStorage.setItem("mp_theme", on ? "light" : "dark"); } catch (err) {}
      drawAll();
    }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeFull(); });

  (async function () {
    [X.intra, X.traps, X.pre] = await Promise.all([get("data/intraday.json"), get("data/traps.json"), get("data/preopen.json")]);
    window.MP_PRE = () => X.pre;
    if (window.MP_RENDER) window.MP_RENDER();
    drawAll();
    document.addEventListener("click", (e) => { if (e.target.closest("#idxbar button")) setTimeout(drawAll, 50); });
  })();
})();
