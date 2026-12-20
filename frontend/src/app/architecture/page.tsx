import Link from "next/link";
import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import { ArchitectureToc, RouterTable, SystemMapSection } from "./ArchitectureClient";
import {
  DISRUPTIONS,
  ENGINE_LIMITS,
  FAIRNESS_RULES,
  LATENCY_STAGES,
  SCALE_ROWS,
  STACK_ROWS,
  THESIS_FACTS,
  TRADEOFFS,
} from "./data";
import {
  AdkAgentTreeDiagram,
  EvaluationPipelineDiagram,
  OneTurnSequenceDiagram,
  StateMachineDiagram,
} from "./diagrams";
import s from "./architecture.module.css";

export const metadata = { title: "Architecture · AI Voice Interviewer" };

export default function Architecture() {
  return (
    <main className={s.page}>
      <header className={s.nav}>
        <Brand />
        <div className={s.navActions}>
          <Link href="/" className={s.backLink}>← Home</Link>
          <ThemeToggle />
        </div>
      </header>

      <div className={s.hero}>
        <p className={s.eyebrow}>Technical reference</p>
        <h1>How the interviewer runs.</h1>
        <p className={s.lead}>
          A deterministic Python state machine paired with single-call Google ADK phase agents keeps live voice
          turns fast and predictable. After the call, a background worker verifies every rubric claim against exact
          candidate quotes before a human recruiter decides.
        </p>

        <dl className={s.factsBar} aria-label="Headline system facts">
          {THESIS_FACTS.map((fact) => (
            <div key={fact.label} className={s.fact}>
              <dt>{fact.value}</dt>
              <dd>{fact.label}</dd>
            </div>
          ))}
        </dl>
      </div>

      <div className={s.layout}>
        <aside className={s.rail}>
          <ArchitectureToc />
        </aside>

        <div className={s.content}>
          {/* 1. System map */}
          <section id="map" className={s.section} aria-labelledby="h-map">
            <h2>System map</h2>
            <p className={s.prose}>
              All core services run inside a single Docker Compose VM behind Caddy, with PostgreSQL as the sole
              source of truth for turn checkpoints and verified evidence. External providers handle streaming speech
              and language generation behind circular per-model key rotation.
            </p>
            <SystemMapSection />
          </section>

          {/* 2. Anatomy of a turn */}
          <section id="turn" className={s.section} aria-labelledby="h-turn">
            <h2>Anatomy of one turn</h2>
            <p className={s.prose}>
              Microphone audio arrives continuously, while reply latency depends on separating the short serial path
              from the adaptive pause that lets candidates finish speaking. A speculative draft runs concurrently with
              that wait window so clear answers feel immediate.
            </p>

            <div className={s.latencyBox} role="region" aria-label="Proportional turn latency breakdown">
              <div className={s.latencyHeader}>
                <span>Where time goes on a typical spoken turn</span>
                <span className={s.latencyMeta}>0.4 s neutral filler · 4.0 s ceiling</span>
              </div>
              <div className={s.latencyTrack} aria-hidden="true">
                {LATENCY_STAGES.map((stage) => (
                  <div
                    key={stage.label}
                    style={{ flexGrow: stage.flex }}
                    className={
                      stage.kind === "overlap"
                        ? s.segOverlap
                        : stage.kind === "guard"
                          ? s.segGuard
                          : s.segSerial
                    }
                  >
                    <span>{stage.timing}</span>
                  </div>
                ))}
              </div>
              <ul className={s.latencyLegend}>
                {LATENCY_STAGES.map((stage) => (
                  <li key={stage.label}>
                    <strong>{stage.label}</strong>
                    <span className={s.timingInline}>{stage.timing}</span>
                    <p>{stage.detail}</p>
                  </li>
                ))}
              </ul>
            </div>

            <figure className={s.figure}>
              <div className={s.figBar}>
                <span className={s.figTitle}>Sequence from microphone frame to reply audio</span>
                <span className={s.figMeta}>10 steps · TurnTracePlugin logs each reply</span>
              </div>
              <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable turn sequence diagram">
                <OneTurnSequenceDiagram />
              </div>
            </figure>
          </section>

          {/* 3. State machine */}
          <section id="state" className={s.section} aria-labelledby="h-state">
            <h2>Interview state machine</h2>
            <p className={s.prose}>
              The model proposes natural wording and observations; pure Python in <code>engine.py</code> owns the
              clock, question order, phase boundaries, and fairness caps. Every core rubric question stays intact
              unless explicitly reframed once.
            </p>

            <figure className={s.figure}>
              <div className={s.figBar}>
                <span className={s.figTitle}>Phases and control transitions</span>
                <span className={s.figMeta}>backend/app/interview/engine.py</span>
              </div>
              <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable state machine diagram">
                <StateMachineDiagram />
              </div>
            </figure>

            <dl className={s.ledger} aria-label="Per-question limits enforced by engine.py">
              {ENGINE_LIMITS.map((limit) => (
                <div key={limit.name} className={s.ledgerItem}>
                  <dt>
                    <span>{limit.name}</span>
                    <code>{limit.value}</code>
                  </dt>
                  <dd>{limit.detail}</dd>
                </div>
              ))}
            </dl>
          </section>

          {/* 4. ADK agent tree */}
          <section id="adk" className={s.section} aria-labelledby="h-adk">
            <h2>Google ADK agent tree</h2>
            <p className={s.prose}>
              <code>InterviewerAgent(BaseAgent)</code> runs deterministic routing inside <code>_run_async_impl</code>,
              keeps candidate speech isolated in the user message via static <code>InstructionProvider</code> rules, and
              records node, model, latency, tokens, and fallbacks through <code>TurnTracePlugin</code>. Gemini enforces{" "}
              <code>output_schema=Observation</code> natively while Groq keeps <code>response_format=json_object</code>.
            </p>

            <figure className={s.figure}>
              <div className={s.figBar}>
                <span className={s.figTitle}>Live phase agents vs. background question adapter</span>
                <span className={s.figMeta}>google-adk 2.17.1</span>
              </div>
              <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable ADK agent tree diagram">
                <AdkAgentTreeDiagram />
              </div>
              <figcaption className={s.figFoot}>
                Q1 is asked immediately after the introduction finishes. <code>QuestionAdapter</code> rewrites Q2+ on
                the writer model chain so adaptation adds zero latency to live turns.
              </figcaption>
            </figure>
          </section>

          {/* 5. Turn routing */}
          <section id="router" className={s.section} aria-labelledby="h-router">
            <h2>Turn routing</h2>
            <p className={s.prose}>
              Clear control requests execute deterministically in 0 ms without touching an LLM. When a turn mixes skip
              wording with a request to repeat or clarify, the clarity request always wins.
            </p>
            <RouterTable />
          </section>

          {/* 6. Evaluation & fairness */}
          <section id="evaluation" className={s.section} aria-labelledby="h-evaluation">
            <h2>Evaluation &amp; fairness</h2>
            <p className={s.prose}>
              Post-call grading runs asynchronously in Celery so live voice pods stay isolated. Only common role
              questions affect rubric coverage — introductions, resume follow-ups, stretch answers, and explored
              strengths appear separately as unscored context.
            </p>

            <figure className={s.figure}>
              <div className={s.figBar}>
                <span className={s.figTitle}>Asynchronous scoring and quote verification</span>
                <span className={s.figMeta}>Redis → Celery → PostgreSQL</span>
              </div>
              <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable evaluation pipeline diagram">
                <EvaluationPipelineDiagram />
              </div>
            </figure>

            <div className={s.evidenceSample}>
              <div className={s.evidenceLabel}>
                <span className={s.badgeGood}>supported</span>
                <span>Verbatim check example</span>
              </div>
              <blockquote className={s.spokenQuote}>
                “After checking the JWT signature,{" "}
                <mark>we query the current role version in Redis so a revoked admin loses access right away</mark>.”
              </blockquote>
              <p className={s.evidenceFoot}>
                Point verdicts are <code>supported</code>, <code>partial</code>, <code>incorrect</code>, or{" "}
                <code>unresolved</code>. Missing evidence carries no negative rating, and saying{" "}
                <span className={s.spokenInline}>“I don’t know”</span> stays <code>unresolved</code>.
              </p>
            </div>

            <dl className={s.rulesList}>
              {FAIRNESS_RULES.map((rule) => (
                <div key={rule.title} className={s.ruleRow}>
                  <dt>{rule.title}</dt>
                  <dd>{rule.detail}</dd>
                </div>
              ))}
            </dl>
          </section>

          {/* 7. Design decisions */}
          <section id="decisions" className={s.section} aria-labelledby="h-decisions">
            <h2>Design decisions</h2>
            <p className={s.prose}>
              A few deliberate trade-offs shape the architecture more than any library choice.
            </p>
            <div className={s.tradeoffs}>
              {TRADEOFFS.map((item) => (
                <article key={item.question} className={s.tradeoff}>
                  <h3>{item.question}</h3>
                  <p>{item.answer}</p>
                </article>
              ))}
            </div>
          </section>

          {/* 8. Disruptions & scale */}
          <section id="resilience" className={s.section} aria-labelledby="h-resilience">
            <h2>Disruptions &amp; scale</h2>
            <p className={s.prose}>
              Real interviews involve interruptions, refreshes, flaky provider limits, and malformed model outputs.
              Each failure mode degrades toward keeping the candidate heard rather than dropping or skipping them.
            </p>

            <h3 className={s.subHeading}>Failure handling matrix</h3>
            <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable disruption handling table">
              <table className={s.table}>
                <thead>
                  <tr>
                    <th>Disruption</th>
                    <th>System response</th>
                    <th>Guarantee / limit</th>
                  </tr>
                </thead>
                <tbody>
                  {DISRUPTIONS.map((row) => (
                    <tr key={row.event}>
                      <td className={s.strongCell}>{row.event}</td>
                      <td>{row.response}</td>
                      <td>{row.guarantee}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <h3 className={s.subHeading}>Path to 10,000+ concurrent interviews</h3>
            <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable scale readiness table">
              <table className={s.table}>
                <thead>
                  <tr>
                    <th>Layer</th>
                    <th>Today (1 VM)</th>
                    <th>At 10,000+ concurrent</th>
                  </tr>
                </thead>
                <tbody>
                  {SCALE_ROWS.map((row) => (
                    <tr key={row.layer}>
                      <td className={s.strongCell}>{row.layer}</td>
                      <td>{row.today}</td>
                      <td>{row.future}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className={s.honestNote}>
              <strong>Honest limit:</strong> The current deployment runs on a single VM with Docker Compose and has{" "}
              <strong>not been load tested</strong>. Practical concurrency ceilings are governed by Gnani socket quotas
              and Groq/Gemini TPM/RPM limits rather than FastAPI routing overhead.
            </p>
          </section>

          {/* 9. Tech stack */}
          <section id="stack" className={s.section} aria-labelledby="h-stack">
            <h2>Tech stack</h2>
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
                  {STACK_ROWS.map((row) => (
                    <tr key={row.layer}>
                      <td className={s.strongCell}>{row.layer}</td>
                      <td>{row.choice}</td>
                      <td>{row.why}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <footer className={s.footer}>
            <p>
              Every timing, cap, and model order on this page reflects the active codebase configuration in{" "}
              <code>backend/app/config.py</code>, <code>engine.py</code>, <code>turn_taking.py</code>, and{" "}
              <code>keys.py</code>.
            </p>
            <Link href="/recruiter">Open recruiter workspace →</Link>
          </footer>
        </div>
      </div>
    </main>
  );
}
