import Link from "next/link";
import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import { ArchitectureToc, InteractiveOverview } from "./ArchitectureClient";
import {
  EXAMPLES_ROWS,
  LIMITS_ROWS,
  SCALE_NOTES,
  STACK_ROWS,
  TURN_STEPS,
  WRONG_ROWS,
} from "./data";
import {
  AgentDiagram,
  OneTurnDiagram,
  ReportPipelineDiagram,
  StagesDiagram,
} from "./diagrams";
import s from "./architecture.module.css";

export const metadata = { title: "How it works · AI Voice Interviewer" };

export default function Architecture() {
  return (
    <main className={s.page}>
      <header className={s.nav}>
        <Brand />
        <div className={s.navRight}>
          <Link href="/" className={s.homeLink}>Home</Link>
          <ThemeToggle />
        </div>
      </header>

      {/* 1. Opening */}
      <section className={s.opening}>
        <p className={s.eyebrow}>How it works</p>
        <h1>A voice interviewer that follows rules, not vibes.</h1>
        <p className={s.lead}>
          The candidate talks to an AI over the browser. Fixed rules in code decide what happens next.
          A language model only chooses the wording. After the call, every rating must point to something
          the candidate actually said, and a recruiter makes the decision.
        </p>

        <InteractiveOverview />
      </section>

      <div className={s.layout}>
        <aside className={s.rail}>
          <ArchitectureToc />
        </aside>

        <div className={s.content}>
          {/* 2. What happens when the candidate speaks */}
          <section id="speaking" className={s.section} aria-labelledby="h-speaking">
            <h2 id="h-speaking">What happens when the candidate speaks</h2>
            <p className={s.prose}>
              Here is one real moment from an interview. The candidate didn&apos;t understand the question and asked for help.
            </p>

            <div className={s.exchange}>
              <p>
                <span className={s.speaker}>Interviewer</span>
                <span className={s.spoken}>“How would you make sure a user whose admin role was removed loses access right away?”</span>
              </p>
              <p>
                <span className={s.speaker}>Candidate</span>
                <span className={s.spoken}>“Can you explain it slightly?”</span>
              </p>
              <p>
                <span className={s.speaker}>Interviewer</span>
                <span className={s.spoken}>“Sure. Think about what happens on the very next request that user makes. Where would you check their role?”</span>
              </p>
            </div>

            <OneTurnDiagram />

            <ol className={s.stepList}>
              {TURN_STEPS.map((item) => (
                <li key={item.step} className={"highlight" in item && item.highlight ? s.stepHighlight : undefined}>
                  <span className={s.stepNum}>{item.step}.</span>
                  <div>
                    <p>
                      <strong>{item.title}.</strong>{" "}
                      <span className={s.stepTimeInline}>{item.time}</span>
                    </p>
                    <p className={s.stepBody}>{item.body}</p>
                  </div>
                </li>
              ))}
            </ol>

            <p className={s.quietNote}>
              If the candidate goes quiet, the interviewer offers to repeat the question after 12 s and offers to skip after 25 s.
            </p>
          </section>

          {/* 3. The model suggests. The code decides. */}
          <section id="rules" className={s.section} aria-labelledby="h-rules">
            <h2 id="h-rules">The model suggests. The code decides.</h2>
            <p className={s.prose}>
              Language models are good at sounding natural and bad at keeping count. So they never keep count here.
            </p>

            <div className={s.splitCols}>
              <div>
                <h3 className={s.colHead}>The model chooses</h3>
                <ul className={s.plainList}>
                  <li>the exact words of each reply</li>
                  <li>whether to follow up, give a hint, rephrase, or move on</li>
                  <li>which of the candidate&apos;s strengths to ask about</li>
                </ul>
              </div>
              <div>
                <h3 className={`${s.colHead} ${s.colHeadAccent}`}>Code enforces</h3>
                <ul className={s.plainList}>
                  <li>the clock: a 20-minute interview ends on time</li>
                  <li>the order of questions, and that every candidate for a role gets the same core questions</li>
                  <li>how many follow-ups, hints and repeats each question gets</li>
                  <li>when the interview moves to its next stage</li>
                </ul>
              </div>
            </div>

            <StagesDiagram />
            <p className={s.caption}>
              Stages run left to right. “Stop” or running out of time jumps straight to the goodbye. One restart is allowed, and it does not reset the clock.
            </p>

            <h3 className={s.subHeading}>The limits</h3>
            <table className={s.table}>
              <thead>
                <tr>
                  <th>Limit</th>
                  <th>Why</th>
                </tr>
              </thead>
              <tbody>
                {LIMITS_ROWS.map((row) => (
                  <tr key={row.limit}>
                    <td className={s.strongCell}>{row.limit}</td>
                    <td>{row.why}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <h3 className={s.subHeading}>What the candidate said, and what happened</h3>
            <table className={s.table}>
              <thead>
                <tr>
                  <th>Candidate said</th>
                  <th>What happened</th>
                </tr>
              </thead>
              <tbody>
                {EXAMPLES_ROWS.map((row) => (
                  <tr key={row.said}>
                    <td className={s.spokenCell}>{row.said}</td>
                    <td>{row.happened}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* 4. Questions that fit the person */}
          <section id="rewriting" className={s.section} aria-labelledby="h-rewriting">
            <h2 id="h-rewriting">Same test, different wording</h2>
            <p className={s.prose}>
              Every candidate for a role is tested on the same points. But a question about “a URL shortener” means little to someone who has never built one.
            </p>
            <p className={s.prose}>
              While the candidate answers the first question, a second model rewrites the remaining questions around their own projects, in the background. A check rejects any rewrite that gives away the expected answer. If the rewrite is not ready in time, the original question is used. The live conversation never waits for it.
            </p>

            <div className={s.compare}>
              <div>
                <p className={s.compareLabel}>Original question</p>
                <p className={s.spoken}>“How would you design a URL shortener for heavy reads?”</p>
              </div>
              <div>
                <p className={s.compareLabel}>Rewritten for an AI agent project</p>
                <p className={s.spoken}>“How would you design compact ID lookups for an agent handling heavy reads?”</p>
              </div>
            </div>
            <p className={s.caption}>
              Example from <code>backend/tests/interview/test_adapter.py</code>.
            </p>
          </section>

          {/* 5. How it is built with Google ADK */}
          <section id="agent" className={s.section} aria-labelledby="h-agent">
            <h2 id="h-agent">How the agent is put together</h2>
            <p className={s.prose}>
              The interviewer is a Google ADK agent with one helper per stage of the interview. Each turn, it either answers from a plain rule or hands the turn to exactly one helper.
            </p>

            <AgentDiagram />

            <ul className={s.shortLines}>
              <li><strong>Before each model call</strong>: the call is checked and the candidate&apos;s words are wrapped so they can&apos;t act as instructions.</li>
              <li><strong>After each model call</strong>: the reply is parsed; if it is broken, the next model is tried.</li>
              <li><strong>Every turn is logged</strong> with which path it took and how long it took (<code>TurnTracePlugin</code>).</li>
            </ul>
          </section>

          {/* 6. After the call */}
          <section id="after" className={s.section} aria-labelledby="h-after">
            <h2 id="h-after">After the call: every rating shows its evidence</h2>
            <p className={s.prose}>
              When the call ends, a background worker grades the transcript against the role&apos;s rubric. The candidate never sees the rubric.
            </p>
            <p className={s.prose}>
              A rating only counts if it quotes the candidate word for word, and that quote is found in the transcript. Otherwise it is dropped.
            </p>

            <ReportPipelineDiagram />

            <div className={s.exampleQuote}>
              <div className={s.exampleHead}>
                <span><strong>Rubric point:</strong> Revoked access takes effect immediately</span>
                <span className={s.verdict}>supported</span>
              </div>
              <p className={s.spokenQuote}>
                “After checking the JWT signature, <mark>we query the current role version in Redis so a revoked admin loses access right away</mark>.”
              </p>
            </div>

            <p className={s.prose}>
              “I don&apos;t know” leaves a point <em>unresolved</em>, never <em>wrong</em>. Answers given after a hint are labelled. The strengths conversation is not scored. A recruiter reads the evidence and decides.
            </p>
          </section>

          {/* 7. When something goes wrong */}
          <section id="wrong" className={s.section} aria-labelledby="h-wrong">
            <h2 id="h-wrong">When something goes wrong</h2>
            <dl className={s.pairList}>
              {WRONG_ROWS.map((row) => (
                <div key={row.what} className={s.pairRow}>
                  <dt>{row.what}</dt>
                  <dd>{row.does}</dd>
                </div>
              ))}
            </dl>

            <details className={s.scaleDetails}>
              <summary>What would change at larger scale</summary>
              <ul className={s.plainList}>
                {SCALE_NOTES.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
              <p className={s.quietNote}>
                The app runs on one VM today and has not been load tested.
              </p>
            </details>
          </section>

          {/* 8. Built with */}
          <section id="stack" className={s.section} aria-labelledby="h-stack">
            <h2 id="h-stack">Built with</h2>
            <dl className={s.stackGrid}>
              {STACK_ROWS.map((row) => (
                <div key={row.layer} className={s.stackRow}>
                  <dt>{row.layer}</dt>
                  <dd>
                    {row.choice.split(/(`[^`]+`)/).map((part, idx) =>
                      part.startsWith("`") && part.endsWith("`") ? (
                        <code key={idx}>{part.slice(1, -1)}</code>
                      ) : (
                        <span key={idx}>{part}</span>
                      ),
                    )}
                  </dd>
                </div>
              ))}
            </dl>
          </section>

          <footer className={s.footer}>
            <Link href="/">← Back to home</Link>
            <Link href="/recruiter">Open recruiter workspace →</Link>
          </footer>
        </div>
      </div>
    </main>
  );
}
