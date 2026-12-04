# GrowthPilot AI case study

GrowthPilot turns a bounded public-site audit into evidence-backed marketing work while retaining human control. The initial user is a founder or marketing manager at a B2B business who needs a trustworthy view of observable website gaps.

The product deliberately distinguishes facts (page metadata, headings, canonical links and image-alt coverage) from hypotheses. A Gemini analysis cannot claim traffic, rankings, conversion results, competitor metrics, or access to unavailable systems. Every task has a state machine, an output version, and a recorded approval version. Revisions invalidate approvals.

The evaluation baseline is versioned under `backend/app/evaluations/dataset.json`. It covers missing-page signals and prompt-injection text as untrusted evidence. Product analytics are calculated from persisted audit and task records and return both a definition and sample size.

The demo workflow is: create workspace; register business; start audit; inspect findings and evidence; approve a task; execute `save_draft`; inspect the execution result and analytics overview. Use only local test sites or a website you have permission to audit.
