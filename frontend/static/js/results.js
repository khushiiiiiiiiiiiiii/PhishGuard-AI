/* Renders one analysis result. Used by the Analyze page and the saved-result page.
   Owner: Member 3 (Frontend Developer & UI Designer) */
(function () {
  "use strict";
  var el = PG.el;

  var SEVERITY_LABEL = { high: "High risk", medium: "Medium risk", low: "Low risk" };

  function section(title, hint) {
    var node = el("section", { class: "res-section" }, el("h2", { text: title }));
    if (hint) node.appendChild(el("p", { class: "hint", text: hint }));
    for (var i = 2; i < arguments.length; i++) node.appendChild(arguments[i]);
    return node;
  }

  function bar(value) {
    var fill = el("div", { class: "fill" });
    fill.style.width = Math.max(2, Math.round(value * 100)) + "%";
    return el("div", { class: "track" }, fill);
  }

  function meter(r) {
    var zones = el("div", { class: "meter-zones" },
      el("span", { class: "zone zone-low" }), el("span", { class: "zone zone-moderate" }),
      el("span", { class: "zone zone-high" }), el("span", { class: "zone zone-critical" }));
    var pin = el("div", { class: "meter-pin" }, el("span", { class: "meter-score", text: String(r.risk_score) }));
    pin.style.left = Math.min(98, Math.max(2, r.risk_score)) + "%";
    return el("div", { class: "meter", role: "img", "aria-label": "Risk score " + r.risk_score + " out of 100, " + r.risk_level },
      el("div", { class: "meter-head" }, el("span", { text: "Risk score" }),
        el("strong", { text: r.risk_score + " out of 100, " + r.risk_level })),
      el("div", { class: "meter-bar" }, zones, pin),
      el("div", { class: "meter-scale", "aria-hidden": "true" },
        el("span", { text: "Low" }), el("span", { text: "Moderate" }), el("span", { text: "High" }), el("span", { text: "Critical" })));
  }

  function mix(r) {
    function row(label, value) {
      return el("div", { class: "mix-row" },
        el("div", { class: "mix-label" }, el("span", { text: label }), el("strong", { text: PG.pct(value) })), bar(value));
    }
    return el("div", { class: "mix" },
      row("Model: chance this is phishing", r.ml_probability),
      row("Rules: strength of warning signs", r.rule_score),
      el("p", { class: "mix-note", text: "Risk score = 70% model + 30% rules. Phishing is flagged at 50 or above." }));
  }

  function emailView(r) {
    var doc = el("div", { class: "doc", tabindex: "0", role: "region", "aria-label": "Email text with flagged phrases highlighted" });
    r.segments.forEach(function (s) {
      if (!s.flag) { doc.appendChild(document.createTextNode(s.text)); return; }
      var mark = el("mark", { class: "hit-" + s.flag, title: s.reason });
      mark.textContent = s.text;
      doc.appendChild(mark);
    });
    var legend = el("div", { class: "legend" },
      el("span", null, el("mark", { class: "hit-rule", text: "Highlighted" }), " matched a security rule"),
      el("span", null, el("mark", { class: "hit-model", text: "Underlined" }), " word the model links to phishing"),
      el("span", { text: "Hover over a mark to see why." }));
    return section("Your email, marked up", null, legend, doc);
  }

  function findings(r) {
    if (!r.indicators.length) {
      return section("Warning signs found", null, el("p", { text: "No specific warning signs matched. That does not prove an email is safe, so stay careful with links and requests." }));
    }
    var list = el("ul", { class: "findings" });
    r.indicators.forEach(function (f) {
      var item = el("li", { class: "finding sev-" + f.severity },
        el("div", { class: "finding-head" }, el("span", { class: "sev", text: SEVERITY_LABEL[f.severity] }), el("h3", { text: f.name })),
        el("p", { text: f.explanation }));
      if (f.matches && f.matches.length) {
        var chips = el("div", { class: "matches", "aria-label": "Matched text" });
        f.matches.forEach(function (m) { chips.appendChild(el("span", { class: "match", text: m })); });
        item.appendChild(chips);
      }
      list.appendChild(item);
    });
    return section("Warning signs found (" + r.indicators.length + ")", "Strongest first.", list);
  }

  function links(r) {
    if (!r.urls.length) return null;
    var body = el("tbody");
    r.urls.forEach(function (u) {
      var flags = u.labels.length
        ? el("div", { class: "flag-list" }, u.labels.map(function (l) { return el("span", { text: l }); }))
        : el("span", { class: "flag-ok", text: "No warning signs in the address" });
      body.appendChild(el("tr", null, el("td", null, el("code", { text: u.url })), el("td", null, flags)));
    });
    var table = el("table", { class: "data" },
      el("thead", null, el("tr", null, el("th", { text: "Link in the email" }), el("th", { text: "What we noticed" }))), body);
    return section("Links found", "Shown as plain text on purpose, so you cannot click one by accident.", el("div", { class: "table-scroll" }, table));
  }

  function termColumn(title, items, cls) {
    var col = el("div", { class: "term-col " + cls }, el("h3", { text: title }));
    if (!items.length) col.appendChild(el("p", { class: "hint", text: "Nothing notable." }));
    items.forEach(function (t) { col.appendChild(el("div", { class: "term-row" }, el("span", { text: t.term }), bar(t.weight))); });
    return col;
  }

  function terms(r) {
    return section("What the model noticed",
      "Words and phrases that moved the model's score the most, longest bar first.",
      el("div", { class: "two-col" },
        termColumn("Pushed toward phishing", r.top_terms.phishing.slice(0, 6), "term-phish"),
        termColumn("Pushed toward legitimate", r.top_terms.legitimate.slice(0, 6), "term-legit")));
  }

  function advice(r) {
    var list = el("ul", { class: "advice" });
    r.advice.forEach(function (a) { list.appendChild(el("li", { text: a })); });
    return section("What to do", null, list);
  }

  PG.renderResult = function (root, r) {
    PG.clear(root);
    var phish = r.verdict === "phishing";
    root.appendChild(el("div", { class: "verdict verdict-" + r.verdict },
      el("div", { class: "stamp", "aria-hidden": "true", text: phish ? "Phishing" : "Looks safe" }),
      el("div", { class: "verdict-main" },
        el("h2", { class: "verdict-title", text: r.label }),
        el("p", { class: "verdict-summary", text: r.summary }),
        meter(r), mix(r))));

    var meta = el("div", { class: "res-meta" },
      r.created_at ? el("span", { text: "Analyzed " + PG.formatDate(r.created_at) }) : null,
      el("span", { text: "Model: " + r.model_name }),
      el("span", { text: r.word_count + " words" }));
    root.appendChild(meta);

    root.appendChild(emailView(r));
    root.appendChild(findings(r));
    var linkSection = links(r);
    if (linkSection) root.appendChild(linkSection);
    root.appendChild(terms(r));
    root.appendChild(advice(r));

    var print = el("button", { class: "btn btn-ghost", type: "button", text: "Print this report" });
    print.addEventListener("click", function () { window.print(); });
    root.appendChild(el("div", { class: "res-actions" },
      el("a", { class: "btn", href: "/analyze", text: "Analyze another email" }),
      el("a", { class: "btn btn-ghost", href: "/history", text: "View history" }), print));
  };
})();
