/* History page.
   Owner: Member 3 (Frontend Developer & UI Designer) */
(function () {
  "use strict";
  var el = PG.el;
  var PAGE = 10;
  var state = { offset: 0, verdict: "" };
  var body = document.getElementById("history-body");
  var filter = document.getElementById("filter");
  var clearAll = document.getElementById("clear-all");

  function load() {
    var q = "?limit=" + PAGE + "&offset=" + state.offset + (state.verdict ? "&verdict=" + state.verdict : "");
    PG.api("/api/history" + q).then(render).catch(function (err) {
      PG.clear(body); body.appendChild(el("div", { class: "error-box", role: "alert", text: err.message }));
    });
  }

  function remove(id) {
    if (!window.confirm("Delete this analysis? This cannot be undone.")) return;
    PG.api("/api/history/" + id, { method: "DELETE" }).then(function () {
      PG.toast("Analysis deleted");
      if (state.offset > 0 && body.querySelectorAll("tbody tr").length === 1) state.offset = Math.max(0, state.offset - PAGE);
      load();
    }).catch(function (err) { PG.toast(err.message); });
  }

  function render(data) {
    PG.clear(body);
    clearAll.hidden = data.total === 0 && !state.verdict;
    if (data.total === 0) {
      body.appendChild(el("div", { class: "empty" },
        el("h2", { text: state.verdict ? "Nothing matches this filter" : "No emails analyzed yet" }),
        el("p", { text: state.verdict ? "Try showing all emails." : "Analyze an email and it will appear here." }),
        state.verdict ? null : el("a", { class: "btn", href: "/analyze", text: "Analyze an email" })));
      return;
    }
    var rows = el("tbody");
    data.items.forEach(function (item) {
      var open = el("a", { class: "btn btn-ghost btn-small", href: "/result/" + item.id, text: "Open" });
      var del = el("button", { class: "btn btn-danger btn-small", type: "button", text: "Delete", "aria-label": "Delete analysis " + item.id });
      del.addEventListener("click", function () { remove(item.id); });
      rows.appendChild(el("tr", null,
        el("td", { text: PG.formatDate(item.created_at) }),
        el("td", null, el("div", { class: "preview", text: item.preview })),
        el("td", null, el("span", { class: "pill pill-" + item.verdict, text: item.verdict === "phishing" ? "Phishing" : "Legitimate" })),
        el("td", { class: "num", text: item.risk_score + " (" + item.risk_level + ")" }),
        el("td", null, el("div", { class: "row-actions" }, open, del))));
    });
    body.appendChild(el("div", { class: "table-scroll" }, el("table", { class: "data" },
      el("thead", null, el("tr", null, el("th", { text: "When" }), el("th", { text: "Email" }), el("th", { text: "Verdict" }),
        el("th", { class: "num", text: "Risk" }), el("th", { text: "" }))), rows)));

    var from = data.offset + 1, to = Math.min(data.offset + PAGE, data.total);
    var prev = el("button", { class: "btn btn-ghost btn-small", type: "button", text: "Newer" });
    var next = el("button", { class: "btn btn-ghost btn-small", type: "button", text: "Older" });
    prev.disabled = data.offset === 0; next.disabled = to >= data.total;
    prev.addEventListener("click", function () { state.offset = Math.max(0, state.offset - PAGE); load(); });
    next.addEventListener("click", function () { state.offset += PAGE; load(); });
    body.appendChild(el("div", { class: "pager" }, prev, el("span", { text: "Showing " + from + " to " + to + " of " + data.total }), next));
  }

  filter.addEventListener("change", function () { state.verdict = filter.value; state.offset = 0; load(); });
  clearAll.addEventListener("click", function () {
    if (!window.confirm("Delete ALL analysis history? This cannot be undone.")) return;
    PG.api("/api/history", { method: "DELETE" }).then(function () { PG.toast("History cleared"); state.offset = 0; load(); })
      .catch(function (err) { PG.toast(err.message); });
  });
  load();
})();
