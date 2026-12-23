/* Analyze page.
   Owner: Member 3 (Frontend Developer & UI Designer) */
(function () {
  "use strict";
  var MAX = 20000;
  var form = document.getElementById("analyze-form");
  var box = document.getElementById("email-text");
  var counter = document.getElementById("email-count");
  var errorBox = document.getElementById("form-error");
  var button = document.getElementById("analyze-btn");
  var result = document.getElementById("result");

  var SAMPLES = {
    bank: 'From: "SBI Customer Care" <alert@sbi-secure-verify.xyz>\nSubject: Account suspended\n\nDear Customer,\n\nWe detected unusual activity on your account and it has been temporarily suspended. You must verify your identity within 24 hours or your account will be permanently closed.\n\nPlease confirm your password, card number and OTP here:\nhttp://sbi-secure-verify.xyz/login\n\nSBI Security Team',
    prize: "Congratulations!!! You have been selected as the lucky winner of ₹50,000 in our annual lucky draw.\n\nTo claim your prize, reply with your full name, bank account number and IFSC code. A small processing fee of ₹499 must be paid before the amount can be released.\n\nThis offer is valid for 24 hours only. Claim now: https://bit.ly/3xPrize9",
    class: "Subject: DBMS lab viva\n\nHi all,\n\nQuick reminder that the DBMS lab viva is on Thursday at 10 AM in Lab 2. Please carry your records and the printed project report.\n\nThe schedule is on the department notice board. Let me know if you have any clashes.\n\nThanks,\nProf. Mehta",
    otp: "Your OTP for logging in to the student portal is 582931. It is valid for 5 minutes.\n\nDo not share this OTP with anyone. University staff will never ask you for it."
  };

  function updateCount() {
    var n = box.value.length;
    counter.textContent = n.toLocaleString() + " / " + MAX.toLocaleString() + " characters";
    counter.classList.toggle("over", n > MAX);
  }
  function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = !message;
  }

  box.addEventListener("input", updateCount);
  document.querySelectorAll("[data-sample]").forEach(function (b) {
    b.addEventListener("click", function () {
      box.value = SAMPLES[b.getAttribute("data-sample")];
      updateCount(); showError(""); box.focus();
    });
  });
  document.getElementById("clear-btn").addEventListener("click", function () {
    box.value = ""; updateCount(); showError(""); result.hidden = true; PG.clear(result); box.focus();
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var text = box.value.trim();
    if (text.length < 15) { showError("Paste at least 15 characters of email text."); box.focus(); return; }
    if (text.length > MAX) { showError("The email is too long. The limit is " + MAX.toLocaleString() + " characters."); return; }
    showError("");
    button.disabled = true; button.textContent = "Analyzing...";
    PG.api("/api/analyze", { method: "POST", body: { text: text } }).then(function (data) {
      result.hidden = false;
      PG.renderResult(result, data);
      result.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
    }).catch(function (err) {
      showError(err.message);
    }).then(function () {
      button.disabled = false; button.textContent = "Analyze email";
    });
  });
  updateCount();
})();
