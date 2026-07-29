(function () {
  "use strict";

  const state = {
    all: [],
    filtered: [],
    index: 0,
    lang: "all",
  };

  const card = document.getElementById("card");
  const prevBtn = document.getElementById("prevBtn");
  const nextBtn = document.getElementById("nextBtn");
  const posLabel = document.getElementById("posLabel");
  const totalLabel = document.getElementById("totalLabel");
  const progressFill = document.getElementById("progressFill");
  const langButtons = document.querySelectorAll(".lang-btn");

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function renderCodeBlock(codeStr) {
    const lines = String(codeStr).split("\n");
    const rows = lines
      .map((line, i) => {
        return (
          '<tr><td class="code-line-num">' +
          (i + 1) +
          '</td><td class="code-line-text">' +
          (escapeHtml(line) || "&nbsp;") +
          "</td></tr>"
        );
      })
      .join("");
    return (
      '<div class="code-block"><div class="code-block-inner"><table>' +
      rows +
      "</table></div></div>"
    );
  }

  function langLabel(lang) {
    if (lang === "python") return "PYTHON";
    if (lang === "c") return "C";
    return (lang || "").toUpperCase();
  }

  function renderProblem(p) {
    if (p.type === "process-note") {
      card.innerHTML =
        '<div class="card-id-row">' +
        '<span class="card-id">' + escapeHtml(p.id) + "</span>" +
        '<span class="card-topic">' + escapeHtml(p.topic || "") + "</span>" +
        "</div>" +
        '<div class="card-title">' + escapeHtml(p.misconception) + "</div>" +
        '<div class="process-note">' +
        "<strong>Not a standard Refute Problem.</strong> " +
        escapeHtml(p.explanation) +
        "</div>" +
        '<div class="diag-meta" style="margin-top:16px;">Source: ' +
        escapeHtml(p.source || "") +
        "</div>";
      return;
    }

    card.innerHTML =
      '<div class="card-id-row">' +
      '<span class="card-id">' + escapeHtml(p.id) + "</span>" +
      '<span class="card-topic">' + escapeHtml(p.topic || "") + "</span>" +
      "</div>" +
      '<div class="card-title">' + escapeHtml(p.misconception) + "</div>" +
      '<div class="section-label label-task">Task</div>' +
      '<div class="task-text">' + escapeHtml(p.task) + "</div>" +
      '<div class="section-label label-code">Buggy Code &middot; ' + langLabel(p.language) + "</div>" +
      renderCodeBlock(p.buggy_code) +
      '<div class="section-label label-counter">Sample Counter-Example</div>' +
      '<div class="counter-example">' + escapeHtml(p.counter_example) + "</div>" +
      '<button class="reveal-btn" id="revealBtn" aria-expanded="false">' +
      '<span>Reveal diagnostic</span>' +
      '<svg class="chev" width="12" height="12" viewBox="0 0 12 12" fill="none"><path d="M2.5 4.5 6 8l3.5-3.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
      "</button>" +
      '<div class="diagnostic-panel" id="diagnosticPanel">' +
      '<div class="diag-row">' +
      '<div class="diag-col"><span class="diag-tag expected">Expected output</span>' +
      '<div class="diag-value">' + escapeHtml(p.expected_output) + "</div></div>" +
      '<div class="diag-col"><span class="diag-tag actual">Actual output</span>' +
      '<div class="diag-value">' + escapeHtml(p.actual_output) + "</div></div>" +
      "</div>" +
      '<div class="diag-explain-label">$ explain --why-it-fails</div>' +
      '<div class="diag-explain-text">' + escapeHtml(p.explanation) + "</div>" +
      '<div class="diag-meta">Misconception: ' + escapeHtml(p.misconception) +
      "<br>Source: " + escapeHtml(p.source || "") + "</div>" +
      "</div>";

    const revealBtn = document.getElementById("revealBtn");
    const panel = document.getElementById("diagnosticPanel");
    revealBtn.addEventListener("click", function () {
      const open = panel.classList.toggle("is-open");
      revealBtn.classList.toggle("is-open", open);
      revealBtn.setAttribute("aria-expanded", String(open));
      revealBtn.querySelector("span").textContent = open
        ? "Hide diagnostic"
        : "Reveal diagnostic";
    });
  }

  function applyFilter() {
    state.filtered =
      state.lang === "all"
        ? state.all
        : state.all.filter(function (p) {
            return p.language === state.lang;
          });
    state.index = 0;
    update();
  }

  function update() {
    if (!state.filtered.length) {
      card.innerHTML = '<div class="process-note">No problems match this filter yet.</div>';
      posLabel.textContent = "0";
      totalLabel.textContent = "0";
      progressFill.style.width = "0%";
      prevBtn.disabled = true;
      nextBtn.disabled = true;
      return;
    }
    const p = state.filtered[state.index];
    renderProblem(p);
    posLabel.textContent = state.index + 1;
    totalLabel.textContent = state.filtered.length;
    progressFill.style.width =
      ((state.index + 1) / state.filtered.length) * 100 + "%";
    prevBtn.disabled = state.index === 0;
    nextBtn.disabled = state.index === state.filtered.length - 1;
  }

  function next() {
    if (state.index < state.filtered.length - 1) {
      state.index += 1;
      update();
    }
  }
  function prev() {
    if (state.index > 0) {
      state.index -= 1;
      update();
    }
  }

  prevBtn.addEventListener("click", prev);
  nextBtn.addEventListener("click", next);

  langButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      langButtons.forEach(function (b) { b.classList.remove("is-active"); });
      btn.classList.add("is-active");
      state.lang = btn.getAttribute("data-lang");
      applyFilter();
    });
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "ArrowRight") next();
    if (e.key === "ArrowLeft") prev();
    if (e.key === " ") {
      const revealBtn = document.getElementById("revealBtn");
      if (revealBtn) {
        e.preventDefault();
        revealBtn.click();
      }
    }
  });

  fetch("data/problems.json")
    .then(function (res) {
      if (!res.ok) throw new Error("Failed to load problems.json");
      return res.json();
    })
    .then(function (data) {
      state.all = data.problems || [];
      applyFilter();
    })
    .catch(function (err) {
      card.innerHTML =
        '<div class="process-note">Could not load data/problems.json. If you are viewing this file directly (file://), serve it with a local server instead, e.g. <code>python3 -m http.server</code>, since browsers block fetch() on local files. Error: ' +
        escapeHtml(err.message) +
        "</div>";
    });
})();
