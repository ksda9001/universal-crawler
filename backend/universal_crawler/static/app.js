const form = document.querySelector("#crawl-form");
const log = document.querySelector("#log");
const fields = {
  state: document.querySelector("#state"),
  downloaded: document.querySelector("#downloaded"),
  failed: document.querySelector("#failed"),
  skipped: document.querySelector("#skipped"),
  serverState: document.querySelector("#server-state"),
  manifestPath: document.querySelector("#manifest-path"),
  pause: document.querySelector("#pause"),
  resume: document.querySelector("#resume"),
  stop: document.querySelector("#stop"),
};

let activeJobId = null;
let socket = null;

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  const payload = {
    start_url: data.get("start_url"),
    output_dir: data.get("output_dir"),
    max_depth: Number(data.get("max_depth")),
    max_urls: Number(data.get("max_urls")),
    concurrency: Number(data.get("concurrency")),
    per_host: Number(data.get("per_host")),
    timeout: Number(data.get("timeout")),
    retries: Number(data.get("retries")),
    include_third_party_assets: data.get("include_third_party_assets") === "on",
  };
  const response = await fetch("/api/jobs", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    appendLog(`error ${await response.text()}`);
    return;
  }
  const job = await response.json();
  activeJobId = job.job_id;
  setState(job.state);
  setControls(true);
  appendLog(`job ${activeJobId} started`);
  connectEvents(activeJobId);
  refreshJob();
});

fields.pause.addEventListener("click", () => control("pause"));
fields.resume.addEventListener("click", () => control("resume"));
fields.stop.addEventListener("click", () => control("stop"));

async function control(action) {
  if (!activeJobId) return;
  const response = await fetch(`/api/jobs/${activeJobId}/${action}`, { method: "POST" });
  if (response.ok) {
    const job = await response.json();
    setState(job.state);
    appendLog(`${action} ${job.state}`);
  }
}

function connectEvents(jobId) {
  if (socket) socket.close();
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  socket = new WebSocket(`${protocol}://${location.host}/api/jobs/${jobId}/events`);
  socket.onmessage = (message) => {
    const event = JSON.parse(message.data);
    if (event.type === "resource") {
      appendLog(`${event.status || "ERR"} ${event.url}`);
      refreshJob();
    } else if (event.type === "complete" || event.type === "state") {
      setState(event.state);
      refreshJob();
    } else if (event.type === "error") {
      appendLog(`error ${event.error}`);
    }
  };
}

async function refreshJob() {
  if (!activeJobId) return;
  const [jobResponse, manifestResponse] = await Promise.all([
    fetch(`/api/jobs/${activeJobId}`),
    fetch(`/api/jobs/${activeJobId}/manifest`),
  ]);
  if (!jobResponse.ok) return;
  const job = await jobResponse.json();
  const summary = job.summary || {};
  setState(job.state);
  fields.downloaded.textContent = summary.downloaded ?? "0";
  fields.failed.textContent = summary.failed ?? "0";
  fields.skipped.textContent = summary.skipped ?? "0";
  if (manifestResponse.ok) {
    const manifest = await manifestResponse.json();
    fields.manifestPath.textContent = manifest.manifest_path;
  }
}

function setState(value) {
  fields.state.textContent = value || "idle";
  fields.serverState.textContent = value || "Idle";
  if (["completed", "failed", "stopped"].includes(value)) {
    setControls(false);
  }
}

function setControls(enabled) {
  fields.pause.disabled = !enabled;
  fields.resume.disabled = !enabled;
  fields.stop.disabled = !enabled;
}

function appendLog(text) {
  const line = document.createElement("div");
  line.className = "line";
  line.textContent = `[${new Date().toLocaleTimeString()}] ${text}`;
  log.prepend(line);
}
