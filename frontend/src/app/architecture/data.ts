export type FlowFilter = "all" | "web" | "live" | "adapter" | "report";

export type SystemNodeId =
  | "candidate"
  | "recruiter"
  | "caddy"
  | "nextjs"
  | "fastapi"
  | "postgres"
  | "redis"
  | "celery"
  | "gnani_stt"
  | "gnani_tts"
  | "llm_pool";

export interface SystemNodeInfo {
  id: SystemNodeId;
  name: string;
  group: "Client" | "Edge" | "Compute" | "Data" | "External";
  role: string;
  files: string[];
  limits: string;
  failure: string;
}

export const TOC_ITEMS = [
  { id: "map", label: "System map" },
  { id: "turn", label: "Anatomy of a turn" },
  { id: "state", label: "State machine" },
  { id: "adk", label: "ADK agent tree" },
  { id: "router", label: "Turn routing" },
  { id: "evaluation", label: "Evaluation & fairness" },
  { id: "decisions", label: "Design decisions" },
  { id: "resilience", label: "Disruptions & scale" },
  { id: "stack", label: "Tech stack" },
] as const;

export const THESIS_FACTS = [
  { value: "16 kHz · 32 ms", label: "Live PCM audio frames" },
  { value: "≤ 1 call", label: "LLM calls per live turn" },
  { value: "4.0 s", label: "Agent reply ceiling" },
  { value: "Quote-verified", label: "Post-call rubric checks" },
] as const;

export const SYSTEM_NODES: Record<SystemNodeId, SystemNodeInfo> = {
  candidate: {
    id: "candidate",
    name: "Candidate browser",
    group: "Client",
    role: "Captures 16 kHz mono PCM frames in an AudioWorklet after explicit AI & audio consent, plays streamed reply PCM, and ducks audio on speech.",
    files: ["frontend/src/lib/interviewCall.ts", "frontend/src/components/interview/InterviewFlow.tsx"],
    limits: "32 ms (1024 B) frames; browser ducks playback within ~0.2 s when candidate speaks.",
    failure: "If the tab refreshes or drops, a fresh WebSocket reconnects and resumes from the last checkpointed turn.",
  },
  recruiter: {
    id: "recruiter",
    name: "Recruiter browser",
    group: "Client",
    role: "Creates roles with criteria, shares invite links, inspects quote-verified evidence with per-turn traces, and records Advance/Reject decisions.",
    files: ["frontend/src/components/review/RubricList.tsx", "frontend/src/components/review/Responsiveness.tsx"],
    limits: "Authenticated via HTTP-only session cookie; zero automated hire scores are shown.",
    failure: "Pending reports poll cleanly while Celery retries; partial or failed states stay explicit.",
  },
  caddy: {
    id: "caddy",
    name: "Caddy reverse proxy",
    group: "Edge",
    role: "Terminates TLS with automatic HTTPS, forwards page routes to Next.js, and proxies /api and WebSocket /ws traffic to FastAPI.",
    files: ["compose.yaml", "Caddyfile"],
    limits: "Single VM entry point; handles HTTP upgrades for long-lived voice sockets.",
    failure: "Redeploys briefly close open WebSockets; clients reconnect and claim ownership via connection_id.",
  },
  nextjs: {
    id: "nextjs",
    name: "Next.js 16 frontend",
    group: "Compute",
    role: "App Router serves the landing page, public candidate interview flow, recruiter workspace, evidence review views, and this architecture page.",
    files: ["frontend/src/app/", "frontend/src/app/globals.css"],
    limits: "React 19 + TypeScript + CSS Modules; zero external charting or diagram libraries.",
    failure: "Stateless frontend container; restart does not affect in-flight interview state stored in Postgres.",
  },
  fastapi: {
    id: "fastapi",
    name: "FastAPI + ADK orchestrator",
    group: "Compute",
    role: "Owns WebSocket voice sessions, adaptive turn-taking, deterministic InterviewerAgent routing, engine.py state transitions, and background QuestionAdapter tasks.",
    files: ["backend/app/voice/session.py", "backend/app/interview/agent.py", "backend/app/interview/engine.py"],
    limits: "≤ 1 LLM call per live turn; 4.0 s live timeout; 0.4 s neutral filler; 0.6 s barge-in cancel.",
    failure: "Every turn checkpoints to Postgres before moving on; connection_id fencing prevents stale sockets from writing.",
  },
  postgres: {
    id: "postgres",
    name: "PostgreSQL",
    group: "Data",
    role: "System of record for roles, JSONB turn checkpoints, candidate transcripts, TurnTrace metrics, verified rubric findings, and recruiter decisions.",
    files: ["backend/app/db/pool.py", "backend/app/interview/review.py"],
    limits: "asyncpg pool (min_size=1, max_size=10) on the current single-VM setup.",
    failure: "Checkpoints survive restarts and redeploys; mid-drop untranscribed audio may be lost.",
  },
  redis: {
    id: "redis",
    name: "Redis",
    group: "Data",
    role: "Backs recruiter session tokens, sign-in rate limits, resume text caching, and the Celery broker queue for post-call report jobs.",
    files: ["backend/app/config.py"],
    limits: "12 h session TTL; 8 login attempts per 15 min window.",
    failure: "Report rows remain pending in Postgres so the dispatcher can re-enqueue them after recovery.",
  },
  celery: {
    id: "celery",
    name: "Celery report worker",
    group: "Compute",
    role: "Consumes completed interview IDs off the live audio path, runs common-role rubric scoring, verifies verbatim quotes, and second-reads skipped points.",
    files: ["backend/app/interview/analysis.py"],
    limits: "Up to 3 retry attempts; SKIP LOCKED row leases prevent duplicate evaluation.",
    failure: "Retries automatically on transient LLM errors without ever blocking live interviews.",
  },
  gnani_stt: {
    id: "gnani_stt",
    name: "Gnani streaming STT",
    group: "External",
    role: "Transcribes live 16 kHz PCM into Hindi–English mixed text segments with low-latency silence detection.",
    files: ["backend/app/voice/stt.py", "backend/app/voice/turn_taking.py"],
    limits: "prisma-v3.0 · indic-auto · 250 ms silence close · renews socket at 13 min (before 15 min cap).",
    failure: "Proactive renewal runs right after a transcript segment so calls up to 60 min continue cleanly.",
  },
  gnani_tts: {
    id: "gnani_tts",
    name: "Gnani streaming TTS",
    group: "External",
    role: "Streams synthesized Indian-English PCM audio back to the browser faster than real time; fixed lines reuse prepared audio clips.",
    files: ["backend/app/voice/session.py", "backend/app/config.py"],
    limits: "timbre-v3.0 · Sunaina · en-IN · 24 kHz PCM · slow speed for clear comprehension.",
    failure: "Barge-in cancels outbound audio after 0.6 s of candidate speech or real recognized words.",
  },
  llm_pool: {
    id: "llm_pool",
    name: "Groq & Gemini key ring",
    group: "External",
    role: "Serves live phase agents, background QuestionAdapter (Q2+), and post-call evaluation via per-model circular round-robin API key rotation.",
    files: ["backend/app/interview/keys.py", "backend/app/interview/adapter.py"],
    limits: "Live: Qwen 3.8 27B → gpt-oss 120B/20B → Gemini 3.1 Flash-Lite. Adapter/Reports: Gemini → Groq. Cooldown: 60 s (429) / 600 s (401/403).",
    failure: "TURN_INVALID or timeouts immediately advance to backup models; safe_fallback fires only if all fail.",
  },
};

export interface LatencySegment {
  label: string;
  timing: string;
  detail: string;
  flex: number;
  kind: "serial" | "overlap" | "guard";
}

export const LATENCY_STAGES: LatencySegment[] = [
  {
    label: "STT silence close",
    timing: "250 ms",
    detail: "Closes segment ~200 ms earlier than 500 ms default; turn_taking.py joins split phrases.",
    flex: 1,
    kind: "serial",
  },
  {
    label: "Adaptive turn wait + speculative draft",
    timing: "0.8 – 3.5 s (overlapped)",
    detail: "0.8 s finished · 2.0 s long answer · 2.5 s fragment · 3.5 s trailing connector. Draft runs concurrently.",
    flex: 3.4,
    kind: "overlap",
  },
  {
    label: "ADK phase agent",
    timing: "~0.84 s median",
    detail: "At 0.4 s without a decision a neutral filler plays. Hard ceiling is 4.0 s across backup models.",
    flex: 1.9,
    kind: "serial",
  },
  {
    label: "TTS first chunk / barge-in",
    timing: "streamed",
    detail: "Fixed phrases reuse cached audio; candidate speech ducks at ~0.2 s and cancels at 0.6 s.",
    flex: 1.2,
    kind: "guard",
  },
];

export interface EngineLimit {
  name: string;
  value: string;
  detail: string;
}

export const ENGINE_LIMITS: EngineLimit[] = [
  {
    name: "Follow-up probes",
    value: "max 2 / question",
    detail: "Usually 1 once later questions need their time share; stops after 2 dry answers or < 30 s left.",
  },
  {
    name: "Hints (explain)",
    value: "max 1 / question",
    detail: "Timeouts fall back to REPEAT and never spend a candidate's hint quota.",
  },
  {
    name: "Reframes",
    value: "max 1 / question",
    detail: "Translates the domain analogy once while keeping the core rubric text untouched.",
  },
  {
    name: "Repeats",
    value: "1 plain, 2nd + skip, 3rd next",
    detail: "MAX_REPEATS_PER_QUESTION = 1 adds a skip offer on the second request; third advances cleanly.",
  },
  {
    name: "Time gates",
    value: "≥ 45 s · ≥ 90 s · ≥ 60 s",
    detail: "New core question needs 45 s, exploration needs 90 s, wrap-up needs 60 s remaining.",
  },
  {
    name: "Explore & restarts",
    value: "≤ 3 topics · 1 restart",
    detail: "Stops exploration after 2 empty topics (≤ 3 probes/topic). Restart never resets the call clock.",
  },
];

export type RouterCategory = "all" | "rules" | "clarity" | "core";

export interface RouterRow {
  category: Exclude<RouterCategory, "all">;
  said: string;
  route: string;
  tone: "live" | "warn" | "neutral";
  target: string;
  outcome: string;
}

export const ROUTER_ROWS: RouterRow[] = [
  {
    category: "rules",
    said: "“Yes, I can hear you clearly.” arriving late",
    route: "late_hearing · 0 ms",
    tone: "neutral",
    target: "Action.REPEAT",
    outcome: "Skips the LLM and re-asks the introduction with varied phrasing instead of jumping into Q1.",
  },
  {
    category: "rules",
    said: "“Can you start the interview again?”",
    route: "restart · 0 ms",
    tone: "neutral",
    target: "Action.RESTART",
    outcome: "Resets the mic check once early in the call while keeping the original interview clock running.",
  },
  {
    category: "clarity",
    said: "“अगला। Can you repeat this question? I didn’t get it.”",
    route: "clarify",
    tone: "warn",
    target: "explain_reframe",
    outcome: "Clarity always beats skip wording like “अगला” (next). Rephrases instead of skipping or ending.",
  },
  {
    category: "clarity",
    said: "“Can you explain it slightly?” / “guide me out”",
    route: "help",
    tone: "warn",
    target: "explain_reframe",
    outcome: "Gives 1 plain-English hint; a second request moves on. Model timeout falls back to REPEAT (no hint spent).",
  },
  {
    category: "clarity",
    said: "“I have never built a URL shortener.”",
    route: "domain_mismatch",
    tone: "warn",
    target: "explain_reframe",
    outcome: "Reframes the same underlying concept once in a familiar setting; core rubric criteria stay intact.",
  },
  {
    category: "core",
    said: "“Hello.” at mic check",
    route: "greeting",
    tone: "live",
    target: "warmup",
    outcome: "Confirms audio naturally and asks the introduction rather than saying “take your time.”",
  },
  {
    category: "core",
    said: "“Let me explain the flow. First the token…”",
    route: "answer",
    tone: "live",
    target: "core",
    outcome: "Never hijacked into a hint even though it contains “explain.” Graded as a normal technical answer.",
  },
  {
    category: "core",
    said: "“I work on agentic AI and RAG pipelines.”",
    route: "explore",
    tone: "live",
    target: "explore",
    outcome: "Unscored conversation after role questions (≤ 3 topics; stops early after 2 empty topics).",
  },
  {
    category: "rules",
    said: "Final thoughts after exploration",
    route: "wrap_up",
    tone: "neutral",
    target: "wrap_up",
    outcome: "Accepts corrections to earlier technical answers before closing with no new probes.",
  },
];

export const FAIRNESS_RULES = [
  {
    title: "Explicit consent before audio",
    detail: "Candidates see they are speaking with an AI, how audio is handled, and that a human decides before microphone frames leave the browser.",
  },
  {
    title: "Hidden rubric & comparable core",
    detail: "Expected points are never sent to candidates. Everyone interviewing for a role faces the same core criteria, time budget, and probe caps.",
  },
  {
    title: "Untrusted-data isolation",
    detail: "Candidate speech stays inside <candidate> tags in the user message, never inside the system InstructionProvider, neutralizing prompt injection.",
  },
  {
    title: "Verbatim quote verification",
    detail: "Findings survive only if their quoted span appears word for word in a candidate turn without nearby negation.",
  },
  {
    title: "No penalty for style or silence",
    detail: "Accent, grammar, confidence, and speech speed are not scored. “I don’t know” stays unresolved — never incorrect.",
  },
  {
    title: "Hint & adaptation transparency",
    detail: "Post-hint answers carry (After hint.) and adapted questions show Asked as: next to the original wording on both evaluation and review.",
  },
] as const;

export const TRADEOFFS = [
  {
    question: "Why Gnani STT/TTS + ADK instead of ADK Live / native audio?",
    answer:
      "The assignment requires Gnani speech models, and keeping STT and TTS decoupled lets us run Hindi–English turn-taking rules, deterministic routing, and verbatim quote checks directly on text transcripts.",
  },
  {
    question: "Why ≤ 1 LLM call per turn instead of tool-calling loops?",
    answer:
      "Every extra round-trip adds 1–3 s of dead air on a live voice call. Pure Python rules in engine.py enforce phase transitions, clocks, and caps in under 1 ms while the phase agent handles phrasing and evidence in a single call.",
  },
  {
    question: "Why adapt Q2+ in the background instead of rewriting every turn?",
    answer:
      "Q1 runs right after the intro finishes, so rewriting Q2 onward off the live voice path adds zero latency. An anti-leak validator rejects any adapted question that introduces rubric terms not already in the original wording.",
  },
  {
    question: "Why no numeric hire score?",
    answer:
      "A single AI score hides uncertainty and encourages blind automation. Surfacing quote-backed criteria, honest unresolved gaps, and hint/adaptation context lets a human recruiter make an auditable Advance or Reject decision.",
  },
] as const;

export const DISRUPTIONS = [
  {
    event: "Candidate speaks over interviewer",
    response: "Browser ducks volume within ~0.2 s; server cancels reply after 0.6 s of speech or real words.",
    guarantee: "Coughs and backchannels (“hmm”, “haan”) do not interrupt questions.",
  },
  {
    event: "Tab refresh or server redeploy",
    response: "Every turn is checkpointed as JSONB. New socket claims ownership via connection_id.",
    guarantee: "Resumes same question and original clock. Mid-drop untranscribed audio may be lost.",
  },
  {
    event: "Gnani STT 15-min socket cap",
    response: "Renews cleanly at 13 min right after a transcript segment arrives.",
    guarantee: "Interviews up to 60 min continue without manual reconnects.",
  },
  {
    event: "Provider 401 / 403 / 429 limits",
    response: "Per-model circular round-robin spreads traffic evenly across healthy Groq & Gemini keys.",
    guarantee: "60 s (rate limit) / 600 s (auth) cooldown shared across live calls, adapter, and worker.",
  },
  {
    event: "Model emits invalid JSON",
    response: "after_model_callback flags TURN_INVALID so backup models run immediately.",
    guarantee: "safe_fallback fires only after every configured model fails.",
  },
  {
    event: "All models time out on help/repeat",
    response: "Falls back to Action.REPEAT with evaluation_pending=True.",
    guarantee: "Never skips a candidate asking for help and never consumes hint quota on timeout.",
  },
] as const;

export const SCALE_ROWS = [
  {
    layer: "FastAPI voice pods",
    today: "Stateless per turn; Postgres owns checkpoints; connection_id fencing.",
    future: "Horizontal replicas behind a sticky WebSocket load balancer.",
  },
  {
    layer: "PostgreSQL",
    today: "asyncpg pool (max_size=10) storing JSONB turn checkpoints.",
    future: "PgBouncer transaction pooling + read replica for recruiter reviews.",
  },
  {
    layer: "Redis & Celery",
    today: "Queue, sessions, CV cache; single worker using SKIP LOCKED leases.",
    future: "Autoscaled Celery worker pool decoupled from live audio pods.",
  },
  {
    layer: "Speech & LLM providers",
    today: "Circular round-robin key rotation per model + cross-provider fallback.",
    future: "Enterprise Gnani socket quotas & raised Groq/Gemini TPM/RPM limits.",
  },
] as const;

export const STACK_ROWS = [
  { layer: "Frontend", choice: "Next.js 16 · React 19 · TypeScript · CSS Modules", why: "Splits public candidate links, recruiter workspace, and review views with shared design tokens." },
  { layer: "Backend", choice: "Python 3.13 · FastAPI · asyncpg", why: "Native asyncio manages concurrent WebSockets, STT/TTS streams, and fast JSONB checkpoints." },
  { layer: "Agent framework", choice: "Google ADK 2.17.1", why: "Runs InterviewerAgent tree, callbacks, TurnTracePlugin, QuestionAdapter, and post-call evaluator." },
  { layer: "Live LLMs", choice: "Qwen 3.8 27B → gpt-oss 120B/20B → Gemini 3.1 Flash-Lite", why: "Fastest spoken replies (~0.84 s median in replay tests) with circular key rotation and fallback." },
  { layer: "Report & adapter", choice: "Gemini 3.1 Flash-Lite → Groq fallback", why: "Reliable structured output and tool calls completely off the live voice path." },
  { layer: "Speech", choice: "Gnani prisma-v3.0 (indic-auto) · timbre-v3.0 (Sunaina)", why: "Handles Hindi–English code-switching cleanly and streams 24 kHz PCM faster than real time." },
  { layer: "Data & queue", choice: "PostgreSQL · Redis · Celery", why: "Durable JSONB checkpoints and evidence in Postgres; sessions, limits, cache, and queue in Redis." },
  { layer: "Auth & deploy", choice: "Argon2 · HTTP-only cookies · Docker Compose · Caddy", why: "Self-contained single-VM deployment with automatic HTTPS and zero third-party auth lock-in." },
] as const;
