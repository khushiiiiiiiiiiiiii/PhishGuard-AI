/* Dashboard page: usage statistics + model performance.
   Owner: Member 3 (Frontend Developer & UI Designer)
   Charts are plain HTML/CSS (no external library), so they work offline. */
(function () {
  "use strict";
  var el = PG.el;
  var root = document.getElementById("dash");

  function kpi(value, label, cls) {
    return el("div", { class: "kpi " + (cls || "") }, el("div", { class: "kpi-value", text: String(value) }), el("div", { class: "kpi-label", text: label }));
  }

  function hbar(label, value, max, cls) {
    var fill = el("div", { class: "fill" });
    fill.style.width = (max ? Math.max(value ? 3 : 0, (value / max) * 100) : 0) + "%";
    return el("div", { class: "hbar " + (cls || ""), title: label + ": " + value },
      el("span", { text: label }), el("div", { class: "track" }, fill), el("span", { class: "count", text: String(value) }));
  }

  function verdictSplit(s) {
    var total = s.phishing + s.legitimate;
    var bar = el("div", { class: "splitbar", role: "img", "aria-label": s.phishing + " phishing and " + s.legitimate + " legitimate" });
    var only = (s.phishing === 0 || s.legitimate === 0) ? " only" : "";
    if (s.phishing) { var a = el("div", { class: "s-phish" + only, text: String(s.phishing) }); a.style.flexGrow = s.phishing; bar.appendChild(a); }
    if (s.legitimate) { var b = el("div", { class: "s-legit" + only, text: String(s.legitimate) }); b.style.flexGrow = s.legitimate; bar.appendChild(b); }
    var legend = el("div", { class: "split-legend" },
      el("span", null, el("i", { class: "swatch s-phish-sw" }), "Phishing " + s.phishing + " (" + Math.round(100 * s.phishing / total) + "%)"),
      el("span", null, el("i", { class: "swatch" }), "Legitimate " + s.legitimate + " (" + Math.round(100 * s.legitimate / total) + "%)"));
    legend.children[0].firstChild.style.background = "var(--alarm)";
    legend.children[1].firstChild.style.background = "var(--safe)";
    return el("div", null, el("h2", { text: "Verdicts" }), bar, legend);
  }

  function levels(s) {
    var max = Math.max.apply(null, s.levels.map(function (l) { return l.count; }));
    var box = el("div", null, el("h2", { text: "Risk levels" }));
    s.levels.forEach(function (l) { box.appendChild(hbar(PG.capitalize(l.level), l.count, max, "lvl-" + l.level)); });
    return box;
  }

  function timeline(s) {
    var max = Math.max.apply(null, s.timeline.map(function (d) { return d.phishing + d.legitimate; })) || 1;
    var cols = el("div", { class: "timeline", role: "img", "aria-label": "Emails analyzed per day over the last 14 days" });
    var labels = el("div", { class: "day-labels", "aria-hidden": "true" });
    s.timeline.forEach(function (d) {
      var col = el("div", { class: "day", title: d.date + ": " + d.phishing + " phishing, " + d.legitimate + " legitimate" });
      if (d.phishing) { var p = el("div", { class: "seg-phish" }); p.style.height = (d.phishing / max * 100) + "%"; col.appendChild(p); }
      if (d.legitimate) { var l = el("div", { class: "seg-legit" }); l.style.height = (d.legitimate / max * 100) + "%"; col.appendChild(l); }
      cols.appendChild(col);
      labels.appendChild(el("span", { text: String(parseInt(d.date.slice(8), 10)) }));
    });
    return el("div", null, el("h2", { text: "Last 14 days" }), cols, labels,
      el("p", { class: "axis-note", text: "Day of month. Tallest day: " + max + " email" + (max === 1 ? "" : "s") + ". Red is phishing, green is legitimate." }));
  }

  function topIndicators(s) {
    var box = el("div", null, el("h2", { text: "Most common warning signs" }));
    if (!s.top_indicators.length) { box.appendChild(el("p", { class: "hint", text: "No warning signs recorded yet." })); return box; }
    var max = s.top_indicators[0].count;
    s.top_indicators.forEach(function (t) { box.appendChild(hbar(t.name, t.count, max)); });
    return box;
  }

  function modelSection(info) {
    var box = el("section", { class: "model-block block" }, el("h2", { text: "Model performance" }));
    if (!info) { box.appendChild(el("p", { class: "hint", text: "Model metrics are not available. Run: python -m ml_model.train" })); return box; }
    var d = info.dataset;
    if (d.synthetic) {
      box.appendChild(el("div", { class: "callout" },
        el("strong", { text: "Demo data. " }),
        "These scores come from synthetic, template-based emails, so they are optimistic. Replace dataset/emails.csv with real emails and run python -m ml_model.train for honest numbers."));
    }
    box.appendChild(el("p", { class: "hint", text: d.rows.toLocaleString() + " emails: " + d.train_rows.toLocaleString() + " for training, " + d.test_rows.toLocaleString() + " held back for testing. The model with the best cross-validated F1 is used." }));

    var rows = el("tbody");
    Object.keys(info.models).forEach(function (name) {
      var m = info.models[name];
      var nameCell = el("td", null, name, name === info.selected_model ? el("span", { class: "badge", text: "In use" }) : null);
      rows.appendChild(el("tr", null, nameCell,
        el("td", { class: "num", text: PG.pct(m.accuracy) }), el("td", { class: "num", text: PG.pct(m.precision) }),
        el("td", { class: "num", text: PG.pct(m.recall) }), el("td", { class: "num", text: PG.pct(m.f1) }),
        el("td", { class: "num", text: PG.pct(m.cv_f1_mean) })));
    });
    box.appendChild(el("div", { class: "table-scroll" }, el("table", { class: "data" },
      el("thead", null, el("tr", null, el("th", { text: "Model" }), el("th", { class: "num", text: "Accuracy" }), el("th", { class: "num", text: "Precision" }),
        el("th", { class: "num", text: "Recall" }), el("th", { class: "num", text: "F1" }), el("th", { class: "num", text: "Cross-val F1" }))), rows)));

    var cm = info.models[info.selected_model].confusion_matrix;
    function cell(n, text, good) { return el("div", { class: "cell " + (good ? "good" : "bad") }, el("strong", { text: String(n) }), text); }
    var matrix = el("div", { class: "matrix", role: "table", "aria-label": "Confusion matrix on the test emails" },
      el("div", { class: "h" }), el("div", { class: "h", text: "Model said legitimate" }), el("div", { class: "h", text: "Model said phishing" }),
      el("div", { class: "h", text: "Actually legitimate" }), cell(cm.tn, "safe email passed", true), cell(cm.fp, "safe email wrongly flagged", false),
      el("div", { class: "h", text: "Actually phishing" }), cell(cm.fn, "phishing missed", false), cell(cm.tp, "phishing caught", true));

    function chips(list, cls) {
      return el("div", { class: "term-chips " + cls }, list.slice(0, 10).map(function (t) { return el("span", { text: t.term.replace(/urltoken/g, "[link]").replace(/moneytoken/g, "[amount]").replace(/numtoken/g, "[number]").replace(/exclaim/g, "!") }); }));
    }
    var words = el("div", null,
      el("h3", { text: "Strongest phishing words in training" }), chips(info.top_terms.phishing, "chips-phish"),
      el("h3", { text: "Strongest legitimate words in training" }), chips(info.top_terms.legitimate, "chips-legit"));
    words.querySelectorAll("h3").forEach(function (h, i) { h.style.margin = i ? "18px 0 4px" : "0 0 4px"; h.style.fontSize = "1rem"; });
    box.appendChild(el("div", { class: "matrix-wrap" }, matrix, words));
    return box;
  }

  function render(stats, info) {
    PG.clear(root);
    if (stats.total === 0) {
      root.appendChild(el("div", { class: "empty" },
        el("h2", { text: "No emails analyzed yet" }),
        el("p", { text: "Analyze an email and the usage charts will fill in here." }),
        el("a", { class: "btn", href: "/analyze", text: "Analyze an email" })));
    } else {
      root.appendChild(el("div", { class: "kpis" },
        kpi(stats.total, "Emails analyzed"), kpi(stats.phishing, "Flagged as phishing", "is-phish"),
        kpi(stats.legitimate, "Judged legitimate", "is-legit"), kpi(stats.avg_risk, "Average risk score")));
      root.appendChild(el("div", { class: "block dash-grid" }, verdictSplit(stats), levels(stats), timeline(stats), topIndicators(stats)));
    }
    root.appendChild(modelSection(info));
  }

  var tz = new Date().getTimezoneOffset();
  Promise.all([
    PG.api("/api/stats?tz=" + tz),
    PG.api("/api/model-info").catch(function () { return null; })
  ]).then(function (res) { render(res[0], res[1]); }).catch(function (err) {
    PG.clear(root); root.appendChild(el("div", { class: "error-box", role: "alert", text: err.message }));
  });
})();
