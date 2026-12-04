# GrowthPilot AI — initial product scope

## User problem
Small businesses and lean marketing teams often lack a fast, evidence-led way to identify website growth issues and convert them into prioritised actions.

## Initial persona
Founder or marketing generalist at a small B2B business.

## First milestone user story
As a business owner, I can submit my public website, industry and growth objective and receive an evidence-backed homepage audit with prioritised recommendations.

## Acceptance criteria
- Reject invalid, non-HTTP(S), local and private-network URLs.
- Fetch one HTML homepage without following redirects.
- Extract title, meta description, H1/H2/H3, links, image alt coverage and visible text.
- Generate a schema-validated Gemini report.
- Each finding includes category, evidence, recommendation, priority and confidence.
- Report states that only one page was analysed and identifies unavailable evidence.
- Display the result in the web dashboard.
- Keep Gemini credentials server-side.

## Explicit non-goals for milestone 1
No automatic website changes, no search ranking claims, no competitor intelligence without external data, no traffic analytics without an analytics integration, no multi-page crawl, no autonomous execution.

## Next milestones
1. Persistence: organisations, websites, audits, findings and audit runs.
2. Agent orchestration: specialist agents, task state machine and tool registry.
3. Human approval: approval queue and audited execution.
4. Evaluation: golden dataset, rubric scoring, regression suite and cost/latency tracking.
5. Analytics: funnel, adoption, execution success and retention metrics.
