/* labelfix.js - merges chart labels that sit at (almost) the same price, shortens long names.
   Wraps LightweightCharts.createChart, so chartmap.js needs no changes. */
(function () {
  "use strict";
  const LC = window.LightweightCharts;
  if (!LC || !LC.createChart || LC.__mpLabelFix) return;
  LC.__mpLabelFix = true;
  const SHORT = {
    "Last mo high": "Mo high", "Last mo low": "Mo low",
    "Weekly open": "Wk open", "Week high": "Wk high", "Week low": "Wk low",
    "Last session high": "Prev high", "Last session low": "Prev low",
    "This week's high": "Wk high", "This week's low": "Wk low",
  };
  const TOL = 0.0006; // 0.06% of price
  const orig = LC.createChart;
  LC.createChart = function () {
    const chart = orig.apply(this, arguments);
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
