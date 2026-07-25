// ---------------------------------------------------------------
// Page Pulse — frontend logic
// Talks to the FastAPI backend's POST /analyze endpoint.
// ---------------------------------------------------------------

// Point this at your deployed Render backend, e.g.
// "https://page-pulse-api.onrender.com"
const API_BASE_URL =
  window.PAGE_PULSE_API_BASE_URL || "https://page-pulse-eg9e.onrender.com";

const form = document.getElementById("analyzeForm");
const urlInput = document.getElementById("urlInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const formError = document.getElementById("formError");

const resultsSection = document.getElementById("resultsSection");
const errorSection = document.getElementById("errorSection");

const statusBadge = document.getElementById("statusBadge");
const resultUrl = document.getElementById("resultUrl");
const copyJsonBtn = document.getElementById("copyJsonBtn");
const resetBtn = document.getElementById("resetBtn");
const errorResetBtn = document.getElementById("errorResetBtn");

const pulseResult = document.getElementById("pulseResult");

const fields = {
  status: document.getElementById("valStatus"),
  responseTime: document.getElementById("valResponseTime"),
  title: document.getElementById("valTitle"),
  meta: document.getElementById("valMeta"),
  h1: document.getElementById("valH1"),
  alt: document.getElementById("valAlt"),
  words: document.getElementById("valWords"),
  analyzedAt: document.getElementById("valAnalyzedAt"),
};

const scoreNumber = document.getElementById("scoreNumber");
const scoreRingFill = document.getElementById("scoreRingFill");
const scoreBreakdown = document.getElementById("scoreBreakdown");
const errorCode = document.getElementById("errorCode");
const errorMessage = document.getElementById("errorMessage");

let lastPayload = null;

// A friendly, URL-shaped nudge before we even hit the network.
function looksLikeUrl(value) {
  try {
    const withScheme = /^https?:\/\//i.test(value) ? value : `https://${value}`;
    const parsed = new URL(withScheme);
    return Boolean(parsed.hostname && parsed.hostname.includes("."));
  } catch {
    return false;
  }
}

function setLoading(isLoading) {
  analyzeBtn.disabled = isLoading;
  analyzeBtn.classList.toggle("loading", isLoading);
  pulseResult?.classList.toggle("scanning", isLoading);
}

function showError(status, message) {
  resultsSection.hidden = true;
  errorSection.hidden = false;
  errorCode.textContent = status ? `Error ${status}` : "Network error";
  errorMessage.textContent = message || "Something went wrong.";
  errorSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function hidePanels() {
  resultsSection.hidden = true;
  errorSection.hidden = true;
  formError.hidden = true;
}

function statusBadgeClass(status) {
  if (status >= 200 && status < 300) return "";
  if (status >= 300 && status < 400) return "warn";
  return "bad";
}

// Renders a jagged "pulse" line whose spikiness reflects the score:
// higher score -> calmer line, lower score -> more erratic spikes.
function renderPulseLine(score) {
  const width = 600;
  const height = 80;
  const mid = height / 2;
  const points = [`0,${mid}`];
  const segments = 14;
  const chaos = (100 - score) / 100; // 0 = calm, 1 = chaotic

  for (let i = 1; i < segments; i++) {
    const x = Math.round((width / segments) * i);
    const spike = chaos * (Math.sin(i * 1.7) * 28 + (i % 3 === 0 ? 14 : 0));
    const y = Math.round(mid - spike);
    points.push(`${x},${Math.max(6, Math.min(height - 6, y))}`);
  }
  points.push(`${width},${mid}`);

  pulseResult.innerHTML = `<polyline points="${points.join(" ")}" />`;
  pulseResult.querySelector("polyline").style.stroke =
    score >= 80 ? "var(--mint)" : score >= 50 ? "var(--amber)" : "var(--red)";
}

// --- Additional feature: page quality score. Not part of the required API. ---
function computeQualityScore(data) {
  const checks = [
    { label: "Title present", pass: Boolean(data.title) },
    { label: "Meta description present", pass: Boolean(data.meta_description) },
    { label: "Exactly one H1", pass: data.h1_count === 1 },
    { label: "No images missing ALT text", pass: data.missing_alt_images === 0 },
    { label: "Healthy word count (>= 200)", pass: data.word_count >= 200 },
  ];
  const pointsEach = 100 / checks.length;
  const score = Math.round(checks.filter((c) => c.pass).length * pointsEach);
  return { score, checks };
}

function renderScore(data) {
  const { score, checks } = computeQualityScore(data);
  scoreNumber.textContent = score;

  const circumference = 2 * Math.PI * 52; // matches r=52 in the SVG
  const offset = circumference - (score / 100) * circumference;
  scoreRingFill.style.strokeDasharray = `${circumference}`;
  scoreRingFill.style.strokeDashoffset = `${circumference}`;
  requestAnimationFrame(() => {
    scoreRingFill.style.strokeDashoffset = `${offset}`;
  });
  scoreRingFill.style.stroke =
    score >= 80 ? "var(--mint)" : score >= 50 ? "var(--amber)" : "var(--red)";

  scoreBreakdown.innerHTML = checks
    .map(
      (c) =>
        `<li><span class="dot ${c.pass ? "pass" : "fail"}"></span>${c.label}</li>`
    )
    .join("");

  renderPulseLine(score);
}

function renderResults(data) {
  lastPayload = data;

  statusBadge.textContent = String(data.status);
  statusBadge.className = `status-badge ${statusBadgeClass(data.status)}`;
  resultUrl.textContent = data.url;
  resultUrl.title = data.url;

  fields.status.textContent = data.status;
  fields.responseTime.textContent = `${data.response_time_ms} ms`;
  fields.title.textContent = data.title || "— not found —";
  fields.meta.textContent = data.meta_description || "— not found —";
  fields.h1.textContent = data.h1_count;
  fields.alt.textContent = data.missing_alt_images;
  fields.words.textContent = data.word_count.toLocaleString();
  fields.analyzedAt.textContent = formatTimestamp(data.analyzed_at);

  renderScore(data);

  errorSection.hidden = true;
  resultsSection.hidden = false;
  resultsSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function formatTimestamp(iso) {
  try {
    const date = new Date(iso);
    return date.toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}

async function analyzeUrl(rawUrl) {
  const url = /^https?:\/\//i.test(rawUrl) ? rawUrl : `https://${rawUrl}`;

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
  } catch (networkErr) {
    showError(null, "Couldn't reach the Page Pulse API. Check your connection or try again.");
    return;
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    showError(response.status, "The server sent back something unexpected.");
    return;
  }

  if (!response.ok) {
    showError(response.status, payload.error || "The audit failed.");
    return;
  }

  renderResults(payload);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hidePanels();

  const rawUrl = urlInput.value.trim();

  if (!rawUrl || !looksLikeUrl(rawUrl)) {
    formError.textContent = "Enter a valid URL, e.g. https://example.com";
    formError.hidden = false;
    urlInput.focus();
    return;
  }

  setLoading(true);
  try {
    await analyzeUrl(rawUrl);
  } finally {
    setLoading(false);
  }
});

copyJsonBtn.addEventListener("click", async () => {
  if (!lastPayload) return;
  try {
    await navigator.clipboard.writeText(JSON.stringify(lastPayload, null, 2));
    copyJsonBtn.textContent = "Copied!";
    copyJsonBtn.classList.add("copied");
    setTimeout(() => {
      copyJsonBtn.textContent = "Copy JSON";
      copyJsonBtn.classList.remove("copied");
    }, 1600);
  } catch {
    copyJsonBtn.textContent = "Copy failed";
    setTimeout(() => (copyJsonBtn.textContent = "Copy JSON"), 1600);
  }
});

function resetToForm() {
  hidePanels();
  urlInput.value = "";
  urlInput.focus();
}

resetBtn.addEventListener("click", resetToForm);
errorResetBtn.addEventListener("click", resetToForm);