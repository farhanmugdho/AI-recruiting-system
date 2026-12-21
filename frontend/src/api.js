export async function screenCandidate(formData) {
  const res = await fetch("/api/screen", { method: "POST", body: formData });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || data.error || "Request failed");
  return data;
}

export async function getCandidates() {
  const res = await fetch("/api/candidates");
  if (!res.ok) throw new Error("Failed to load candidates");
  return res.json();
}

export async function generateInterview(candidateId) {
  const fd = new FormData();
  fd.append("candidate_id", String(candidateId));
  const res = await fetch("/api/interview/generate", { method: "POST", body: fd });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Failed to generate questions");
  return data;
}

export async function startInterview(candidateId) {
  const fd = new FormData();
  fd.append("candidate_id", String(candidateId));
  const res = await fetch("/api/interview/start", { method: "POST", body: fd });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Failed to start interview");
  return data;
}

export async function sendInterviewAnswer(payload) {
  const res = await fetch("/api/interview/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Failed to send answer");
  return data;
}

export async function getJobs() {
  const res = await fetch("/api/jobs");
  if (!res.ok) return [];
  return res.json();
}

export async function createJob(payload) {
  const res = await fetch("/api/jobs", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Failed to create job");
  return data;
}
