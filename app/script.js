/* GymIQ · Pipeline UI
   - Submits user actions to /api/request (Python server appends to inbox)
   - Polls /state.json for orchestrator updates
   - Renders cards by stage
*/

const POLL_MS = 1500;

const els = {
  form: document.getElementById("exerciseForm"),
  input: document.getElementById("exerciseInput"),
  analyzeBtn: document.getElementById("analyzeBtn"),
  chips: document.querySelectorAll(".chip"),
  topStatusText: document.getElementById("topStatusText"),
  footLeft: document.getElementById("footLeft"),
  footRight: document.getElementById("footRight"),

  cards: {
    input: document.getElementById("cardInput"),
    analysis: document.getElementById("cardAnalysis"),
    frames: document.getElementById("cardFrames"),
    video: document.getElementById("cardVideo"),
  },

  analysisLoading: document.getElementById("analysisLoading"),
  analysisContent: document.getElementById("analysisContent"),
  analysisActions: document.getElementById("analysisActions"),
  analysisFeedback: document.getElementById("analysisFeedback"),
  analysisSub: document.getElementById("analysisSub"),

  framesGrid: document.getElementById("framesGrid"),
  framesActions: document.getElementById("framesActions"),
  framesFeedback: document.getElementById("framesFeedback"),

  videoWrap: document.getElementById("videoWrap"),
  videoActions: document.getElementById("videoActions"),
  videoDownload: document.getElementById("videoDownload"),
};

let lastFp = "";

// ── form submit ─────────────────────────────────────────
els.form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const exercise = els.input.value.trim();
  if (!exercise) return;
  await request("analyze", { exercise });
  els.analyzeBtn.disabled = true;
  els.analyzeBtn.querySelector("span").textContent = "נשלח…";
});

// ── suggest chips ──────────────────────────────────────
els.chips.forEach((chip) => {
  chip.addEventListener("click", () => {
    els.input.value = chip.dataset.suggest;
    els.input.focus();
  });
});

// ── action buttons (event delegation) ──────────────────
document.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-action]");
  if (!btn) return;
  const action = btn.dataset.action;

  if (action === "approve-analysis") {
    await request("approve", { stage: "kinesiology" });
  } else if (action === "regen-analysis") {
    await request("regenerate", {
      stage: "kinesiology",
      feedback: els.analysisFeedback.value.trim(),
    });
    els.analysisFeedback.value = "";
  } else if (action === "approve-frames") {
    await request("approve", { stage: "images" });
  } else if (action === "regen-frames") {
    await request("regenerate", {
      stage: "images",
      feedback: els.framesFeedback.value.trim(),
    });
    els.framesFeedback.value = "";
  } else if (action === "new-exercise") {
    await request("reset", {});
    location.reload();
  }
});

async function request(kind, payload) {
  try {
    const res = await fetch("/api/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind, payload, ts: Date.now() }),
    });
    if (!res.ok) throw new Error("request failed");
  } catch (err) {
    console.error("API error", err);
    alert("שגיאה בשליחת הבקשה. בדוק שהשרת רץ.");
  }
}

// ── poll state.json ─────────────────────────────────────
async function tick() {
  try {
    const res = await fetch(`/state.json?t=${Date.now()}`, { cache: "no-store" });
    if (!res.ok) return;
    const state = await res.json();
    const fp = JSON.stringify(state);
    if (fp !== lastFp) {
      render(state);
      lastFp = fp;
    }
    els.footLeft.textContent = new Date().toLocaleTimeString("he-IL", { hour12: false });
  } catch (_) {}
}

function render(state) {
  els.topStatusText.textContent = humanStage(state.stage);
  els.footRight.textContent = `stage · ${state.stage || "idle"}`;

  // input card
  if (state.exercise?.display) {
    els.input.value = state.exercise.display;
  }
  if (state.stage === "idle") {
    els.analyzeBtn.disabled = false;
    els.analyzeBtn.querySelector("span").textContent = "נתח קינסיולוגית";
    els.cards.input.classList.remove("is-done");
    activate("input");
  } else {
    els.cards.input.classList.add("is-done");
    els.cards.input.classList.remove("is-active");
    els.analyzeBtn.disabled = true;
    els.analyzeBtn.querySelector("span").textContent = "בעיבוד…";
  }

  // KINESIOLOGY card
  const kin = state.stages.kinesiology;
  if (kin.status !== "pending") {
    els.cards.analysis.hidden = false;
    if (kin.status === "running") {
      activate("analysis");
      els.analysisLoading.hidden = false;
      els.analysisContent.hidden = true;
      els.analysisActions.hidden = true;
    } else if (kin.status === "await_approval") {
      activate("analysis");
      els.analysisLoading.hidden = true;
      els.analysisContent.hidden = false;
      els.analysisActions.hidden = false;
      renderAnalysis(kin.content);
    } else if (kin.status === "approved" || kin.status === "done") {
      els.cards.analysis.classList.add("is-done");
      els.cards.analysis.classList.remove("is-active");
      els.analysisLoading.hidden = true;
      els.analysisContent.hidden = false;
      els.analysisActions.hidden = true;
      renderAnalysis(kin.content);
    }
  }

  // FRAMES card
  const fr = state.stages.images;
  if (fr.status !== "pending") {
    els.cards.frames.hidden = false;
    renderFrames(fr);
    if (fr.status === "running") {
      activate("frames");
      els.framesActions.hidden = true;
    } else if (fr.status === "await_approval") {
      activate("frames");
      els.framesActions.hidden = false;
    } else if (fr.status === "approved" || fr.status === "done") {
      els.cards.frames.classList.add("is-done");
      els.cards.frames.classList.remove("is-active");
      els.framesActions.hidden = true;
    }
  }

  // VIDEO card
  const vd = state.stages.video;
  if (vd.status !== "pending") {
    els.cards.video.hidden = false;
    renderVideo(vd);
    if (vd.status === "running") {
      activate("video");
      els.videoActions.hidden = true;
    } else if (vd.status === "done") {
      activate("video");
      els.cards.video.classList.add("is-done");
      els.videoActions.hidden = false;
    }
  }
}

function activate(which) {
  Object.entries(els.cards).forEach(([key, card]) => {
    if (key === which) card.classList.add("is-active");
    else card.classList.remove("is-active");
  });
}

function humanStage(s) {
  return ({
    idle: "מוכן",
    kinesiology: "ניתוח קינסיולוגי",
    images: "יצירת תמונות",
    video: "יצירת סרטון",
    done: "הושלם",
  })[s] || "מוכן";
}

// ── render: analysis ────────────────────────────────────
function renderAnalysis(c) {
  if (!c) {
    els.analysisContent.replaceChildren();
    return;
  }
  const root = document.createElement("div");

  if (c.summary) {
    const p = document.createElement("p");
    p.className = "summary";
    p.textContent = c.summary;
    root.appendChild(p);
  }

  if (c.meta && Object.keys(c.meta).length) {
    const row = document.createElement("div");
    row.className = "meta-row";
    for (const [k, v] of Object.entries(c.meta)) {
      const span = document.createElement("span");
      const strong = document.createElement("strong");
      strong.textContent = v;
      span.textContent = `${k}: `;
      span.appendChild(strong);
      row.appendChild(span);
    }
    root.appendChild(row);
  }

  appendList(root, "מובילים ראשיים", c.primary_movers);
  appendList(root, "מייצבים", c.stabilizers);
  appendList(root, "תנועות מפרקיות", c.joint_actions);

  if (c.phases && Object.keys(c.phases).length) {
    const h = document.createElement("h3");
    h.textContent = "פאזות תנועה";
    root.appendChild(h);
    for (const [name, desc] of Object.entries(c.phases)) {
      const ph = document.createElement("div");
      ph.className = "phase";
      const n = document.createElement("span");
      n.className = "phase-name";
      n.textContent = name;
      const d = document.createElement("span");
      d.className = "phase-desc";
      d.textContent = desc;
      ph.appendChild(n);
      ph.appendChild(d);
      root.appendChild(ph);
    }
  }

  appendList(root, "דגשי ביצוע", c.cues);

  els.analysisContent.replaceChildren(root);
}

function appendList(root, title, items) {
  if (!items?.length) return;
  const h = document.createElement("h3");
  h.textContent = title;
  root.appendChild(h);
  const ul = document.createElement("ul");
  items.forEach((it) => {
    const li = document.createElement("li");
    li.textContent = it;
    ul.appendChild(li);
  });
  root.appendChild(ul);
}

// ── render: frames ──────────────────────────────────────
function renderFrames(stage) {
  ["start", "mid", "end"].forEach((pos) => {
    const fig = els.framesGrid.querySelector(`.frame[data-pos="${pos}"]`);
    const plate = fig.querySelector(".frame__plate");
    const url = stage.frames?.[pos];
    fig.classList.remove("is-loading");
    plate.replaceChildren();

    if (url && isSafeMediaUrl(url)) {
      const img = document.createElement("img");
      img.alt = pos;
      img.src = `${url}?t=${Date.now()}`;
      plate.appendChild(img);
    } else {
      if (stage.status === "running") fig.classList.add("is-loading");
      const span = document.createElement("span");
      span.className = "mono";
      span.textContent = ({ start: "התחלה", mid: "אמצע", end: "סיום" })[pos];
      plate.appendChild(span);
    }
  });
}

// ── render: video ───────────────────────────────────────
function renderVideo(stage) {
  els.videoWrap.replaceChildren();
  if (stage.url && isSafeMediaUrl(stage.url)) {
    const v = document.createElement("video");
    v.src = `${stage.url}?t=${Date.now()}`;
    v.autoplay = true;
    v.loop = true;
    v.muted = true;
    v.playsInline = true;
    v.controls = true;
    els.videoWrap.appendChild(v);
    els.videoDownload.href = stage.url;
  } else {
    const plate = document.createElement("div");
    plate.className = "video-plate";
    const breath = document.createElement("div");
    breath.className = "breath breath--sm";
    const span = document.createElement("span");
    span.className = "mono";
    span.textContent = stage.status === "running" ? "מעבדת את הסרטון…" : "ממתין להפעלה…";
    plate.appendChild(breath);
    plate.appendChild(span);
    els.videoWrap.appendChild(plate);
  }
}

function isSafeMediaUrl(u) {
  if (typeof u !== "string") return false;
  if (u.startsWith("./") || u.startsWith("/")) return true;
  if (/^[\w.-]+\/?/.test(u) && !u.includes(":")) return true;
  try {
    const parsed = new URL(u, window.location.href);
    return ["http:", "https:"].includes(parsed.protocol);
  } catch { return false; }
}

setInterval(tick, POLL_MS);
tick();
