/* labelfix.js (v3)
   1) Merges chart labels at (almost) the same price and shortens long names.
   2) Keeps empty space on the right so the newest candles are not hidden behind the labels,
      and unlocks the right edge so the chart can be dragged left.
   Every chart is hooked through window.MP_CREATE (chartmap.js calls go through it) and, as a backup,
   by patching LightweightCharts.createChart whenever the library appears (also if it loads later). */
(function () {
  "use strict";
  if (window.MP_CREATE) return;

  var PAD = window.innerWidth < 600 ? 10 : 14;   // empty bars on the right
  var TOL = 0.001;                                // labels within 0.1% are merged
  var SHORT = {
    "Last mo high": "Mo high", "Last mo low": "Mo low",
    "Weekly open": "Wk open", "Week high": "Wk high", "Week low": "Wk low",
    "Last wk high": "Last wk high", "Last wk low": "Last wk low",
    "Last session high": "Prev high", "Last session low": "Prev low",
    "This week's high": "Wk high", "This week's low": "Wk low"
  };

  function fixTS(o) {
    var c = Object.assign({}, o || {});
    c.fixRightEdge = false;
    if (c.rightOffset == null || c.rightOffset < PAD) c.rightOffset = PAD;
    return c;
  }

  function prepArgs(list) {
    var a = Array.prototype.slice.call(list);
    var o = Object.assign({}, a[1] || {});
    o.timeScale = fixTS(o.timeScale);
    a[1] = o;
    return a;
  }

  function wrapTimeScale(chart) {
    if (typeof chart.applyOptions === "function") {
      var ao = chart.applyOptions.bind(chart);
      chart.applyOptions = function (o) {
        var c = Object.assign({}, o || {});
        if (c.timeScale) c.timeScale = fixTS(c.timeScale);
        return ao(c);
      };
    }
    if (typeof chart.timeScale !== "function") return;
    var tsOrig = chart.timeScale.bind(chart);
    chart.timeScale = function () {
      var ts = tsOrig();
      if (ts && !ts.__mpPad) {
        ts.__mpPad = true;
        var tao = ts.applyOptions.bind(ts);
        ts.applyOptions = function (o) { return tao(fixTS(o)); };
        var svl = ts.setVisibleLogicalRange.bind(ts);
        var pad = function () {
          try {
            var r = ts.getVisibleLogicalRange();
            if (r) svl({ from: r.from, to: r.to + PAD });
          } catch (e) { /* ignore */ }
        };
        ts.setVisibleLogicalRange = function (r) {
          if (r && r.to != null) r = { from: r.from, to: r.to + PAD };
          return svl(r);
        };
        if (typeof ts.setVisibleRange === "function") {
          var svr = ts.setVisibleRange.bind(ts);
          ts.setVisibleRange = function (r) { var res = svr(r); pad(); return res; };
        }
        if (typeof ts.fitContent === "function") {
          var fc = ts.fitContent.bind(ts);
          ts.fitContent = function () { var res = fc(); pad(); return res; };
        }
        try { tao({ fixRightEdge: false, rightOffset: PAD }); } catch (e) { /* ignore */ }
      }
      return ts;
    };
    try { chart.timeScale(); } catch (e) { /* ignore */ }
  }

  /* Yahoo sometimes returns a bad high/low on the last 15-min bar of the day.
     Per session: the last bar is clipped to its body if a wick is > 4x the day's median bar range
     AND goes beyond every other bar of the day; any other bar only if the wick is > 10x (glitch).
     Objects are fixed in place so the OHLC readout shows the clean values too. */
  function cleanBars(d) {
    if (!Array.isArray(d) || d.length < 3 || !d[0] || d[0].high == null || d[0].open == null) return d;
    var dayOf = function (b) {
      var t = typeof b.time === "number" ? b.time : Date.parse(b.time) / 1000;
      return Math.floor((t + 19800) / 86400);
    };
    var i = 0;
    while (i < d.length) {
      var j = i, k = dayOf(d[i]);
      while (j + 1 < d.length && dayOf(d[j + 1]) === k) j++;
      var ranges = [];
      for (var x = i; x <= j; x++) ranges.push(d[x].high - d[x].low);
      ranges.sort(function (a, b) { return a - b; });
      var med = ranges[Math.floor(ranges.length / 2)] || 0;
      if (med > 0 && j > i) {
        for (var y = i; y <= j; y++) {
          var b = d[y];
          var top = Math.max(b.open, b.close), bot = Math.min(b.open, b.close);
          var lim = (y === j) ? 4 : 10;
          var oh = -Infinity, ol = Infinity;
          for (var z = i; z <= j; z++) {
            if (z !== y) { oh = Math.max(oh, d[z].high); ol = Math.min(ol, d[z].low); }
          }
          if (b.high - top > lim * med && b.high > oh) b.high = top;
          if (bot - b.low > lim * med && b.low < ol) b.low = bot;
        }
      }
      i = j + 1;
    }
    return d;
  }

  /* Light theme: lines that are almost invisible on the light background get a readable slate colour */
  function isLightTheme() {
    var h = document.documentElement, b = document.body;
    return (h && h.classList.contains("light")) || (b && b.classList.contains("light"));
  }
  function parseColor(c) {
    if (typeof c !== "string") return null;
    var m = c.trim().match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
    if (m) {
      var x = m[1].length === 3 ? m[1].split("").map(function (ch) { return ch + ch; }).join("") : m[1];
      return { r: parseInt(x.slice(0, 2), 16), g: parseInt(x.slice(2, 4), 16), b: parseInt(x.slice(4, 6), 16), a: 1 };
    }
    m = c.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+))?\s*\)/i);
    if (m) return { r: +m[1], g: +m[2], b: +m[3], a: m[4] == null ? 1 : +m[4] };
    return null;
  }
  function faint(c) {
    var p = parseColor(c);
    if (!p) return false;
    var l = (0.299 * p.r + 0.587 * p.g + 0.114 * p.b) / 255;
    return l > 0.82 || p.a < 0.35;
  }
  function fixSeriesOpts(args) {
    if (!isLightTheme()) return args;
    for (var i = 0; i < args.length; i++) {
      var o = args[i];
      if (o && typeof o === "object" && !Array.isArray(o)) {
        ["color", "lineColor"].forEach(function (k) {
          if (typeof o[k] === "string" && faint(o[k])) o[k] = "#64748b";
        });
      }
    }
    return args;
  }

  function wrapLabels(chart) {
    var labels = []; // {price, title, set, owner, pl}

    function add(price, title, set, hide, owner, pl) {
      if (!title || !isFinite(price)) return;
      title = SHORT[title] || title;
      var near = null;
      for (var i = 0; i < labels.length; i++) {
        if (Math.abs(labels[i].price - price) / price < TOL) { near = labels[i]; break; }
      }
      if (near) {
        if (near.title.split(" · ").indexOf(title) === -1) { near.title = near.title + " · " + title; near.set(near.title); }
        hide();
        return;
      }
      labels.push({ price: price, title: title, set: set, owner: owner, pl: pl });
      set(title);
    }

    function wrapSeries(s) {
      if (!s || s.__mpWrapped) return s;
      s.__mpWrapped = true;
      if (s.createPriceLine) {
        var cpl = s.createPriceLine.bind(s);
        s.createPriceLine = function (o) {
          var pl = cpl(o);
          try {
            add(o.price, o.title,
              function (t) { pl.applyOptions({ title: t }); },
              function () { pl.applyOptions({ title: "", axisLabelVisible: false }); }, s, pl);
          } catch (e) { /* ignore */ }
          return pl;
        };
      }
      if (s.removePriceLine) {
        var rpl = s.removePriceLine.bind(s);
        s.removePriceLine = function (pl) {
          labels = labels.filter(function (l) { return l.pl !== pl; });
          return rpl(pl);
        };
      }
      if (s.setData) {
        var sd = s.setData.bind(s);
        s.setData = function (d) {
          var r = sd(cleanBars(d));
          try {
            var o = s.options ? s.options() : {};
            if (o.title && d && d.length) {
              var p = d[d.length - 1].value;
              if (p != null) {
                labels = labels.filter(function (l) { return l.owner !== s || l.pl; });
                add(p, o.title,
                  function (t) { s.applyOptions({ title: t }); },
                  function () { s.applyOptions({ title: "", lastValueVisible: false }); }, s, null);
              }
            }
          } catch (e) { /* ignore */ }
          return r;
        };
      }
      return s;
    }

    ["addLineSeries", "addCandlestickSeries", "addAreaSeries", "addBaselineSeries", "addHistogramSeries", "addSeries"].forEach(function (fn) {
      if (typeof chart[fn] === "function") {
        var f = chart[fn].bind(chart);
        chart[fn] = function () { return wrapSeries(f.apply(null, fixSeriesOpts(Array.prototype.slice.call(arguments)))); };
      }
    });
    if (typeof chart.removeSeries === "function") {
      var rs = chart.removeSeries.bind(chart);
      chart.removeSeries = function (s) {
        labels = labels.filter(function (l) { return l.owner !== s; });
        return rs(s);
      };
    }
    if (typeof chart.remove === "function") {
      var rm = chart.remove.bind(chart);
      chart.remove = function () { labels = []; return rm(); };
    }
  }

  function wrapChart(chart) {
    if (!chart || chart.__mpWrapped) return chart;
    chart.__mpWrapped = true;
    wrapTimeScale(chart);
    wrapLabels(chart);
    return chart;
  }

  // chartmap.js calls window.MP_CREATE(createChart, element, options)
  window.MP_CREATE = function (fn) {
    var rest = Array.prototype.slice.call(arguments, 1);
    return wrapChart(fn.apply(null, prepArgs(rest)));
  };

  // Backup: patch the global library whenever it is (or becomes) available
  function patchLib(LC) {
    if (!LC || LC.__mpPatched || typeof LC.createChart !== "function") return false;
    try {
      var orig = LC.createChart;
      LC.createChart = function () { return wrapChart(orig.apply(this, prepArgs(arguments))); };
      LC.__mpPatched = true;
      return true;
    } catch (e) { return false; }
  }
  if (!patchLib(window.LightweightCharts)) {
    try {
      var cur = window.LightweightCharts;
      Object.defineProperty(window, "LightweightCharts", {
        configurable: true, enumerable: true,
        get: function () { return cur; },
        set: function (v) { cur = v; Promise.resolve().then(function () { patchLib(cur); }); }
      });
    } catch (e) { /* ignore */ }
    var n = 0;
    var t = setInterval(function () { if (patchLib(window.LightweightCharts) || ++n > 100) clearInterval(t); }, 100);
  }
})();
