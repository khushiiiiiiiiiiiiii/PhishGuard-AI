/* "Spot the phish" quiz.
   Owner: Member 4 (Cybersecurity Analyst) - awareness content; uses the shared design from Member 3 */
(function () {
  "use strict";
  var el = PG.el;
  var root = document.getElementById("quiz");

  var QUESTIONS = [
    { phish: true, text: 'From: HR Portal <hr-update@company-payroll.top>\nSubject: Salary revision\n\nYour salary slip for December is ready. Sign in with your employee ID and password to download it:\nhttp://company-payroll.top/slip',
      why: "Payroll mail from a .top address that asks you to sign in through a link. Open the payroll system yourself instead." },
    { phish: false, text: "Subject: Book due soon\n\nYour library book 'Computer Networks' is due on 22 December. You can renew it at the library counter or on the library website.",
      why: "No link to click, no pressure, and nothing is asked of you except returning a book." },
    { phish: true, text: "Subject: Delivery attempt failed\n\nWe could not deliver your parcel. Pay a ₹49 redelivery fee within 12 hours:\nhttps://bit.ly/3kPq9aZ",
      why: "A small fee, a deadline and a shortened link that hides where it goes. Three warning signs in two lines." },
    { phish: false, text: "Your OTP is 482913. It is valid for 10 minutes. Do not share it with anyone, including bank staff.",
      why: "It warns you NOT to share the code. A phishing message would ask you to send it." },
    { phish: true, text: "Hi, it's your manager. I'm in a meeting and need a quick favour. Buy 5 gift cards (₹2,000 each) and send me the codes. Keep this between us for now.",
      why: "Gift cards plus secrecy is a classic boss-impersonation scam. Check by phone or in person." },
    { phish: false, text: "Your Zoom meeting 'Project Review' starts in 30 minutes.\nJoin: https://zoom.us/j/9876543210\nPasscode: 421987",
      why: "A link, but to the real zoom.us domain, for a meeting you expected. Links are not always bad." }
  ];

  var index = 0, score = 0;

  function draw() {
    PG.clear(root);
    if (index >= QUESTIONS.length) { finish(); return; }
    var q = QUESTIONS[index];
    var feedback = el("div", { "aria-live": "polite" });
    var buttons = el("div", { class: "btn-row" });
    function answer(guessPhish) {
      var right = guessPhish === q.phish;
      if (right) score++;
      buttons.querySelectorAll("button").forEach(function (b) { b.disabled = true; });
      var next = el("button", { class: "btn btn-small", type: "button", text: index === QUESTIONS.length - 1 ? "See your score" : "Next email" });
      next.addEventListener("click", function () { index++; draw(); });
      feedback.appendChild(el("div", { class: "quiz-feedback " + (right ? "right" : "wrong") },
        el("strong", { text: (right ? "Correct. " : "Not quite. ") + "This one is " + (q.phish ? "phishing." : "legitimate.") }),
        el("span", { text: q.why })));
      feedback.appendChild(el("div", { class: "btn-row" , style: null }, next));
      next.focus();
    }
    var bp = el("button", { class: "btn", type: "button", text: "Phishing" });
    var bl = el("button", { class: "btn btn-ghost", type: "button", text: "Legitimate" });
    bp.addEventListener("click", function () { answer(true); });
    bl.addEventListener("click", function () { answer(false); });
    buttons.appendChild(bp); buttons.appendChild(bl);
    root.appendChild(el("div", { class: "quiz-top" }, el("span", { text: "Email " + (index + 1) + " of " + QUESTIONS.length }), el("span", { text: "Score: " + score })));
    root.appendChild(el("div", { class: "doc", text: q.text }));
    root.appendChild(buttons);
    root.appendChild(feedback);
  }

  function finish() {
    var again = el("button", { class: "btn", type: "button", text: "Try again" });
    again.addEventListener("click", function () { index = 0; score = 0; draw(); });
    var msg = score === QUESTIONS.length ? "Sharp eyes. You caught every one." :
      score >= 4 ? "Good work. Re-read the warning signs above for the ones you missed." :
      "Worth another go. Look for pressure, secret requests and odd links.";
    root.appendChild(el("h3", { text: "You got " + score + " out of " + QUESTIONS.length }));
    root.appendChild(el("p", { class: "hint", text: msg }));
    root.appendChild(el("div", { class: "btn-row" }, again));
    root.lastChild.style.marginTop = "16px";
  }
  draw();
})();
