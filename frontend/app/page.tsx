"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";

type Finding = { category: string; title: string; evidence: string; recommendation: string; priority: string; confidence: number };
type DeterministicFinding = { rule_id: string; title: string; severity: string; evidence: string; affected_url: string; recommendation: string };
type AuditResult = {
  audit_id: string;
  website_url: string;
  page_title: string | null;
  page_description: string | null;
  pages_analysed: number;
  model: string;
  prompt_version: string;
  deterministic_findings: DeterministicFinding[];
  report: { executive_summary: string; strengths: string[]; findings: Finding[]; next_steps: string[]; limitations: string[] };
};
type WorkflowTask = { id: string; title: string; status: string; output: { evidence?: string; recommendation?: string }; output_version: number };

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function Home() {
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [industry, setIndustry] = useState("");
  const [growthGoal, setGrowthGoal] = useState("Generate more qualified inbound leads");
  const [result, setResult] = useState<AuditResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [workspaceName, setWorkspaceName] = useState("");
  const [workspaceId, setWorkspaceId] = useState("");
  const [businessId, setBusinessId] = useState("");
  const [workflowTasks, setWorkflowTasks] = useState<WorkflowTask[]>([]);
  const [workflowMessage, setWorkflowMessage] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [authMessage, setAuthMessage] = useState("");

  useEffect(() => { setAccessToken(window.localStorage.getItem("growthpilot-access-token") ?? ""); }, []);

  async function apiRequest<T>(path: string, method = "GET", body?: object): Promise<T> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
    const response = await fetch(`${apiUrl}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail ?? "The request could not be completed.");
    return data as T;
  }

  async function authenticate(endpoint: "register" | "token") {
    try {
      const response = await fetch(`${apiUrl}/api/v1/auth/${endpoint}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
      const data = await response.json() as { access_token?: string; detail?: string };
      if (!response.ok || !data.access_token) throw new Error(data.detail ?? "Authentication failed.");
      window.localStorage.setItem("growthpilot-access-token", data.access_token);
      setAccessToken(data.access_token); setAuthMessage(endpoint === "register" ? "Account created and signed in." : "Signed in.");
    } catch (err) { setAuthMessage(err instanceof Error ? err.message : "Authentication failed."); }
  }

  function signOut() { window.localStorage.removeItem("growthpilot-access-token"); setAccessToken(""); setWorkspaceId(""); setBusinessId(""); setWorkflowTasks([]); setAuthMessage("Signed out."); }

  async function createWorkspace() {
    try {
      const workspace = await apiRequest<{ id: string }>("/api/v1/workspaces", "POST", { name: workspaceName });
      setWorkspaceId(workspace.id); setWorkflowMessage("Workspace created. Register the business to use the persisted audit workflow.");
    } catch (err) { setWorkflowMessage(err instanceof Error ? err.message : "Could not create workspace."); }
  }

  async function registerBusiness() {
    try {
      const business = await apiRequest<{ id: string }>("/api/v1/businesses", "POST", { workspace_id: workspaceId, name: businessName, website_url: websiteUrl, industry, growth_goal: growthGoal });
      setBusinessId(business.id); setWorkflowMessage("Business registered. You can now start a persisted audit.");
    } catch (err) { setWorkflowMessage(err instanceof Error ? err.message : "Could not register business."); }
  }

  async function startPersistedAudit() {
    try {
      const audit = await apiRequest<{ audit_id: string; status: string }>(`/api/v1/businesses/${businessId}/audits`, "POST");
      const tasks = await apiRequest<WorkflowTask[]>(`/api/v1/businesses/${businessId}/tasks`);
      setWorkflowTasks(tasks); setWorkflowMessage(`Persisted audit ${audit.status}. ${tasks.length} review tasks created.`);
    } catch (err) { setWorkflowMessage(err instanceof Error ? err.message : "Could not run persisted audit."); }
  }

  async function taskAction(taskId: string, action: "approve" | "reject" | "revise" | "execute") {
    try {
      const body = action === "execute" ? { action: "save_draft", idempotency_key: crypto.randomUUID() } : { note: "Reviewed in the GrowthPilot dashboard." };
      await apiRequest(`/api/v1/tasks/${taskId}/${action}`, "POST", body);
      if (businessId) setWorkflowTasks(await apiRequest<WorkflowTask[]>(`/api/v1/businesses/${businessId}/tasks`));
      setWorkflowMessage(`Task ${action} request completed.`);
    } catch (err) { setWorkflowMessage(err instanceof Error ? err.message : "Task action failed."); }
  }

  async function submitAudit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true); setError(""); setResult(null);
    try {
      const response = await fetch(`${apiUrl}/api/v1/audits`, {
        method: "POST", headers: { "Content-Type": "application/json", ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) },
        body: JSON.stringify({ website_url: websiteUrl, business_name: businessName, industry, growth_goal: growthGoal }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? "Audit could not be completed.");
      setResult(data as AuditResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error. Check that the API is running.");
    } finally { setLoading(false); }
  }

  return <main className="shell">
    <header className="topbar"><div className="brand">✳ GrowthPilot AI</div><div className="pill">EARLY ACCESS · WEBSITE INTELLIGENCE</div></header>
    <section className="panel auth-panel"><div className="eyebrow">Secure workspace access</div><div className="actions"><input aria-label="Email address" type="email" placeholder="you@company.com" value={email} onChange={event => setEmail(event.target.value)} /><input aria-label="Password" type="password" placeholder="Password (12+ characters)" value={password} onChange={event => setPassword(event.target.value)} />{accessToken ? <button type="button" onClick={signOut}>Sign out</button> : <><button type="button" onClick={() => authenticate("register")} disabled={!email || password.length < 12}>Create account</button><button type="button" onClick={() => authenticate("token")} disabled={!email || !password}>Sign in</button></>}</div>{authMessage && <p className="note">{authMessage}</p>}</section>
    <section className="hero"><div className="eyebrow">AI growth operations</div><h1>Find the growth gaps hiding in your website.</h1><p className="sub">GrowthPilot analyses your website, turns observable issues into prioritised recommendations and gives your team a clear next move.</p></section>
    <section className="panel">
      <form onSubmit={submitAudit}>
        <div className="formgrid">
          <div className="field full"><label htmlFor="url">Business website URL</label><input id="url" type="url" placeholder="https://yourbusiness.com" value={websiteUrl} onChange={e=>setWebsiteUrl(e.target.value)} required /></div>
          <div className="field"><label htmlFor="business">Business name</label><input id="business" placeholder="Acme Studio" value={businessName} onChange={e=>setBusinessName(e.target.value)} required minLength={2}/></div>
          <div className="field"><label htmlFor="industry">Industry</label><input id="industry" placeholder="B2B SaaS, healthcare, retail..." value={industry} onChange={e=>setIndustry(e.target.value)} required minLength={2}/></div>
          <div className="field full"><label htmlFor="goal">Primary growth objective</label><input id="goal" value={growthGoal} onChange={e=>setGrowthGoal(e.target.value)} required minLength={5}/></div>
        </div>
        <div className="actions"><button disabled={loading || !accessToken}>{loading ? "Analysing website..." : "Run AI website audit →"}</button><span className="note">{accessToken ? "Analyses the submitted homepage only in this milestone." : "Sign in to run an audit."}</span></div>
        {error && <p className="error">{error}</p>}
      </form>
    </section>
    <section className="panel workflow">
      <div className="eyebrow">Persistent workflow</div><h2>Turn verified findings into controlled work</h2>
      <p className="note">Create a workspace, register the form details above, then run an audit that persists findings and review tasks. Actions are internal only.</p>
      <div className="actions"><input aria-label="Workspace name" placeholder="Workspace name" value={workspaceName} onChange={event => setWorkspaceName(event.target.value)} /><button type="button" onClick={createWorkspace} disabled={!workspaceName}>Create workspace</button></div>
      {workspaceId && <div className="actions"><span className="note">Workspace ready</span><button type="button" onClick={registerBusiness} disabled={!websiteUrl || !businessName || !industry}>Register business</button>{businessId && <button type="button" onClick={startPersistedAudit}>Run persisted audit</button>}</div>}
      {workflowMessage && <p className="note">{workflowMessage}</p>}
      {workflowTasks.map(task => <article className="finding" key={task.id}><div className="priority">{task.status} · output v{task.output_version}</div><h3>{task.title}</h3><p><b>Evidence:</b> {task.output.evidence ?? "No evidence retained."}</p><p><b>Proposed work:</b> {task.output.recommendation ?? "No proposal retained."}</p><div className="task-actions">{task.status === "pending_review" && <><button type="button" onClick={() => taskAction(task.id, "approve")}>Approve</button><button type="button" onClick={() => taskAction(task.id, "reject")}>Reject</button><button type="button" onClick={() => taskAction(task.id, "revise")}>Request revision</button></>}{task.status === "approved" && <button type="button" onClick={() => taskAction(task.id, "execute")}>Save internal draft</button>}</div></article>)}
    </section>
    {result && <section className="panel report">
      <div className="eyebrow">AI audit complete · {result.model}</div><h2>{result.page_title || result.website_url}</h2><p className="sub">{result.report.executive_summary}</p><p className="note">Audit reference: {result.audit_id}</p>
      <div className="cards"><div className="metric"><strong>{result.pages_analysed}</strong><span>Pages analysed</span></div><div className="metric"><strong>{result.report.findings.length}</strong><span>AI findings</span></div><div className="metric"><strong>{result.deterministic_findings.length}</strong><span>Verified checks</span></div></div>
      <h2>Verified page checks</h2>
      {result.deterministic_findings.length === 0 ? <p className="note">No configured deterministic issues were observed on this page.</p> : result.deterministic_findings.map((item) => <article className="finding" key={item.rule_id}><div className="priority">{item.severity} · verified observation</div><h3>{item.title}</h3><p><b>Evidence:</b> {item.evidence}</p><p><b>Suggested review:</b> {item.recommendation}</p></article>)}
      <h2>Prioritised findings</h2>
      {result.report.findings.map((item,index)=><article className="finding" key={`${item.title}-${index}`}><div className="priority">{item.priority} priority · {item.category} · {Math.round(item.confidence*100)}% confidence</div><h3>{item.title}</h3><p><b>Evidence:</b> {item.evidence}</p><p><b>Recommendation:</b> {item.recommendation}</p></article>)}
      <h3>Recommended next steps</h3><ul>{result.report.next_steps.map((step,index)=><li key={index}>{step}</li>)}</ul>
      <p className="note">Prompt version: {result.prompt_version} · Limitations: {result.report.limitations.join(" · ")}</p>
    </section>}
  </main>;
}
