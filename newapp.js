/* Market Pulse — 4-tab layout (Home · Levels · Macro · Proof) with one EN / Hinglish switch.
   Reads the same data/*.json files as the old page. No buy/sell calls. */
(function () {
  "use strict";

  var SYMS = [["SENSEX", "Sensex"], ["NIFTY", "Nifty 50"], ["BANKNIFTY", "Bank Nifty"]];
  var TABS = ["home", "levels", "macro", "proof"];
  function ls(k, d) { try { return localStorage.getItem(k) || d; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* ignore */ } }
  var S = { sym: ls("mp_sym", "SENSEX"), lang: ls("mp_lang", "hi"), tab: ls("mp_tab", "home") };
  if (TABS.indexOf(S.tab) < 0) S.tab = "home";
  var D = {};
  var chart = null;

  var TXT = {
    en: {
      home: "Home", levels: "Levels", macro: "Macro", proof: "Proof", updated: "Updated", lang: "English",
      preopen: "Pre-open", us: "US overnight", us_note: "Explains the opening gap, not the direction after the open.",
      vix_spike: "VIX spike: Sensex range is usually ~25% wider and trend days are more likely (36% vs 26%). It does not tell the direction.",
      daytype: "Day type (proven)", range_rest: "Rest of day (70%)", range_next: "Next session (70%)",
      levels_near: "Levels to watch", watch: "Watch signals (not proven yet)", fired: "fired today", none_fired: "No Watch signal today.",
      trend: "Bigger trend", why: "Why", more: "more", watchnext: "Watch next",
      trap_status: "Trap status", trap_today: "Today", trap_week: "This week", key_levels: "Key levels", proven_facts: "Proven facts",
      positioning: "Positioning — index futures (net)", pos_note: "Context only: positioning was tested and has no proven edge.",
      us_tests: "US → India (tested since 2007)", corr: "Correlation, last 60 sessions", corr_all: "since 2007", tests: "tests",
      heavy: "Heavyweights today", breadth: "Breadth", breadth_note: "Not proven — context only.", news: "News",
      proven: "Proven (holds on Indian data)", rejected: "Tested — not proven", live: "Live scorecards (out of sample)",
      bias_log: "Direction log", trap_log: "Trap log", sb: "Silver Bullet (live only)", back_inside: "back inside",
      event: "Event", normal: "Normal", old: "Old view", green: "green", nodata: "No data yet",
      foot: "For education only · No buy/sell advice · Data: NSE, BSE via Yahoo Finance, CFTC"
    },
    hi: {
      home: "Home", levels: "Levels", macro: "Macro", proof: "Proof", updated: "Updated", lang: "Hinglish",
      preopen: "Pre-open", us: "US market (raat)", us_note: "Isse opening gap samajh aata hai — open ke baad ki direction nahi.",
      vix_spike: "VIX spike: Sensex ki range normal se ~25% badi hoti hai aur trend day ka chance zyada hota hai (36% vs 26%). Direction nahi batata.",
      daytype: "Day type (data se proven)", range_rest: "Baaki din ki range (70%)", range_next: "Next session ki range (70%)",
      levels_near: "Dekhne wale levels", watch: "Watch signals (abhi proven nahi)", fired: "aaj fire hua", none_fired: "Aaj koi Watch signal nahi.",
      trend: "Bada trend", why: "Kyun", more: "aur", watchnext: "Aage kya dekhna hai",
      trap_status: "Trap status", trap_today: "Aaj", trap_week: "Is week", key_levels: "Key levels", proven_facts: "Proven facts",
      positioning: "Positioning — index futures (net)", pos_note: "Sirf context: positioning test hui thi, koi proven edge nahi mila.",
      us_tests: "US → India (2007 se test)", corr: "Correlation, last 60 sessions", corr_all: "2007 se", tests: "tests",
      heavy: "Heavyweights aaj", breadth: "Breadth", breadth_note: "Proven nahi — sirf context.", news: "News",
      proven: "Proven (Indian data pe sahi nikla)", rejected: "Test hua — proven nahi", live: "Live scorecards (out of sample)",
      bias_log: "Direction log", trap_log: "Trap log", sb: "Silver Bullet (sirf live)", back_inside: "wapas andar",
      event: "Event", normal: "Normal", old: "Purana view", green: "green", nodata: "Abhi data nahi",
      foot: "Sirf education ke liye · Buy/sell advice nahi · Data: NSE, BSE via Yahoo Finance, CFTC"
    }
  };
  var STAT_LBL = {
    first_hour: ["Day's high or low forms in the first hour", "Din ka high ya low pehle ghante mein banta hai"],
    daily_rej: ["Daily trap (sweep, then back inside) → day closes back inside", "Daily trap (sweep, phir wapas andar) → din wapas andar close"],
    daily_brk: ["Daily break that held → day closes back inside", "Daily break jo hold hua → din wapas andar close"],
    weekly_rej: ["Weekly trap → week closes back inside", "Weekly trap → week wapas andar close"],
    weekly_brk: ["Weekly break that held → week closes back inside", "Weekly break jo hold hua → week wapas andar close"]
  };

  // ---------------- helpers ----------------
  function t(k) { return (TXT[S.lang] && TXT[S.lang][k]) || TXT.en[k] || k; }
  function el(id) { return document.getElementById(id); }
  function pick(o, keys) { if (!o) return undefined; for (var i = 0; i < keys.length; i++) { if (o[keys[i]] != null) return o[keys[i]]; } return undefined; }
  function hi(o, k) { if (!o) return ""; if (S.lang === "hi" && o[k + "_hi"] != null) return o[k + "_hi"]; return o[k] != null ? o[k] : ""; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function num(x, d) { if (x == null || x === "" || isNaN(x)) return "–"; d = d || 0; return Number(x).toLocaleString("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d }); }
  function pctS(x, d) { if (x == null || isNaN(x)) return "–"; return (x >= 0 ? "+" : "") + (x * 100).toFixed(d == null ? 1 : d) + "%"; }
  function pct01(v) { if (v == null || isNaN(v)) return "–"; return (v <= 1 ? Math.round(v * 100) : Math.round(v)) + "%"; }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function ist() { return new Date(Date.now() + 330 * 60000); }
  function istDate() { var d = ist(); return d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()); }
  function istMin() { var d = ist(); return d.getUTCHours() * 60 + d.getUTCMinutes(); }
  function inst(o) { return o && o.instruments && o.instruments[S.sym]; }
  function symName() { for (var i = 0; i < SYMS.length; i++) { if (SYMS[i][0] === S.sym) return SYMS[i][1]; } return S.sym; }
  function tone(text) {
    var s = String(text || "").toUpperCase();
    if (/\bUP\b|RALLY|UPAR/.test(s)) return "bull";
    if (/\bDOWN\b|DROP|NEECHE|FALL/.test(s)) return "bear";
    return "";
  }
  function card(title, body, cls) {
    return '<div class="card ' + (cls || "") + '">' + (title ? '<div class="c-title">' + esc(title) + '</div>' : "") + body + "</div>";
  }
  function list(arr) {
    arr = (arr || []).filter(function (x) { return x != null && String(x).trim() !== ""; });
    if (!arr.length) return "";
    return '<ul class="list">' + arr.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>";
  }
  function badge(v) {
    var s = String(v || "");
    var c = /^holds/i.test(s) ? "bull" : /weak|known|watch/i.test(s) ? "watch" : "muted";
    return '<span class="badge ' + c + '">' + esc(s) + "</span>";
  }
  function details(title, inner) { return inner ? "<details><summary>" + esc(title) + "</summary>" + inner + "</details>" : ""; }

  // ---------------- data ----------------
  var FILES = ["narrative", "direction", "traps", "intraday", "preopen", "us_overnight", "daytype_today", "daytype_study",
    "us_study", "heavy", "breadth", "news", "participant_oi", "bias_log", "trap_log", "research_v7", "research_v8",
    "research_v9", "research_v10", "research_v13", "backtest", "prices"];
  function load(n) {
    return fetch("data/" + n + ".json?v=" + Date.now()).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }

  function priceInfo() {
    var ser = D.prices && D.prices.series && D.prices.series[S.sym];
    var rows = (ser && ser.rows) || [];
    var a = rows[rows.length - 1], b = rows[rows.length - 2];
    var c = a ? +pick(a, ["c", "close", "Close"]) : NaN;
    var pc = b ? +pick(b, ["c", "close", "Close"]) : NaN;
    var tr = inst(D.traps);
    if (!isFinite(c) && tr) c = +tr.close;
    return { close: c, chg: isFinite(c) && isFinite(pc) && pc ? c / pc - 1 : null };
  }

  // ---------------- HOME ----------------
  function preopenCard() {
    var P = D.preopen;
    if (!P || S.sym !== "SENSEX") return "";
    var stamp = String(P.date || P.generated || "");
    if (stamp.indexOf(istDate()) !== 0 || istMin() > 15 * 60 + 30) return "";
    var lines = P.lines_hi || [];
    return card(t("preopen"), (P.head_hi ? '<div class="v">' + esc(P.head_hi) + "</div>" : "") + list(lines));
  }

  function usCard() {
    var U = D.us_overnight;
    if (!U || !U.spx || !U.spx.date) return "";
    var age = (Date.parse(istDate()) - Date.parse(U.spx.date)) / 864e5;
    if (!(age >= 0 && age <= 4)) return "";
    var parts = ["S&P " + pctS(U.spx.chg)];
    if (U.ndx) parts.push("Nasdaq " + pctS(U.ndx.chg));
    if (U.vix) parts.push("VIX " + num(U.vix.last, 1) + " (" + pctS(U.vix.chg, 0) + ")");
    var spike = U.vix && U.vix.chg > 0.15;
    return card(t("us"), '<div class="mono">' + esc(parts.join(" · ")) + '</div><p class="muted">' + esc(t("us_note")) + "</p>" +
      (spike ? '<div class="warn">⚠️ ' + esc(t("vix_spike")) + "</div>" : ""));
  }

  function daytypeCard() {
    var Y = D.daytype_today;
    if (!Y || !Y.lines || !Y.lines.length) return "";
    var ts = Date.parse(String(Y.time || "").replace(" ", "T") + ":00+05:30");
    if (!(Date.now() - ts < 30 * 3600 * 1000)) return "";
    var lines = Y.lines.filter(function (l) { return l.indexOf("📊") !== 0; }).map(function (l) { return l.replace(/^•\s*/, ""); });
    return card(t("daytype"), list(lines), "note");
  }

  function rangeCard() {
    var R = D.direction;
    if (!R || (R.index && String(R.index).toUpperCase() !== S.sym)) return "";
    var td = R.today || {}, nx = R.next || {};
    var live = td.phase && td.phase !== "closed" && td.hi70 && td.lo70;
    var lo = live ? td.lo70 : nx.low70, hh = live ? td.hi70 : nx.high70;
    if (!lo || !hh) return "";
    var bias = hi(td, "bias");
    return card(t(live ? "range_rest" : "range_next"), '<div class="range mono">' + num(lo) + " – " + num(hh) + "</div>" +
      (live && bias ? '<p class="muted">Bias: ' + esc(bias) + "</p>" : ""));
  }

  function watchCard() {
    var R = D.direction;
    if (!R || !R.watch || !R.watch.length) return "";
    var log = (D.bias_log && D.bias_log.entries) || [];
    var lastE = log[log.length - 1];
    var fired = (lastE && String(lastE.date) === istDate() && lastE.watch) || [];
    var rows = R.watch.map(function (w) {
      var on = fired.indexOf(w.id) >= 0;
      var hist = (w.hist_pct != null ? pct01(w.hist_pct) : "") + (w.hist_n ? ", n " + w.hist_n : "");
      return "<li>" + esc(hi(w, "title")) + (hist ? ' <span class="muted">(' + esc(hist) + ")</span>" : "") +
        (on ? ' <span class="badge watch">' + esc(t("fired")) + "</span>" : "") + "</li>";
    });
    return card(t("watch"), '<ul class="list">' + rows.join("") + "</ul>" + (fired.length ? "" : '<p class="muted">' + esc(t("none_fired")) + "</p>"));
  }

  function homeTab() {
    var n = inst(D.narrative) || {}, c = n.clarity || {};
    var head = hi(c, "head"), why = hi(c, "why");
    var p = priceInfo();
    var h = '<div class="price"><span class="p-name">' + esc(symName()) + '</span><span class="p-val mono">' + num(p.close, 2) + "</span>" +
      (p.chg != null ? '<span class="p-chg mono ' + (p.chg >= 0 ? "bull" : "bear") + '">' + pctS(p.chg, 2) + "</span>" : "") + "</div>";
    h += '<div class="answer ' + tone(head) + '"><div class="a-head">' + esc(head || t("nodata")) + "</div>" +
      (why ? '<div class="a-why">' + esc(why) + "</div>" : "") + "</div>";
    h += preopenCard() + usCard() + daytypeCard() + rangeCard();
    var w = S.lang === "hi" ? (n.watch_hi || n.watch) : n.watch;
    if (w && w.length) h += card(t("levels_near"), list(w));
    h += watchCard();
    var v = hi(n, "verdict"), sm = hi(n, "summary");
    if (v) {
      h += card(t("trend"), '<div class="v ' + tone(v) + '">' + esc(v) + "</div>" + (sm ? '<p class="muted">' + esc(sm) + "</p>" : "") +
        '<button class="link" type="button" data-go="macro">' + esc(t("why")) + " →</button>");
    }
    return h;
  }

  // ---------------- LEVELS ----------------
  function levelList() {
    var tr = inst(D.traps);
    var arr = (tr && tr.levels) || [];
    return arr.map(function (x) {
      return { label: String(pick(x, ["name", "label", "title", "k", "kind"]) || ""), price: +pick(x, ["price", "level", "p", "v", "value"]) };
    }).filter(function (x) { return isFinite(x.price) && x.price > 0; }).sort(function (a, b) { return b.price - a.price; });
  }

  function levelsTab() {
    var h = card(symName() + " · 15 min · 10 sessions", '<div id="chart" class="chart"></div>', "flush");
    var A = D.direction && D.direction.amd && D.direction.amd[S.sym];
    if (A) {
      h += card(t("trap_status"),
        '<div class="kv"><span>' + esc(t("trap_today")) + "</span><b>" + esc((A.daily && A.daily.title) || "–") + "</b></div>" +
        '<div class="kv"><span>' + esc(t("trap_week")) + "</span><b>" + esc((A.weekly && A.weekly.title) || "–") + "</b></div>");
    }
    var L = levelList(), c = priceInfo().close;
    if (L.length) {
      h += card(t("key_levels"), '<table class="tbl"><tbody>' + L.map(function (x) {
        var dp = isFinite(c) && c ? (x.price / c - 1) * 100 : null;
        return "<tr><td>" + esc(x.label) + '</td><td class="mono r">' + num(x.price) + '</td><td class="mono r muted">' +
          (dp == null ? "" : (dp >= 0 ? "+" : "") + dp.toFixed(2) + "%") + "</td></tr>";
      }).join("") + "</tbody></table>");
    }
    var st = D.traps && D.traps.stats;
    if (st) {
      var rows = Object.keys(STAT_LBL).filter(function (k) { return st[k] != null; }).map(function (k) {
        return '<div class="kv"><span>' + esc(STAT_LBL[k][S.lang === "hi" ? 1 : 0]) + '</span><b class="mono">' + esc(st[k]) + "</b></div>";
      }).join("");
      if (rows) h += card(t("proven_facts"), rows);
    }
    return h;
  }

  function drawChart() {
    var host = el("chart");
    if (!host || !window.LightweightCharts) return;
    host.innerHTML = "";
    if (chart && chart.remove) { try { chart.remove(); } catch (e) { /* ignore */ } }
    var I = D.intraday && D.intraday.instruments && D.intraday.instruments[S.sym];
    var bars = (I && I.bars) || [];
    var data = bars.map(function (b) {
      var tt = pick(b, ["t", "time", "ts", "d"]);
      if (typeof tt === "string") { var ms = Date.parse(tt); tt = isNaN(ms) ? null : ms / 1000; }
      else if (tt > 1e12) { tt = tt / 1000; }
      return { time: tt, open: +pick(b, ["o", "open"]), high: +pick(b, ["h", "high"]), low: +pick(b, ["l", "low"]), close: +pick(b, ["c", "close"]) };
    }).filter(function (x) { return x.time && isFinite(x.open) && isFinite(x.close); });
    data.sort(function (a, b) { return a.time - b.time; });
    data = data.filter(function (x, i) { return i === 0 || x.time !== data[i - 1].time; });
    if (data.length) {
      var h0 = (((data[0].time % 86400) + 86400) % 86400) / 3600;
      if (h0 < 6) data.forEach(function (x) { x.time += 19800; });
    }
    var night = document.documentElement.classList.contains("night");
    var ink = night ? "#E7E5DF" : "#141413", grid = night ? "#2A2A27" : "#E4E1DA", border = night ? "#3A3A36" : "#D6D3CD";
    var opts = {
      width: host.clientWidth || 600, height: 340,
      layout: { background: { type: "solid", color: "transparent" }, textColor: night ? "#BDB9B0" : "#475569", fontFamily: "IBM Plex Mono, monospace", fontSize: 11 },
      grid: { vertLines: { color: grid }, horzLines: { color: grid } },
      rightPriceScale: { borderColor: border }, timeScale: { borderColor: border, timeVisible: true, secondsVisible: false },
      crosshair: { mode: 0 }
    };
    var create = window.LightweightCharts.createChart;
    chart = window.MP_CREATE ? window.MP_CREATE(create, host, opts) : create(host, opts);
    var cs = chart.addCandlestickSeries({ upColor: "#4caf50", downColor: ink, borderUpColor: "#4caf50", borderDownColor: ink,
      wickUpColor: "#4caf50", wickDownColor: ink, priceLineVisible: false });
    cs.setData(data);
    var last = data.length ? data[data.length - 1].close : null;
    levelList().forEach(function (L) {
      if (!last || Math.abs(L.price - last) / last > 0.03) return;
      var red = /1y|year/i.test(L.label);
      cs.createPriceLine({ price: L.price, color: red ? "#B91C1C" : (night ? "#8D8A82" : "#64748b"), lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: L.label });
    });
    var R = D.direction;
    if (R && (!R.index || String(R.index).toUpperCase() === S.sym) && R.next && R.next.high70 && R.next.low70) {
      cs.createPriceLine({ price: R.next.high70, color: "#0F766E", lineWidth: 1, lineStyle: 1, axisLabelVisible: true, title: "70% hi" });
      cs.createPriceLine({ price: R.next.low70, color: "#0F766E", lineWidth: 1, lineStyle: 1, axisLabelVisible: true, title: "70% lo" });
    }
    chart.timeScale().fitContent();
  }

  // ---------------- MACRO ----------------
  function netFut(o) {
    if (!o) return null;
    if (o.fil != null && o.fis != null) return (+o.fil) - (+o.fis);   // NSE codes: futures index long / short
    var ks = Object.keys(o);
    var lk = ks.filter(function (k) { return /fut/i.test(k) && /idx|index/i.test(k) && /long/i.test(k); })[0];
    var sk = ks.filter(function (k) { return /fut/i.test(k) && /idx|index/i.test(k) && /short/i.test(k); })[0];
    if (lk && sk) return (+o[lk]) - (+o[sk]);
    var nk = ks.filter(function (k) { return /fut/i.test(k) && /idx|index/i.test(k) && /net/i.test(k); })[0];
    return nk ? +o[nk] : null;
  }

  function positioningCard() {
    var rows = (D.participant_oi && D.participant_oi.rows) || [];
    if (rows.length < 6) return "";
    var a = rows[rows.length - 1], b = rows[rows.length - 6];
    var body = ["FII", "DII", "Client", "Pro"].map(function (k) {
      var x = netFut(a[k]), y = netFut(b[k]);
      if (x == null || isNaN(x)) return "";
      var d = y == null || isNaN(y) ? null : x - y;
      return "<tr><td>" + k + '</td><td class="mono r ' + (x >= 0 ? "bull" : "bear") + '">' + num(x) + '</td><td class="mono r muted">' +
        (d == null ? "" : (d >= 0 ? "+" : "") + num(d)) + "</td></tr>";
    }).join("");
    if (!body) return "";
    return card(t("positioning"), '<table class="tbl"><thead><tr><th></th><th class="r">' + esc(a.d || "") +
      '</th><th class="r">5d Δ</th></tr></thead><tbody>' + body + '</tbody></table><p class="muted">' + esc(t("pos_note")) + "</p>");
  }

  function usTestsCard() {
    var U = D.us_study;
    if (!U || !U.rows) return "";
    var c = U.context || {};
    var rows = U.rows.map(function (r) {
      return "<tr><td>" + esc(r.name) + '</td><td class="mono r">' + esc(r.event) + '</td><td class="mono r muted">' + esc(r.normal) + "</td><td>" + badge(r.verdict) + "</td></tr>";
    }).join("");
    var holds = U.rows.filter(function (r) { return r.verdict === "Holds"; }).map(function (r) { return r.name + " — " + r.event + " vs " + r.normal; });
    return card(t("us_tests"),
      (c.corr_last_60_sessions != null ? '<div class="kv"><span>' + esc(t("corr")) + '</span><b class="mono">' + c.corr_last_60_sessions +
        ' <span class="muted">(' + esc(t("corr_all")) + " " + c.corr_spx_overnight_vs_sensex_day_all + ")</span></b></div>" : "") +
      list(holds) +
      details(U.rows.length + " " + t("tests"), '<table class="tbl small"><thead><tr><th></th><th class="r">' + esc(t("event")) +
        '</th><th class="r">' + esc(t("normal")) + "</th><th></th></tr></thead><tbody>" + rows + "</tbody></table>"));
  }

  function heavyCard() {
    var H = D.heavy;
    if (!H || !H.today || S.sym !== "SENSEX") return "";
    var T0 = H.today, lean = hi(H, "lean"), lw = hi(H, "lean_why");
    return card(t("heavy"), '<div class="v mono">' + (T0.green != null ? T0.green : "–") + "/" + (T0.n || 10) + " " + esc(t("green")) + "</div>" +
      (lean ? "<p>" + esc(lean) + (lw ? ' — <span class="muted">' + esc(lw) + "</span>" : "") + "</p>" : ""));
  }

  function breadthCard() {
    var B = D.breadth;
    if (!B || !B.live || S.sym !== "SENSEX") return "";
    var out = [];
    [["daily_hi", "Daily high"], ["daily_lo", "Daily low"], ["weekly_hi", "Weekly high"], ["weekly_lo", "Weekly low"]].forEach(function (p) {
      var x = B.live[p[0]];
      if (x) out.push(p[1] + " " + num(x.level) + ": " + x.cnt + "/" + x.avail + " heavyweights " + (x.divergent ? "did NOT confirm" : "confirmed"));
    });
    if (!out.length) return "";
    return card(t("breadth"), list(out) + '<p class="muted">' + esc(t("breadth_note")) + "</p>");
  }

  function newsCard() {
    var N = (D.news && D.news.items) || [];
    if (!N.length) return "";
    var items = N.slice().sort(function (a, b) { return (b.w || 0) - (a.w || 0); }).slice(0, 6);
    return card(t("news"), '<ul class="list news">' + items.map(function (x) {
      return '<li><a href="' + esc(x.link) + '" target="_blank" rel="noopener">' + esc(x.title) + '</a> <span class="muted">· ' + esc(x.source || "") + "</span></li>";
    }).join("") + "</ul>");
  }

  function macroTab() {
    var n = inst(D.narrative) || {}, h = "";
    var v = hi(n, "verdict");
    if (v) {
      var why = (S.lang === "hi" ? n.why_hi : n.why) || [];
      var wn = (S.lang === "hi" ? n.watch_hi : n.watch) || [];
      h += card(t("trend"), '<div class="v ' + tone(v) + '">' + esc(v) + '</div><p class="muted">' + esc(hi(n, "summary")) + "</p>" +
        '<div class="c-sub">' + esc(t("why")) + "</div>" + list(why.slice(0, 3)) +
        (why.length > 3 ? details((why.length - 3) + " " + t("more"), list(why.slice(3))) : "") +
        (wn.length ? '<div class="c-sub">' + esc(t("watchnext")) + "</div>" + list(wn) : ""));
    }
    h += positioningCard() + usTestsCard() + heavyCard() + breadthCard() + newsCard();
    return h || card("", t("nodata"));
  }

  // ---------------- PROOF ----------------
  function proofTab() {
    var proven = [];
    var st = D.traps && D.traps.stats;
    if (st) Object.keys(STAT_LBL).forEach(function (k) { if (st[k] != null) proven.push(STAT_LBL[k][S.lang === "hi" ? 1 : 0] + ": " + st[k]); });
    var bt = (D.backtest && D.backtest.instruments && D.backtest.instruments[S.sym]) || [];
    bt.forEach(function (r) { if (/^holds/i.test(r.verdict || "")) proven.push(r.title + " — " + (r.summary || "")); });
    ((D.research_v13 && D.research_v13.gaps) || []).forEach(function (g) {
      if (/^hold/i.test(g.verdict || "")) proven.push(g.label + " — " + pct01(g.real) + " vs control " + pct01(g.control) + " (z " + g.z + ")");
    });
    ((D.daytype_study && D.daytype_study.rows) || []).forEach(function (r) {
      if (r.verdict === "Holds") proven.push(r.name + " — " + r.event + " vs " + r.normal + " (n " + r.n + ")");
    });
    ((D.us_study && D.us_study.rows) || []).forEach(function (r) {
      if (r.verdict === "Holds") proven.push(r.name + " — " + r.event + " vs " + r.normal + " (n " + r.n + ")");
    });
    var h = card(t("proven"), list(proven) || t("nodata"));

    var rej = "";
    var g1 = bt.filter(function (r) { return !/^holds/i.test(r.verdict || ""); }).map(function (r) { return r.title + " — " + (r.summary || r.verdict); });
    rej += details("Sensex/Nifty patterns (" + g1.length + ")", list(g1));
    ["research_v7", "research_v8", "research_v9", "research_v10"].forEach(function (k) {
      var rs = ((D[k] && D[k].results) || []).filter(function (r) { return !/^holds/i.test(r.verdict || ""); });
      if (rs.length) rej += details(k.replace("research_", "Research ") + " (" + rs.length + ")", list(rs.map(function (r) { return (r.group ? r.group + ": " : "") + r.title + " — " + (r.summary || r.verdict); })));
    });
    var hv = (D.heavy && D.heavy.tests) || [];
    rej += details("Heavyweights at 10:15 (" + hv.length + ")", list(hv.map(function (r) { return hi(r, "title") + " — " + (r.summary || r.bias); })));
    var nt = (D.narrative && D.narrative.tests) || {};
    rej += details("Quarterly shift / SMT (" + Object.keys(nt).length + ")", list(Object.keys(nt).map(function (k) { return nt[k].title + " — " + nt[k].summary; })));
    var bt2 = (D.breadth && D.breadth.tests) || {};
    rej += details("Breadth (" + Object.keys(bt2).length + ")", list(Object.keys(bt2).map(function (k) { return bt2[k].verdict + ": " + bt2[k].summary; })));
    var tb = (D.direction && D.direction.table) || {};
    rej += details("Sensex 10:15 situations (" + Object.keys(tb).length + ")", list(Object.keys(tb).map(function (k) { var x = tb[k]; return hi(x, "label") + " — " + pct01(x.p_up) + " up (n " + x.n + ", z " + x.z + ")"; })));
    var us = ((D.us_study && D.us_study.rows) || []).filter(function (r) { return r.verdict !== "Holds"; });
    rej += details("US → India (" + us.length + ")", list(us.map(function (r) { return r.name + " — " + r.event + " vs " + r.normal + " (" + r.verdict + ")"; })));
    var dt = ((D.daytype_study && D.daytype_study.rows) || []).filter(function (r) { return r.verdict !== "Holds"; });
    rej += details("Day type (" + dt.length + ")", list(dt.map(function (r) { return r.name + " — " + r.event + " vs " + r.normal + " (" + r.verdict + ")"; })));
    h += card(t("rejected"), rej);

    var live = "";
    var bl = ((D.bias_log && D.bias_log.entries) || []).slice(-10).reverse();
    if (bl.length) {
      live += '<div class="c-sub">' + esc(t("bias_log")) + " · since " + esc(D.bias_log.since || "") + '</div><table class="tbl small"><tbody>' +
        bl.map(function (e) { return '<tr><td class="mono">' + esc(e.date) + "</td><td>" + esc(e.state) + "</td><td>" + esc(e.bias) + "</td><td>" + esc(e.outcome || "") + "</td></tr>"; }).join("") + "</tbody></table>";
    }
    var tl = (D.trap_log && D.trap_log.entries) || [];
    if (tl.length) {
      var grp = {};
      tl.forEach(function (e) { var k = (e.type || "?") + " · " + (e.kind || "?"); grp[k] = grp[k] || [0, 0]; grp[k][0]++; if (e.back_inside) grp[k][1]++; });
      live += '<div class="c-sub">' + esc(t("trap_log")) + " · since " + esc(D.trap_log.since || "") + "</div>" +
        list(Object.keys(grp).map(function (k) { return k + ": " + grp[k][1] + "/" + grp[k][0] + " " + t("back_inside"); }));
    }
    var stI = D.intraday && D.intraday.instruments && D.intraday.instruments[S.sym] && D.intraday.instruments[S.sym].stats;
    if (stI && stI.setups && stI.setups.sb_live_n != null) stI = stI.setups;
    if (stI && stI.sb_live_n != null) {
      live += '<div class="c-sub">' + esc(t("sb")) + "</div>" + '<div class="kv"><span>since ' + esc(stI.sb_live_since || "") + '</span><b class="mono">' +
        stI.sb_live_n + " trades · " + (stI.sb_live_win != null ? pct01(stI.sb_live_win) + " win" : "") + (stI.sb_live_avg_r != null ? " · avg " + stI.sb_live_avg_r + "R" : "") + "</b></div>";
    }
    if (live) h += card(t("live"), live);
    return h;
  }

  // ---------------- shell ----------------
  function renderHeader() {
    el("idx").innerHTML = SYMS.map(function (s) { return '<button type="button" class="chip' + (s[0] === S.sym ? " on" : "") + '" data-sym="' + s[0] + '">' + s[1] + "</button>"; }).join("");
    el("langBtn").innerHTML = S.lang === "hi" ? "EN · <b>HI</b>" : "<b>EN</b> · HI";
    var g = (D.narrative && D.narrative.generated) || "";
    el("fresh").textContent = g ? t("updated") + " " + g : "";
    var btns = document.querySelectorAll("#bnav button");
    for (var i = 0; i < btns.length; i++) {
      var k = btns[i].getAttribute("data-tab");
      btns[i].querySelector(".lb").textContent = t(k);
      btns[i].classList.toggle("on", k === S.tab);
    }
    el("foot").innerHTML = esc(t("foot")) + ' · <a href="index.html">' + esc(t("old")) + "</a>";
  }

  function renderTab() {
    TABS.forEach(function (k) { var sec = el("tab-" + k); if (sec) sec.hidden = k !== S.tab; });
    var sec = el("tab-" + S.tab);
    var fn = { home: homeTab, levels: levelsTab, macro: macroTab, proof: proofTab }[S.tab];
    try { sec.innerHTML = fn(); } catch (e) { sec.innerHTML = card("", "Error: " + esc(e.message)); if (window.console) console.error(e); }
    if (S.tab === "levels") { try { drawChart(); } catch (e) { if (window.console) console.error(e); } }
  }

  function render() { renderHeader(); renderTab(); }

  document.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest("button") : null;
    if (!b) return;
    if (b.hasAttribute("data-sym")) { S.sym = b.getAttribute("data-sym"); lsSet("mp_sym", S.sym); render(); return; }
    var tab = b.getAttribute("data-tab") || b.getAttribute("data-go");
    if (tab) { S.tab = tab; lsSet("mp_tab", tab); render(); window.scrollTo(0, 0); return; }
    if (b.id === "langBtn") { S.lang = S.lang === "hi" ? "en" : "hi"; lsSet("mp_lang", S.lang); render(); return; }
    if (b.id === "themeBtn") {
      var root = document.documentElement, night = !root.classList.contains("night");
      root.classList.toggle("night", night); root.classList.toggle("light", !night);
      lsSet("mp_theme", night ? "dark" : "light"); render();
    }
  });
  window.addEventListener("resize", function () {
    var host = el("chart");
    if (chart && host && chart.applyOptions) { try { chart.applyOptions({ width: host.clientWidth }); } catch (e) { /* ignore */ } }
  });

  renderHeader();
  el("tab-" + S.tab).innerHTML = card("", "…");
  Promise.all(FILES.map(load)).then(function (arr) {
    FILES.forEach(function (n, i) { D[n] = arr[i]; });
    render();
  });
})();
