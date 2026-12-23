/* Saved-result page.
   Owner: Member 3 (Frontend Developer & UI Designer) */
(function () {
  "use strict";
  var root = document.getElementById("result");
  var id = root.getAttribute("data-id");
  PG.api("/api/history/" + encodeURIComponent(id)).then(function (data) {
    PG.renderResult(root, data);
  }).catch(function (err) {
    PG.clear(root);
    root.appendChild(PG.el("div", { class: "error-box", role: "alert", text: err.message }));
  });
})();
