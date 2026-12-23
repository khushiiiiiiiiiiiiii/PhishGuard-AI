/* Shared helpers.
   Owner: Member 3 (Frontend Developer & UI Designer)

   SECURITY NOTE: every piece of text from the server or from an email is added to the
   page with textContent / createTextNode, never innerHTML. That means a malicious email
   (for example one containing <script>) is displayed as plain text and can never run. */
(function () {
  "use strict";

  function el(tag, attrs) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        var value = attrs[key];
        if (value === null || value === undefined || value === false) return;
        if (key === "class") node.className = value;
        else if (key === "text") node.textContent = value;
        else node.setAttribute(key, value === true ? "" : value);
      });
    }
    function add(child) {
      if (child === null || child === undefined || child === false) return;
      if (Array.isArray(child)) { child.forEach(add); return; }   // lists of children are allowed
      node.appendChild(child.nodeType ? child : document.createTextNode(String(child)));
    }
    for (var i = 2; i < arguments.length; i++) add(arguments[i]);
    return node;
  }

  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); return node; }

  function api(path, options) {
    options = options || {};
    var init = { method: options.method || "GET", headers: { Accept: "application/json" } };
    if (options.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    return fetch(path, init).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (data) {
        if (!res.ok) {
          var err = new Error((data && data.error) || "Something went wrong (" + res.status + ").");
          err.status = res.status;
          throw err;
        }
        return data;
      });
    }, function () {
      throw new Error("Could not reach the server. Is it still running?");
    });
  }

  function parseDate(value) { return new Date(String(value).replace(" ", "T") + "Z"); }
  function formatDate(value) {
    return parseDate(value).toLocaleString([], { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });
  }
  function pct(x) { return Math.round(x * 100) + "%"; }
  function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  function toast(message) {
    var node = el("div", { class: "toast", role: "status", text: message });
    document.body.appendChild(node);
    setTimeout(function () { node.remove(); }, 2600);
  }

  window.PG = { el: el, clear: clear, api: api, formatDate: formatDate, pct: pct, capitalize: capitalize, toast: toast };
})();
