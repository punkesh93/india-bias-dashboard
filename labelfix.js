/* labelfix.js
   1) Merges chart labels that sit at (almost) the same price and shortens long names.
   2) Keeps empty space on the right of the chart so the newest candles are not hidden
      behind the price labels, and unlocks the right edge so the chart can be dragged left.
   Works by wrapping LightweightCharts.createChart, so chartmap.js needs no changes. */
(function () {
  "use strict";
  const LC = window.LightweightCharts;
  if (!LC || !LC.createChart || LC.__mpLabelFix) return;
  LC.__mpLabelFix = true;

  const PAD = window.innerWidth < 600 ? 10 : 14; // empty bars on the right
  const TOL = 0.0006;                             // labels within 0.06% are merged
  const SHORT = {
    "Last mo high": "Mo high", "Last mo low": "Mo low",
    "Weekly open": "Wk open", "Week high": "Wk high", "Week low": "Wk low",
    "Last session high": "Prev high", "Last session low": "Prev low",
    "This week's high": "Wk high", "This week's low": "Wk low",
  };

  function fixTS(o) {
    const c = Object.assign({}, o || {});
    c.fixRightEdge = false;
    if (c.rightOffset == null || c.rightOffset < PAD) c.rightOffset = PAD;
    return c;
  }

  const orig = LC.createChart;
  LC.createChart = function () {
    const args = Array.prototype.slice.call(arguments);
    const opts = Object.assign({}, args[1] || {});
    opts.timeScale = fixTS(opts.timeScale);
    args[1] = opts;
    const chart = orig.apply(this, args);

    /* ---------- time scale: keep right padding ---------- */
    if (typeof chart.applyOptions === "function") {
      const ao = chart.applyOptions.bind(chart);
      chart.applyOptions = function (o) {
        const c = Object.assign({}, o || {});
        if (c.timeScale) c.timeScale = fixTS(c.timeScale);
        return ao(c);
      };
    }
    if (typeof chart.timeScale === "function") {
      const tsOrig = chart.timeScale.bind(chart);
      chart.timeScale = function () {
        const ts = tsOrig();
        if (ts && !ts.__mpPad) {
          ts.__mpPad = true;
          const tao = ts.applyOptions.bind(ts);
          ts.applyOptions = function (o) { return tao(fixTS(o)); };
          const svl = ts.setVisibleLogicalRange.bind(ts);
          ts.setVisibleLogicalRange = function (r) {
            if (r && r.to != null) r = { from: r.from, to: r.to + PAD };
            return svl(r);
          };
          const fc = ts.fitContent.bind(ts);
          ts.fitContent = function () {
            const res = fc();
            try {
              const r = ts.getVisibleLogicalRange();
              if (r) svl({ from: r.from, to: r.to + PAD });
            } catch (e) { /* ignore */ }
            return res;
          };
          try { tao({ fixRightEdge: false, rightOffset: PAD }); } catch (e) { /* ignore */ }
        }
        return ts;
      };
      try { chart.timeScale(); } catch (e) { /* ignore */ }
    }

    /* ---------- labels: merge same-price labels ---------- */
    let labels = []; // {price, title, set, owner, pl}

    function add(price, title, set, hide, owner, pl) {
      if (!title || !isFinite(price)) return;
      title = SHORT[title] || title;
      const near = labels.find((l) => Math.abs(l.price - price) / price < TOL);
      if (near) {
        if (!near.title.split(" · ").includes(title)) { near.title = near.title + " · " + title; near.set(near.title); }
        hide();
        return;
      }
      labels.push({ price, title, set, owner, pl });
      set(title);
    }

    function wrapSeries(s) {
      if (!s || s.__mpWrapped) return s;
      s.__mpWrapped = true;
      if (s.createPriceLine) {
        const cpl = s.createPriceLine.bind(s);
        s.createPriceLine = function (o) {
          const pl = cpl(o);
          try {
            add(o.price, o.title,
              (t) => pl.applyOptions({ title: t }),
              () => pl.applyOptions({ title: "", axisLabelVisible: false }), s, pl);
          } catch (e) { /* ignore */ }
          return pl;
        };
      }
      if (s.removePriceLine) {
        const rpl = s.removePriceLine.bind(s);
        s.removePriceLine = function (pl) { labels = labels.filter((l) => l.pl !== pl); return rpl(pl); };
      }
      if (s.setData) {
        const sd = s.setData.bind(s);
        s.setData = function (d) {
          const r = sd(d);
          try {
            const o = s.options ? s.options() : {};
            if (o.title && d && d.length) {
              const p = d[d.length - 1].value;
              if (p != null) {
                labels = labels.filter((l) => l.owner !== s || l.pl);
                add(p, o.title,
                  (t) => s.applyOptions({ title: t }),
                  () => s.applyOptions({ title: "", lastValueVisible: false }), s, null);
              }
            }
          } catch (e) { /* ignore */ }
          return r;
        };
      }
      return s;
    }

    ["addLineSeries", "addCandlestickSeries", "addAreaSeries", "addBaselineSeries", "addHistogramSeries", "addSeries"].forEach((fn) => {
      if (typeof chart[fn] === "function") {
        const f = chart[fn].bind(chart);
        chart[fn] = function () { return wrapSeries(f.apply(null, arguments)); };
      }
    });
    if (typeof chart.removeSeries === "function") {
      const rs = chart.removeSeries.bind(chart);
      chart.removeSeries = function (s) { labels = labels.filter((l) => l.owner !== s); return rs(s); };
    }
    if (typeof chart.remove === "function") {
      const rm = chart.remove.bind(chart);
      chart.remove = function () { labels = []; return rm(); };
    }
    return chart;
  };
})();
