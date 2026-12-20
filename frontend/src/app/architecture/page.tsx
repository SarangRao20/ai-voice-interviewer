import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import { InteractiveSystemMap, SectionNav } from "./ArchitectureClient";
import {
  AdkAgentTreeDiagram,
  EvaluationPipelineDiagram,
  OneTurnSequenceDiagram,
  StateMachineDiagram,
  SystemMapDiagram,
} from "./diagrams";
import s from "./architecture.module.css";

export const metadata = { title: "Architecture · AI Voice Interviewer" };

const KEY_METRICS = [
  { value: "32 ms", label: "16 kHz PCM frames" },
  { value: "250 ms", label: "STT silence close" },
  { value: "≤ 1 call", label: "LLM calls per turn" },
  { value: "4.0 s", label: "Live agent budget" },
  { value: "13 min", label: "STT socket renewal" },
  { value: "≤ 3 tries", label: "Report worker retries" },
];

export default function Architecture() {
  return (
    <main className={s.page}>
      <header className={s.nav}>
        <Brand />
        <ThemeToggle />
      </header>

      <section className={s.hero}>
        <h1>System architecture</h1>
        <p className={s.lead}>
          AI Voice Interviewer conducts structured first-round voice interviews through a deterministic
          state machine paired with single-call Google ADK phase agents. After the call, a background
          worker verifies every rubric finding against exact candidate quotes so a human recruiter can
          decide with confidence.
        </p>
        <div className={s.metricsStrip} aria-label="Key system timings and limits">
          {KEY_METRICS.map((m) => (
            <div key={m.label} className={s.metric}>
              <div className={s.metricValue}>{m.value}</div>
              <div className={s.metricLabel}>{m.label}</div>
            </div>
          ))}
        </div>
      </section>

      <SectionNav />

      {/* 1. System map */}
      <section id="sec-map" className={s.section} aria-labelledby="h-map">
        <div className={s.sectionHead}>
          <h2 id="h-map">System map</h2>
          <span className={s.stepNum}>01 · Topology</span>
        </div>
        <InteractiveSystemMap>
          <SystemMapDiagram />
        </InteractiveSystemMap>
      </section>

      {/* 2. One turn end to end */}
      <section id="sec-turn" className={s.section} aria-labelledby="h-turn">
        <div className={s.sectionHead}>
          <h2 id="h-turn">One turn, end to end</h2>
          <span className={s.stepNum}>02 · Live path</span>
        </div>
        <figure className={s.figure}>
          <div className={s.figBar}>
            <span className={s.figTitle}>11 steps from microphone frame to streamed reply</span>
            <span className={s.legend}>1 LLM call max per turn · 4 s budget</span>
          </div>
          <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable one-turn sequence diagram">
            <OneTurnSequenceDiagram />
          </div>
          <figcaption className={s.caption}>
            Notice the speculative draft overlaps the 0.8–3.5 s turn-end wait, and deterministic pre-routing skips the model entirely on clear control requests.
          </figcaption>
        </figure>
      </section>

      {/* 3. Interview state machine */}
      <section id="sec-fsm" className={s.section} aria-labelledby="h-fsm">
        <div className={s.sectionHead}>
          <h2 id="h-fsm">Interview state machine</h2>
          <span className={s.stepNum}>03 · Control plane</span>
        </div>
        <figure className={s.figure}>
          <div className={s.figBar}>
            <span className={s.figTitle}>Phases, transitions and engine limits</span>
            <span className={s.legend}>Owned by pure Python in engine.py</span>
          </div>
          <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable interview state machine diagram">
            <StateMachineDiagram />
          </div>
          <figcaption className={s.caption}>
            Notice the model never controls the clock, question order or probe caps—plain code enforces every boundary and preserves core rubric text.
          </figcaption>
        </figure>
      </section>

      {/* 4. ADK Agent Tree */}
      <section id="sec-adk" className={s.section} aria-labelledby="h-adk">
        <div className={s.sectionHead}>
          <h2 id="h-adk">Google ADK agent tree</h2>
          <span className={s.stepNum}>04 · Orchestration</span>
        </div>
        <p className={s.sectionNote}>
          <code>InterviewerAgent(BaseAgent)</code> runs routing inside <code>_run_async_impl</code>,
          keeps candidate speech strictly in the user message via static <code>InstructionProvider</code>,
          records per-turn metrics via <code>TurnTracePlugin</code>, and uses <code>output_schema=Observation</code>{" "}
          on Gemini while Groq keeps <code>response_format=json_object</code>.
        </p>
        <figure className={s.figure}>
          <div className={s.figBar}>
            <span className={s.figTitle}>Live tree (left) and asynchronous QuestionAdapter (right)</span>
            <span className={s.legend}>google-adk 2.17.1</span>
          </div>
          <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable ADK agent tree diagram">
            <AdkAgentTreeDiagram />
          </div>
          <figcaption className={s.caption}>
            Notice Q1 is spoken immediately after the introduction; QuestionAdapter runs asynchronously on writer models to tailor Q2 onward with zero live latency.
          </figcaption>
        </figure>
      </section>

      {/* 5. Router and phase nodes */}
      <section id="sec-router" className={s.section} aria-labelledby="h-router">
        <div className={s.sectionHead}>
          <h2 id="h-router">Router and phase nodes</h2>
          <span className={s.stepNum}>05 · Turn dispatch</span>
        </div>
        <p className={s.sectionNote}>
          When a turn mixes skip wording with a request to repeat or explain, the clarity request always wins.
        </p>
        <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable router and phase node table">
          <table className={s.table}>
            <thead>
              <tr>
                <th>Candidate says</th>
                <th>Route</th>
                <th>Node / code path</th>
                <th>What happens</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>&ldquo;Hello.&rdquo; at mic check</td>
                <td><span className={`${s.badge} ${s.badgeLive}`}>greeting</span></td>
                <td><code>warmup</code></td>
                <td>Confirms audio and asks the introduction instead of saying &ldquo;take your time.&rdquo;</td>
              </tr>
              <tr>
                <td>&ldquo;Yes, I can hear you clearly.&rdquo; arriving late</td>
                <td><span className={`${s.badge} ${s.badgeNeutral}`}>late_hearing (0 ms)</span></td>
                <td><code>Action.REPEAT</code></td>
                <td>No LLM call. Re-asks the intro with varied wording rather than skipping into Q1.</td>
              </tr>
              <tr>
                <td>&ldquo;Can you start the interview again?&rdquo;</td>
                <td><span className={`${s.badge} ${s.badgeNeutral}`}>restart (0 ms)</span></td>
                <td><code>Action.RESTART</code></td>
                <td>Resets mic check once early in the call; the original interview clock keeps running.</td>
              </tr>
              <tr>
                <td>&ldquo;अगला। Can you repeat this question? I didn&apos;t get it.&rdquo;</td>
                <td><span className={`${s.badge} ${s.badgeWarn}`}>clarify</span></td>
                <td><code>explain_reframe</code></td>
                <td>Clarity beats &ldquo;अगला&rdquo; (next). Simplifies wording instead of skipping or ending.</td>
              </tr>
              <tr>
                <td>&ldquo;Can you explain it slightly?&rdquo; / &ldquo;guide me out&rdquo;</td>
                <td><span className={`${s.badge} ${s.badgeWarn}`}>help</span></td>
                <td><code>explain_reframe</code></td>
                <td>Gives 1 plain-English hint; a 2nd request moves on cleanly. Timeout falls back to <code>REPEAT</code> (no hint spent).</td>
              </tr>
              <tr>
                <td>&ldquo;I have never built a URL shortener.&rdquo;</td>
                <td><span className={`${s.badge} ${s.badgeWarn}`}>domain_mismatch</span></td>
                <td><code>explain_reframe</code></td>
                <td>Reframes the same concept once using the candidate&apos;s background; core rubric text stays intact.</td>
              </tr>
              <tr>
                <td>&ldquo;Let me explain the flow. First the token…&rdquo;</td>
                <td><span className={`${s.badge} ${s.badgeLive}`}>answer (no hijack)</span></td>
                <td><code>core</code></td>
                <td>Graded as a normal answer—never diverted to a hint even though it contains &ldquo;explain.&rdquo;</td>
              </tr>
              <tr>
                <td>&ldquo;I work on agentic AI and RAG pipelines.&rdquo;</td>
                <td><span className={`${s.badge} ${s.badgeLive}`}>explore</span></td>
                <td><code>explore</code></td>
                <td>Unscored conversation after role questions (≤ 3 topics, stops after 2 empty topics).</td>
              </tr>
              <tr>
                <td>Final thoughts after exploration</td>
                <td><span className={`${s.badge} ${s.badgeNeutral}`}>wrap_up</span></td>
                <td><code>wrap_up</code></td>
                <td>Accepts corrections to earlier answers before closing with no new probes.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* 6. Evaluation pipeline */}
      <section id="sec-eval" className={s.section} aria-labelledby="h-eval">
        <div className={s.sectionHead}>
          <h2 id="h-eval">Evaluation pipeline</h2>
          <span className={s.stepNum}>06 · Post-call worker</span>
        </div>
        <figure className={s.figure}>
          <div className={s.figBar}>
            <span className={s.figTitle}>Asynchronous scoring and quote verification</span>
            <span className={s.legend}>Redis → Celery worker → PostgreSQL</span>
          </div>
          <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable evaluation pipeline diagram">
            <EvaluationPipelineDiagram />
          </div>
          <figcaption className={s.caption}>
            Notice resume, stretch and explore answers never alter the common rubric score, and skipped points get a second reading from a different model.
          </figcaption>
        </figure>
        <div className={s.threeCol} style={{ marginTop: "1rem" }}>
          <article className={s.card}>
            <h3>Evidence &amp; summary</h3>
            <p>Shows the evaluator&apos;s summary, rubric point coverage, and verbatim quotes linked straight to the transcript.</p>
          </article>
          <article className={s.card}>
            <h3>Context &amp; traces</h3>
            <p>Displays <code>Asked as:</code> rewrites, hint/reframe/skip flags, unscored strengths quotes, and per-reply node/model/ms traces.</p>
          </article>
          <article className={s.card}>
            <h3>Human decision</h3>
            <p>No numeric hire score is computed. A recruiter records Advance or Reject with a written reason; the system never decides.</p>
          </article>
        </div>
      </section>

      {/* 7. Disruptions & failure modes */}
      <section id="sec-resilience" className={s.section} aria-labelledby="h-resilience">
        <div className={s.sectionHead}>
          <h2 id="h-resilience">Real-world disruptions &amp; recovery</h2>
          <span className={s.stepNum}>07 · Resilience</span>
        </div>
        <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable disruption matrix">
          <table className={s.table}>
            <thead>
              <tr>
                <th>Disruption</th>
                <th>What the system does</th>
                <th>Guarantee / limit</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Candidate speaks over interviewer</td>
                <td>Browser ducks volume within ~0.2 s; server cancels reply at 0.6 s of speech or real words.</td>
                <td>Coughs and backchannels (&ldquo;hmm&rdquo;, &ldquo;haan&rdquo;) do not cut questions short.</td>
              </tr>
              <tr>
                <td>Tab refresh or server redeploy</td>
                <td>Every turn is checkpointed as JSONB. New socket claims ownership via <code>connection_id</code>.</td>
                <td>Resumes same question &amp; original deadline. Untranscribed audio mid-drop can be lost.</td>
              </tr>
              <tr>
                <td>Gnani STT 15-min session cap</td>
                <td>Session renews cleanly at 13 min right after a transcript segment.</td>
                <td>Interviews up to 60 min continue without manual reconnects.</td>
              </tr>
              <tr>
                <td>Provider 401 / 403 / 429 rate limits</td>
                <td>Circular round-robin rotates across all configured Groq &amp; Gemini keys per model (60 s / 600 s cooldown).</td>
                <td>Shared across live calls, report worker and QuestionAdapter.</td>
              </tr>
              <tr>
                <td>Model returns garbage JSON</td>
                <td><code>after_model_callback</code> flags <code>TURN_INVALID</code> so backup models run immediately.</td>
                <td><code>safe_fallback</code> fires only after every configured model fails.</td>
              </tr>
              <tr>
                <td>All models time out on help/repeat</td>
                <td>Falls back to <code>Action.REPEAT</code> with <code>evaluation_pending=True</code>.</td>
                <td>Never skips a candidate asking for help and never spends hint quota on a timeout.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* 8. Fairness and trust */}
      <section id="sec-fairness" className={s.section} aria-labelledby="h-fairness">
        <div className={s.sectionHead}>
          <h2 id="h-fairness">Fairness and trust</h2>
          <span className={s.stepNum}>08 · Guardrails</span>
        </div>
        <ul className={s.list}>
          <li>
            <strong>Explicit consent before audio</strong>
            Candidates see that they are speaking with an AI, how audio is used, and that a person decides before any microphone frames leave the browser.
          </li>
          <li>
            <strong>Hidden rubric &amp; comparable core</strong>
            Expected points are never sent to the candidate. Every candidate for a role faces the same core criteria and time/probe limits.
          </li>
          <li>
            <strong>Untrusted-data wrapping</strong>
            Candidate speech stays inside <code>&lt;candidate&gt;</code> tags in the user message (never the system instruction), so prompt injections have no effect.
          </li>
          <li>
            <strong>Verbatim quote verification</strong>
            Findings survive only when their quote appears word for word in a candidate turn without nearby negation.
          </li>
          <li>
            <strong>No penalty for style or silence</strong>
            Confidence, accent, grammar and speech speed are not scored. &ldquo;I don&apos;t know&rdquo; stays unresolved, never incorrect.
          </li>
          <li>
            <strong>Hint &amp; adaptation transparency</strong>
            Answers after a hint carry <code>(After hint.)</code>, and adapted questions show <code>Asked as:</code> next to the original text for both evaluator and reviewer.
          </li>
        </ul>
      </section>

      {/* 9. Scale to 10,000+ concurrent */}
      <section id="sec-scale" className={s.section} aria-labelledby="h-scale">
        <div className={s.sectionHead}>
          <h2 id="h-scale">Path to 10,000+ concurrent interviews</h2>
          <span className={s.stepNum}>09 · Scale</span>
        </div>
        <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable scale readiness table">
          <table className={s.table}>
            <thead>
              <tr>
                <th>Layer</th>
                <th>Implemented today (1 VM)</th>
                <th>Required at 10,000+ concurrent</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>FastAPI voice pods</td>
                <td>Stateless per turn; Postgres owns checkpoints; <code>connection_id</code> fencing.</td>
                <td>Horizontal replicas behind a sticky WebSocket load balancer.</td>
              </tr>
              <tr>
                <td>PostgreSQL</td>
                <td><code>asyncpg</code> pool (<code>max_size=10</code>) with JSONB turn checkpoints.</td>
                <td>PgBouncer transaction pooling + read replica for recruiter review queries.</td>
              </tr>
              <tr>
                <td>Redis &amp; Celery</td>
                <td>Queue + sessions + CV cache; single report worker with <code>SKIP LOCKED</code> leases.</td>
                <td>Autoscaled Celery worker pool decoupled from live audio pods.</td>
              </tr>
              <tr>
                <td>Speech &amp; LLM providers</td>
                <td>Circular round-robin key rotation per model with cross-provider fallback.</td>
                <td>Enterprise Gnani socket quotas &amp; raised Groq/Gemini TPM/RPM limits.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className={s.callout}>
          <strong>Honest limit:</strong> Current deployment runs on a single VM with Docker Compose and has <strong>not been load tested</strong>. Real concurrency limits are governed by Gnani concurrent-socket quotas and LLM rate limits, not FastAPI routing overhead.
        </p>
      </section>

      {/* 10. Tech stack */}
      <section id="sec-stack" className={s.section} aria-labelledby="h-stack">
        <div className={s.sectionHead}>
          <h2 id="h-stack">Tech stack</h2>
          <span className={s.stepNum}>10 · Choices</span>
        </div>
        <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable tech stack table">
          <table className={s.table}>
            <thead>
              <tr>
                <th>Layer</th>
                <th>Choice</th>
                <th>Why</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Frontend</td>
                <td>Next.js 16, React 19, TypeScript, CSS modules</td>
                <td>App Router splits public candidate links, recruiter pages and review views with shared theme tokens.</td>
              </tr>
              <tr>
                <td>Backend</td>
                <td>Python 3.13, FastAPI, asyncpg</td>
                <td>Native asyncio handles concurrent WebSocket audio streams, STT/TTS sockets and fast Postgres checkpoints.</td>
              </tr>
              <tr>
                <td>Agent framework</td>
                <td>Google ADK 2.17.1</td>
                <td>Runs the live <code>InterviewerAgent</code> tree, callbacks, <code>TurnTracePlugin</code>, background <code>QuestionAdapter</code> and tool-backed evaluator.</td>
              </tr>
              <tr>
                <td>Live LLMs</td>
                <td>Qwen 3.8 27B → gpt-oss 120B/20B (Groq) → Gemini 3.1 Flash-Lite</td>
                <td>Qwen gave the fastest spoken replies (~0.84 s median in replay tests) with circular key rotation and fallback.</td>
              </tr>
              <tr>
                <td>Report &amp; adapter LLMs</td>
                <td>Gemini 3.1 Flash-Lite → Groq fallback</td>
                <td>Handles structured tool calls and schema output cleanly off the live voice path.</td>
              </tr>
              <tr>
                <td>Speech</td>
                <td>Gnani streaming STT (<code>prisma-v3.0</code>, <code>indic-auto</code>) &amp; TTS (<code>timbre-v3.0</code>, <code>Sunaina</code>)</td>
                <td><code>indic-auto</code> handles Hindi–English mixing without dropping segments; TTS streams raw PCM faster than real time.</td>
              </tr>
              <tr>
                <td>Data &amp; queue</td>
                <td>PostgreSQL, Redis, Celery</td>
                <td>Postgres stores durable JSONB checkpoints and evidence; Redis backs sessions, login limits, resume cache and report delivery.</td>
              </tr>
              <tr>
                <td>Auth &amp; deploy</td>
                <td>Argon2, HTTP-only cookies, Docker Compose, Caddy</td>
                <td>Simple single-VM deployment with automatic HTTPS and no third-party auth dependency.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <p className={s.footerNote}>
        Live calls run one ADK phase agent per turn with checkpoint-rebuilt state; Q1 uses the original
        question immediately after the intro, while <code>QuestionAdapter</code> adapts Q2+ asynchronously.
      </p>
    </main>
  );
}
