import React, { useEffect, useRef, useState } from "react";
import { screenCandidate, getCandidates, startInterview, sendInterviewAnswer, getJobs, createJob, getRoles } from "./api";

const ANSWER_TIME_LIMIT_SECONDS = 15;
const ANSWER_TIME_LIMIT_MS = ANSWER_TIME_LIMIT_SECONDS * 1000;

const DEFAULT_SKILLS = {
  "Junior Software Engineer": "Python, Java, Data Structures, Algorithms, SQL, REST APIs, OOP, Git",
  "Frontend Engineer": "React, Next.js, TypeScript, JavaScript, HTML, CSS, Tailwind, Accessibility, Web Performance, Git",
  "Backend Engineer": "Python, Java, Spring Boot, Go, Node.js, .NET, SQL, PostgreSQL, MongoDB, REST, Redis, Docker",
  "DevOps Engineer": "Docker, Kubernetes, Terraform, CI/CD, GitHub Actions, Jenkins, AWS, Linux, Bash, Git",
  "Machine Learning (ML) Engineer": "Python, PyTorch, TensorFlow, scikit-learn, Machine Learning, Feature Store, Model Deployment, FastAPI, SQL, Docker",
  "Data Analyst / BI Engineer": "SQL, Python, Pandas, NumPy, Tableau, Power BI, Excel, Data Visualization, Statistics, Git",
  "QA / SDET (Software Development Engineer in Test)": "Testing, Unit Testing, Integration Testing, Playwright, Selenium, Load Testing, Python, JavaScript, CI/CD, Git",
  "Embedded Systems Engineer": "C, C++, Rust, RTOS, Microcontrollers, SPI, I2C, UART, Debugging, Git",
  "Product Manager (Technical PM)": "Product Management, Roadmapping, Requirements, Analytics, SQL, Agile, Communication, User Research, Metrics, Documentation",
  "UI/UX Designer": "Figma, User Research, Wireframing, Prototyping, Usability Testing, Interaction Design",
  "Cybersecurity Engineer": "Network Security, Threat Analysis, SIEM, Incident Response, Linux, Scripting",
};

// Used until /api/roles loads; the full 40+ role catalog comes from the backend.
const FALLBACK_ROLE_GROUPS = [
  {
    group: "CSE roles",
    roles: Object.entries(DEFAULT_SKILLS).map(([title, skills]) => ({
      title,
      description: "",
      skills: skills.split(", "),
    })),
  },
];

function Badge({ children, tone = "slate" }) {
  const tones = {
    slate: "bg-slate-100 text-slate-700",
    green: "bg-emerald-100 text-emerald-700",
    amber: "bg-amber-100 text-amber-800",
    red: "bg-rose-100 text-rose-700",
    blue: "bg-blue-100 text-blue-700",
  };
  return <span className={`inline-block rounded-full px-2.5 py-1 text-xs font-medium ${tones[tone] || tones.slate}`}>{children}</span>;
}

function ScoreBar({ label, value }) {
  const v = Math.max(0, Math.min(100, Number(value || 0)));
  const color = v >= 75 ? "bg-emerald-500" : v >= 50 ? "bg-amber-500" : "bg-rose-500";
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-600 mb-1"><span>{label}</span><span>{Math.round(v)}%</span></div>
      <div className="h-2 rounded-full bg-slate-100 overflow-hidden"><div className={`h-full ${color}`} style={{ width: `${v}%` }} /></div>
    </div>
  );
}

function Section({ title, children, right }) {
  return (
    <section className="bg-white rounded-2xl shadow-sm border border-slate-200 p-5">
      <div className="flex items-start justify-between gap-4 mb-4">
        <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
        {right}
      </div>
      {children}
    </section>
  );
}

export default function App() {
  const [jobs, setJobs] = useState([]);
  const [roleCatalog, setRoleCatalog] = useState(FALLBACK_ROLE_GROUPS);
  const [jobTitle, setJobTitle] = useState("Junior Software Engineer");
  const [experience, setExperience] = useState("0-2 years");
  const [requiredSkills, setRequiredSkills] = useState(DEFAULT_SKILLS["Junior Software Engineer"]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [github, setGithub] = useState("");
  const [linkedin, setLinkedin] = useState("");
  const [portfolio, setPortfolio] = useState("");
  const [linkedinProfile, setLinkedinProfile] = useState("");
  const [resume, setResume] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [chat, setChat] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [timeLeftMs, setTimeLeftMs] = useState(ANSWER_TIME_LIMIT_MS);
  const timedOutRef = useRef(false);
  const submitLockRef = useRef(false);
  const [interviewMeta, setInterviewMeta] = useState({
    started: false, done: false, score: null, passed: null, questionNumber: 0, totalQuestions: 5,
    deadline: null, timeLimitSeconds: ANSWER_TIME_LIMIT_SECONDS,
  });

  const allRoles = roleCatalog.flatMap((g) => g.roles || []);
  const selectedRole = allRoles.find((r) => r.title === jobTitle);
  const eligibility = result?.eligibility || {};
  const prepUnlocked = Boolean(eligibility.eligible);
  const identityChecks = result?.identity?.checks || [];
  const identityGroups = (result?.identity?.groups || ["Application", "CV", "GitHub", "LinkedIn", "Portfolio"])
    .map((name) => ({ name, checks: identityChecks.filter((c) => c.group === name) }))
    .filter((g) => g.checks.length > 0);

  function resetInterviewState() {
    setChat([]);
    setChatInput("");
    setTimeLeftMs(ANSWER_TIME_LIMIT_MS);
    timedOutRef.current = false;
    submitLockRef.current = false;
    setInterviewMeta({
      started: false, done: false, score: null, passed: null, questionNumber: 0, totalQuestions: 5,
      deadline: null, timeLimitSeconds: ANSWER_TIME_LIMIT_SECONDS,
    });
  }

  async function refresh() {
    try { setCandidates(await getCandidates()); } catch {}
    try { setJobs(await getJobs()); } catch {}
    try {
      const data = await getRoles();
      if (data?.groups?.length) setRoleCatalog(data.groups);
    } catch {}
  }
  useEffect(() => { refresh(); }, []);

  function onJobTitleChange(v) {
    setJobTitle(v);
    const role = allRoles.find((r) => r.title === v);
    if (role?.skills?.length) setRequiredSkills(role.skills.join(", "));
    else if (DEFAULT_SKILLS[v]) setRequiredSkills(DEFAULT_SKILLS[v]);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(""); setResult(null); resetInterviewState();
    if (!name.trim()) return setError("Candidate name is required.");
    if (!email.trim()) return setError("Email is required for identity verification.");
    if (!github.trim()) return setError("GitHub profile URL is required for identity verification.");
    if (!linkedin.trim()) return setError("LinkedIn profile URL is required for identity verification.");
    if (!resume) return setError("Please upload a resume (PDF, DOCX, or image).");
    const fd = new FormData();
    fd.append("name", name);
    fd.append("email", email);
    fd.append("github_url", github);
    fd.append("linkedin_url", linkedin);
    fd.append("portfolio_url", portfolio);
    fd.append("linkedin_profile_text", linkedinProfile);
    fd.append("job_title", jobTitle);
    fd.append("required_skills", requiredSkills);
    fd.append("resume", resume);
    setLoading(true);
    try {
      const data = await screenCandidate(fd);
      setResult(data);
      await refresh();
    } catch (err) {
      setError(err.message || "Screening failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleStartInterview() {
    if (!result?.candidate?.id) return;
    if (!prepUnlocked) {
      setError("Interview prep is locked: " + (eligibility.reasons || []).join("; ") + ".");
      return;
    }
    setError(""); setChatLoading(true);
    resetInterviewState();
    try {
      const data = await startInterview(result.candidate.id);
      setChat([{ role: "assistant", content: data.question }]);
      setTimeLeftMs((data.time_limit_seconds || ANSWER_TIME_LIMIT_SECONDS) * 1000);
      timedOutRef.current = false;
      setInterviewMeta({
        started: true, done: false, score: null, passed: null,
        questionNumber: data.question_number || 1, totalQuestions: data.total_questions || 5,
        passRule: data.pass_rule, deadline: data.deadline,
        timeLimitSeconds: data.time_limit_seconds || ANSWER_TIME_LIMIT_SECONDS,
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setChatLoading(false);
    }
  }

  async function submitAnswer(answerText, isTimedOut = false) {
    if (!result?.candidate?.id || chatLoading || interviewMeta.done || submitLockRef.current) return;
    if (!isTimedOut && !answerText.trim()) return;
    submitLockRef.current = true;
    const answer = answerText.trim();
    const nextHistory = [...chat, { role: "user", content: isTimedOut ? "(time expired)" : answer }];
    setChat(nextHistory);
    setChatInput("");
    setChatLoading(true);
    try {
      const data = await sendInterviewAnswer({
        candidate_id: result.candidate.id,
        history: chat,
        answer,
        deadline: interviewMeta.deadline,
        timed_out: isTimedOut,
      });
      const updated = [...nextHistory];
      updated[updated.length - 1] = { ...updated[updated.length - 1], score: data.answer_score_out_of_10, evaluation: data.evaluation };
      if (data.done) {
        updated.push({ role: "assistant", content: data.summary || "Interview completed." });
        setInterviewMeta({
          started: true, done: true, score: data.score_out_of_10, passed: data.passed,
          questionNumber: data.question_number || interviewMeta.totalQuestions,
          totalQuestions: data.total_questions || 5, passRule: data.pass_rule || interviewMeta.passRule,
          deadline: null, timeLimitSeconds: data.time_limit_seconds || interviewMeta.timeLimitSeconds,
        });
      } else {
        updated.push({ role: "assistant", content: data.next_question });
        setTimeLeftMs((data.time_limit_seconds || interviewMeta.timeLimitSeconds) * 1000);
        timedOutRef.current = false;
        setInterviewMeta(m => ({
          ...m, started: true, done: false, score: data.score_out_of_10, passed: null,
          questionNumber: data.question_number || (m.questionNumber + 1),
          totalQuestions: data.total_questions || 5, passRule: data.pass_rule || m.passRule,
          deadline: data.deadline, timeLimitSeconds: data.time_limit_seconds || m.timeLimitSeconds,
        }));
      }
      setChat(updated);
    } catch (e) {
      setError(e.message);
    } finally {
      setChatLoading(false);
      submitLockRef.current = false;
    }
  }

  function handleSendAnswer() {
    submitAnswer(chatInput, false);
  }

  // The countdown is driven by the deadline returned by the server. It pauses
  // while the AI is generating the next question and resets on every question.
  useEffect(() => {
    if (!interviewMeta.started || interviewMeta.done || chatLoading || !interviewMeta.deadline) return;
    const target = interviewMeta.deadline * 1000;
    const tick = () => setTimeLeftMs(Math.max(0, Math.round(target - Date.now())));
    tick();
    const id = setInterval(tick, 100);
    return () => clearInterval(id);
  }, [interviewMeta.deadline, interviewMeta.started, interviewMeta.done, chatLoading]);

  useEffect(() => {
    if (!interviewMeta.started || interviewMeta.done || chatLoading || !interviewMeta.deadline) return;
    if (timeLeftMs > 0 || timedOutRef.current) return;
    timedOutRef.current = true;
    submitAnswer("", true);
  }, [timeLeftMs, interviewMeta.started, interviewMeta.done, chatLoading, interviewMeta.deadline]);

  async function handleCreateJob() {
    const skills = requiredSkills.split(",").map(s=>s.trim()).filter(Boolean);
    try {
      await createJob({ title: jobTitle, experience_level: experience, required_skills: skills, description: `Role: ${jobTitle}. Experience: ${experience}.` });
      await refresh();
    } catch (e) { setError(e.message); }
  }

  const a = result?.report || {};
  const m = result?.match || {};
  const ex = result?.extracted || {};
  const verdictTone = a.verdict_label === "good" ? "green" : a.verdict_label === "weak" ? "red" : "amber";

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="mb-8">
          <p className="text-sm font-medium text-blue-700 mb-1">AI-powered hiring workflow</p>
          <h1 className="text-3xl font-bold text-slate-900">AI Recruitment System</h1>
          <p className="text-slate-600 mt-2 max-w-3xl">Upload your CV and get a clear, evidence-based answer: <span className="font-medium">is it good enough for the role, what's strong, and what to fix</span>. Final decisions stay with a human recruiter.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Section title="1. Job description" right={<button onClick={handleCreateJob} className="text-sm px-3 py-2 rounded-lg border border-slate-300 hover:bg-slate-50">Save job</button>}>
            <label className="block text-sm font-medium mb-1">Position ({allRoles.length} CSE roles)</label>
            <select value={jobTitle} onChange={e=>onJobTitleChange(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2 mb-2">
              {roleCatalog.map((group) => (
                <optgroup key={group.group} label={group.group}>
                  {(group.roles || []).map((role) => <option key={role.title} value={role.title}>{role.title}</option>)}
                </optgroup>
              ))}
              <option value="Custom Role">Custom Role</option>
            </select>
            {selectedRole?.description && (
              <div className="mb-3 rounded-lg bg-blue-50 border border-blue-200 px-3 py-2 text-sm text-blue-900">
                <span className="font-medium">{selectedRole.title}:</span> {selectedRole.description}
              </div>
            )}
            <label className="block text-sm font-medium mb-1">Experience level</label>
            <input value={experience} onChange={e=>setExperience(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2 mb-3" />
            <label className="block text-sm font-medium mb-1">Required skills (comma-separated)</label>
            <textarea value={requiredSkills} onChange={e=>setRequiredSkills(e.target.value)} rows={3} className="w-full border border-slate-300 rounded-lg px-3 py-2" />
            <p className="text-xs text-slate-500 mt-2">Saved jobs: {jobs.length}</p>
          </Section>

          <Section title="2. Candidate application">
            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <label className="block text-sm font-medium mb-1">Candidate name *</label>
                <input value={name} onChange={e=>setName(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2" placeholder="Full name" />
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium mb-1">Email * (must match your CV)</label>
                  <input value={email} onChange={e=>setEmail(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2" placeholder="name@email.com" />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">GitHub profile URL * (same person)</label>
                  <input value={github} onChange={e=>setGithub(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2" placeholder="https://github.com/username" />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">LinkedIn URL * (authorized/user-provided only; no scraping)</label>
                <input value={linkedin} onChange={e=>setLinkedin(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2" placeholder="https://linkedin.com/in/..." />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Portfolio URL (optional — included in your resume review)</label>
                <input value={portfolio} onChange={e=>setPortfolio(e.target.value)} className="w-full border border-slate-300 rounded-lg px-3 py-2" placeholder="https://your-portfolio.example.com" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">LinkedIn/profile summary (optional, user-provided)</label>
                <textarea value={linkedinProfile} onChange={e=>setLinkedinProfile(e.target.value)} rows={2} className="w-full border border-slate-300 rounded-lg px-3 py-2" placeholder="Paste authorized/profile-export summary if available" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Resume (PDF, DOCX, or image) *</label>
                <input type="file" accept=".pdf,.docx,image/*" onChange={e=>setResume(e.target.files?.[0] || null)} className="w-full text-sm" />
                <p className="text-xs text-slate-500 mt-1">PDF/DOCX extracted server-side (PyMuPDF/python-docx). Images use OCR when Tesseract is installed.</p>
              </div>
              <p className="text-xs text-slate-500">Your CV, email, GitHub and LinkedIn must belong to the same person. A mismatch stops the application before the interview round.</p>
              {error && <div className="rounded-lg bg-rose-50 border border-rose-200 text-rose-700 px-3 py-2 text-sm whitespace-pre-wrap" role="alert">{error}</div>}
              <button type="submit" disabled={loading} className="bg-blue-700 hover:bg-blue-800 disabled:opacity-60 text-white font-medium px-4 py-2.5 rounded-lg">
                {loading ? "Analyzing CV..." : "Screen & add to shortlist"}
              </button>
            </form>
          </Section>
        </div>

        {result && (
          <div className="mt-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Section title="3. CV verdict (AI-assisted)" right={<div className="flex flex-wrap gap-2 justify-end"><Badge tone={result?.identity?.verified ? "green" : "red"}>{result?.identity?.verified ? "Identity verified" : "Identity mismatch"}</Badge><Badge tone={verdictTone}>{a.verdict || "Assessment ready"}</Badge></div>}>
              <div className="space-y-3 mb-4">
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-xs text-slate-500">CV Rating</div>
                  <div className="text-2xl font-bold text-slate-900">{a.cv_rating_out_of_10 ?? Math.round(((a.overall_score ?? m.overall_match_percent ?? 0) / 10) * 10) / 10}<span className="text-base font-medium text-slate-500"> / 10</span></div>
                </div>
                <ScoreBar label="Overall CV score" value={a.overall_score ?? m.overall_match_percent ?? 0} />
                <ScoreBar label="Role match" value={a.role_match_score ?? m.overall_match_percent ?? 0} />
                <ScoreBar label="CV quality" value={a.cv_quality_score ?? 0} />
              </div>
              <p className="text-sm text-slate-700 mb-3">{a.summary}</p>
              <div className="mb-3">
                <div className="text-sm font-medium mb-1">What's good</div>
                <ul className="list-disc pl-5 text-sm text-slate-700 space-y-1">{(a.strengths||[]).map((s,i)=><li key={i}>{s}</li>)}</ul>
              </div>
              <div className="mb-3">
                <div className="text-sm font-medium mb-1">What's missing / weak</div>
                <ul className="list-disc pl-5 text-sm text-slate-700 space-y-1">{(a.gaps||[]).map((s,i)=><li key={i}>{s}</li>)}</ul>
              </div>
              <div className="mb-3">
                <div className="text-sm font-medium mb-1">How to improve</div>
                <ul className="list-disc pl-5 text-sm text-slate-700 space-y-1">{(a.improvements||[]).map((s,i)=><li key={i}>{s}</li>)}</ul>
              </div>
              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-sm text-amber-900">
                <strong>Human review required:</strong> {a.recommendation} {a.fairness_note ? <span className="block mt-1 text-amber-800">{a.fairness_note}</span> : null}
              </div>
              <div className={`mt-4 p-3 rounded-lg border text-sm ${prepUnlocked ? "bg-emerald-50 border-emerald-200 text-emerald-900" : "bg-rose-50 border-rose-200 text-rose-900"}`}>
                <div className="font-medium mb-1">
                  {prepUnlocked ? "Interview prep unlocked" : "Interview prep locked (80% minimum)"}
                </div>
                <div className="text-xs">Identity check: {eligibility.identity_score ?? result?.identity?.verification_score ?? 0}% / {eligibility.identity_required ?? result?.identity?.required_score ?? 80}% required · CV score: {Math.round(eligibility.overall_score ?? a.overall_score ?? m.overall_match_percent ?? 0)}% / {eligibility.required_percent ?? 80}% required</div>
                {!prepUnlocked && (eligibility.reasons || []).length > 0 && (
                  <ul className="list-disc pl-5 mt-1 text-xs">{(eligibility.reasons || []).map((reason, i) => <li key={i}>{reason}</li>)}</ul>
                )}
              </div>
              <ScoreBar label="Identity verification score" value={result?.identity?.verification_score ?? 0} />
              <button onClick={handleStartInterview} disabled={chatLoading || !prepUnlocked} className="mt-3 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium disabled:opacity-50" title={prepUnlocked ? "Start interview" : "Reach 80% on both scores to unlock interview prep"}>
                {chatLoading && !interviewMeta.started ? "Starting..." : (interviewMeta.started ? "Restart interview" : prepUnlocked ? "Start AI interview (chat)" : "Interview prep locked — need 80%")}
              </button>
            </Section>

            <Section title="Extracted resume data">
              <div className="text-sm space-y-3">
                <div><span className="font-medium">Extraction:</span> {ex?.resume_extraction?.method} ({ex?.resume_extraction?.chars_extracted || 0} chars) {ex?.resume_extraction?.warning && <span className="text-amber-700">— {ex.resume_extraction.warning}</span>}</div>
                <div><div className="font-medium mb-1">Skills</div><div className="flex flex-wrap gap-1">{(ex?.skills||[]).slice(0,30).map(s=><Badge key={s} tone="blue">{s}</Badge>)}{(!ex?.skills?.length)&&<span className="text-slate-500">No skills detected.</span>}</div></div>
                <div><div className="font-medium mb-1">Education</div><ul className="list-disc pl-5 text-slate-700">{(ex?.education||[]).slice(0,5).map((s,i)=><li key={i}>{s}</li>)}{(!ex?.education?.length)&&<li className="list-none text-slate-500">None detected.</li>}</ul></div>
                <div><div className="font-medium mb-1">Projects / experience signals</div><ul className="list-disc pl-5 text-slate-700">{(ex?.projects||[]).slice(0,4).map((s,i)=><li key={i}>{s}</li>)}{(!ex?.projects?.length)&&<li className="list-none text-slate-500">No explicit project section detected.</li>}</ul></div>
              </div>
            </Section>

            <Section title="Matching & evidence">
              <div className="space-y-2 text-sm">
                {(m?.details||[]).map((d,i)=> (
                  <div key={i} className="border border-slate-200 rounded-lg p-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium">{d.requirement}</span>
                      <Badge tone={d.status==="matched"?"green":d.status==="partial"?"amber":"red"}>{d.status} ({Math.round((d.score||0)*100)}%)</Badge>
                    </div>
                    <div className="text-slate-600 mt-1">{d.evidence}</div>
                  </div>
                ))}
                <div className="pt-2 border-t border-slate-200">
                  <div className="font-medium">GitHub</div>
                  <div className="text-slate-700">{result?.evidence?.github?.summary || "No GitHub evidence."}</div>
                  {!!result?.evidence?.github?.languages && Object.keys(result.evidence.github.languages).length>0 && (
                    <div className="flex flex-wrap gap-1 mt-1">{Object.entries(result.evidence.github.languages).map(([k,v])=><Badge key={k}>{k}: {v}</Badge>)}</div>
                  )}
                </div>
                <div className="pt-2 border-t border-slate-200">
                  <div className="font-medium">LinkedIn / profile</div>
                  <div className="text-slate-700">{result?.evidence?.linkedin?.summary}</div>
                  {(result?.evidence?.linkedin?.notes||[]).map((n,i)=><div key={i} className="text-amber-700 text-xs mt-1">{n}</div>)}
                </div>
                <div className="pt-2 border-t border-slate-200">
                  <div className="font-medium">Portfolio (resume option)</div>
                  <div className="text-slate-700 break-all">{result?.candidate?.portfolio_url || "Not provided"}</div>
                  {(ex?.portfolio_links||[]).length > 0 && <div className="text-xs text-slate-500 mt-1">Also found in CV: {(ex.portfolio_links||[]).join(", ")}</div>}
                </div>
                <div className="pt-2 border-t border-slate-200">
                  <div className="font-medium">Identity verification</div>
                  <div className={result?.identity?.verified ? "text-emerald-700" : "text-rose-700"}>{result?.identity?.summary}</div>
                  {(result?.identity?.warnings||[]).map((w,i)=><div key={i} className="text-amber-700 text-xs mt-1">Note: {w}</div>)}
                </div>
              </div>
            </Section>
          </div>
        )}

        {result && (
          <div className="mt-6">
            <Section title="Step-by-step identity check (CV → GitHub → LinkedIn)" right={<div className="flex flex-wrap gap-2 justify-end"><Badge tone={result.identity?.verified ? "green" : "red"}>{result.identity?.verified ? "Matched" : "Mismatch"}</Badge><Badge tone={prepUnlocked ? "green" : "amber"}>{result.identity?.verification_score ?? 0}% verified · need {result.identity?.required_score ?? 80}%</Badge></div>}>
              <p className="text-sm text-slate-600 mb-4">Each source is checked in order. Contradictions block the interview; missing corroboration lowers the verification score.</p>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {identityGroups.map((group) => {
                  const passed = group.checks.filter((c) => c.passed).length;
                  return (
                    <div key={group.name} className="border border-slate-200 rounded-xl p-3">
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium">{group.name}</span>
                        <Badge tone={passed === group.checks.length ? "green" : "amber"}>{passed}/{group.checks.length}</Badge>
                      </div>
                      <ul className="space-y-2">
                        {group.checks.map((check, i) => (
                          <li key={i} className="text-xs leading-relaxed">
                            <span className={check.passed ? "text-emerald-700" : check.blocking ? "text-rose-700" : "text-amber-700"}>
                              {check.passed ? "✓" : check.blocking ? "✕" : "!"} {check.signal}
                            </span>
                            <div className="text-slate-600 mt-0.5">{check.detail}</div>
                          </li>
                        ))}
                      </ul>
                    </div>
                  );
                })}
              </div>
              {(result?.identity?.warnings || []).length > 0 && (
                <div className="mt-4 rounded-lg bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-900">
                  <strong>Not fully corroborated:</strong> {(result.identity.warnings || []).join(" ")}
                </div>
              )}
            </Section>
          </div>
        )}

        {interviewMeta.started && (
          <div className="mt-6">
            <Section title="4. AI interview (live chat)" right={<div className="flex items-center gap-2"><Badge tone={interviewMeta.passed === true ? "green" : interviewMeta.passed === false ? "red" : "blue"}>{interviewMeta.done ? (interviewMeta.passed ? "Passed" : "Not passed") : "In progress"}</Badge><Badge tone={timeLeftMs <= 5000 && !interviewMeta.done ? "red" : "slate"}>{interviewMeta.done ? "Time up" : `${(timeLeftMs / 1000).toFixed(1)}s left`}</Badge><Badge tone="slate">Score: {interviewMeta.score ?? "-"} / 10</Badge></div>}>
              <p className="text-sm text-slate-600 mb-3">One question at a time. You have <span className="font-semibold">{interviewMeta.timeLimitSeconds}s</span> to answer each question; the answer auto-submits with a zero score when time expires. Minimum score to pass: <span className="font-semibold">8/10</span>.</p>
              <div className="border border-slate-200 rounded-xl bg-slate-50 p-3 h-80 overflow-y-auto space-y-3">
                {chat.map((m, i) => (
                  <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                    <div className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm ${m.role === "user" ? "bg-blue-600 text-white" : "bg-white border border-slate-200 text-slate-800"}`}>
                      <div className="text-[11px] opacity-70 mb-1">{m.role === "user" ? "You" : "AI interviewer"}</div>
                      <div className="whitespace-pre-wrap">{m.content}</div>
                      {m.role === "user" && m.score != null && <div className={`text-[11px] mt-1 ${m.role === "user" ? "text-blue-100" : "text-slate-500"}`}>Answer score: {m.score}/10 {m.evaluation ? `— ${m.evaluation}` : ""}</div>}
                    </div>
                  </div>
                ))}
                {chatLoading && <div className="text-sm text-slate-500">AI is thinking...</div>}
              </div>
              {!interviewMeta.done && (
                <div className="mt-3">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className={timeLeftMs <= 5000 ? "font-medium text-rose-700" : "text-slate-600"}>
                      {timeLeftMs <= 5000 ? "Hurry up — time is almost over" : `Answer within ${interviewMeta.timeLimitSeconds} seconds`}
                    </span>
                    <span className={timeLeftMs <= 5000 ? "font-semibold text-rose-700" : "text-slate-600"}>{(timeLeftMs / 1000).toFixed(1)}s</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className={`h-full ${timeLeftMs <= 5000 ? "bg-rose-500" : "bg-blue-600"}`} style={{ width: `${Math.min(100, (timeLeftMs / ANSWER_TIME_LIMIT_MS) * 100)}%` }} />
                  </div>
                </div>
              )}
              {!interviewMeta.done ? (
                <div className="mt-3 flex gap-2">
                  <textarea value={chatInput} onChange={e=>setChatInput(e.target.value)} rows={3} disabled={chatLoading || timeLeftMs === 0} className="flex-1 border border-slate-300 rounded-lg px-3 py-2 text-sm disabled:bg-slate-100" placeholder={timeLeftMs === 0 ? "Time expired — moving on..." : "Type your answer here..."} />
                  <button onClick={handleSendAnswer} disabled={chatLoading || timeLeftMs === 0 || !chatInput.trim()} className="self-end px-4 py-2 rounded-lg bg-blue-700 hover:bg-blue-800 text-white text-sm font-medium disabled:opacity-60">Send</button>
                </div>
              ) : (
                <div className={`mt-3 p-3 rounded-lg border text-sm ${interviewMeta.passed ? "bg-emerald-50 border-emerald-200 text-emerald-800" : "bg-rose-50 border-rose-200 text-rose-800"}`}>
                  <strong>Final result:</strong> {interviewMeta.score}/10. {interviewMeta.passed ? "Passed ✅ (minimum 8/10 met)." : "Not passed ❌ (needs at least 8/10)."}
                </div>
              )}
            </Section>
          </div>
        )}

        <div className="mt-6">
          <Section title="Recruiter dashboard / candidate list">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-3">Candidate</th><th className="py-2 pr-3">Identity</th><th className="py-2 pr-3">Score</th><th className="py-2 pr-3">Recommendation</th><th className="py-2 pr-3">Status</th><th className="py-2">Summary</th>
                  </tr>
                </thead>
                <tbody>
                  {candidates.length===0 && <tr><td colSpan="6" className="py-4 text-slate-500">No candidates screened yet.</td></tr>}
                  {candidates.map(c => (
                    <tr key={c.id} className="border-b border-slate-100 align-top">
                      <td className="py-2 pr-3"><div className="font-medium">{c.name}</div><div className="text-xs text-slate-500">{c.email}</div>{c.portfolio_url && <div className="text-xs text-slate-400 break-all">{c.portfolio_url}</div>}</td>
                      <td className="py-2 pr-3"><Badge tone={c.identity_verified ? "green" : "red"}>{c.identity_verified ? "Verified" : "Not verified"}</Badge><div className="text-xs text-slate-500 mt-1">{c.identity_score ?? 0}% · {c.eligibility?.eligible ? "prep unlocked" : "prep locked"}</div></td>
                      <td className="py-2 pr-3"><div>{Math.round(c.assessment?.overall_score||0)}%</div></td>
                      <td className="py-2 pr-3">{c.assessment?.recommendation || "—"}</td>
                      <td className="py-2 pr-3"><Badge>{c.status}</Badge></td>
                      <td className="py-2 text-slate-600">{(c.assessment?.summary||"").slice(0,140)}{(c.assessment?.summary||"").length>140?"…":""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>
        </div>

        <p className="text-xs text-slate-500 mt-6">Prototype decision-support tool. It extracts and compares documented evidence (resume, GitHub, user-provided profile). It does not make final hiring decisions.</p>
      </div>
    </div>
  );
}
