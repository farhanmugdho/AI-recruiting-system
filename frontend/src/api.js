function errorMessage(data, fallback) {
  const detail = data?.detail ?? data?.error ?? data?.message;
  if (Array.isArray(detail)) return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  if (detail && typeof detail === "object") return detail.message || JSON.stringify(detail);
  return detail || fallback;
}

async function readError(res, fallback) {
  const data = await res.json().catch(() => ({}));
  return new Error(errorMessage(data, fallback));
}

export async function screenCandidate(formData) {
  const res = await fetch("/api/screen", { method: "POST", body: formData });
  if (!res.ok) throw await readError(res, "Request failed");
  return res.json();
}

export async function getCandidates() {
  const res = await fetch("/api/candidates");
  if (!res.ok) throw await readError(res, "Failed to load candidates");
  return res.json();
}

export async function generateInterview(candidateId) {
  const fd = new FormData();
  fd.append("candidate_id", String(candidateId));
  const res = await fetch("/api/interview/generate", { method: "POST", body: fd });
  if (!res.ok) throw await readError(res, "Failed to generate questions");
  return res.json();
}

export async function startInterview(candidateId) {
  const fd = new FormData();
  fd.append("candidate_id", String(candidateId));
  const res = await fetch("/api/interview/start", { method: "POST", body: fd });
  if (!res.ok) throw await readError(res, "Failed to start interview");
  return res.json();
}

export async function sendInterviewAnswer(payload) {
  const res = await fetch("/api/interview/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw await readError(res, "Failed to send answer");
  return res.json();
}

export async function getJobs() {
  const res = await fetch("/api/jobs");
  if (!res.ok) return [];
  return res.json();
}

export async function getRoles() {
  const res = await fetch("/api/roles");
  if (!res.ok) return { groups: [], titles: [] };
  return res.json();
}

export async function createJob(payload) {
  const res = await fetch("/api/jobs", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
  if (!res.ok) throw await readError(res, "Failed to create job");
  return res.json();
}
