import type { Metadata } from "next";
import { QuestionFlow } from "@/components/architecture/QuestionFlow";
import { SystemMap } from "@/components/architecture/SystemMap";
import { TurnTimeline } from "@/components/architecture/TurnTimeline";
import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import styles from "./architecture.module.css";

export const metadata: Metadata = {
  title: "Architecture | AI Voice Interviewer",
  description: "How the voice interviewer listens, decides and replies, and why it is built that way.",
};

const REPO = "https://github.com/SarangRao20/ai-voice-interviewer";

export default function Architecture() {
  return (
    <main className={styles.page}>
      <nav className={styles.nav}>
        <Brand />
        <div>
          <ThemeToggle />
          <a href={REPO}>GitHub</a>
        </div>
      </nav>

      <header className={styles.intro}>
        <h1>How the interviewer listens, decides and replies</h1>
        <p>
          A candidate talks to the interviewer over a WebSocket. Gnani turns their speech into text, a model reads the
          answer, a small rules engine picks what happens next, and Gnani speaks the reply. Each step is chosen so the
          pause after an answer feels like a person thinking, not a system loading.
        </p>
      </header>

      <section className={styles.section}>
        <h2>One reply, to scale</h2>
        <p>
          The time that matters is from the candidate&rsquo;s last word to the interviewer&rsquo;s first sound. Every
          reply records its own breakdown, and the review page shows the median and the slowest one for each interview.
        </p>
        <TurnTimeline />
        <dl className={styles.facts}>
          <div>
            <dt>Started early</dt>
            <dd>
              The model call begins the moment a transcript arrives. If the candidate keeps talking, the draft is thrown
              away and a new one starts with the longer answer.
            </dd>
          </div>
          <div>
            <dt>Prepared audio</dt>
            <dd>
              Every next-question line, the closing and the short acknowledgements are synthesised on a second Gnani
              socket while the call connects, so moving on starts speaking at once.
            </dd>
          </div>
          <div>
            <dt>Warm connections</dt>
            <dd>
              Speech sockets open before the call starts, and the model&rsquo;s HTTP connection is kept for five minutes
              instead of five seconds, which is shorter than most answers.
            </dd>
          </div>
          <div>
            <dt>Never silent</dt>
            <dd>
              If the decision is not ready 0.4 s after the turn ends, the interviewer says{" "}
              <q className={styles.spoken}>Okay.</q> or <q className={styles.spoken}>Right.</q> first.
            </dd>
          </div>
        </dl>
      </section>

      <section className={styles.section}>
        <h2>Knowing when the candidate has finished</h2>
        <p>
          Gnani closes a speech segment after 250 ms of silence, so a long answer arrives in pieces. Replying after every
          piece would interrupt people mid-thought; waiting a fixed two seconds would feel slow. The turn-taking step
          reads the last words instead:
        </p>
        <ul className={styles.rules}>
          <li>
            <span>An answer that sounds complete</span>
            <strong>0.8 s</strong>
          </li>
          <li>
            <span>
              Ends on <q className={styles.spoken}>and</q>, <q className={styles.spoken}>because</q>,{" "}
              <q className={styles.spoken}>um</q>, <q className={styles.spoken}>aur</q> or{" "}
              <q className={styles.spoken}>toh</q>
            </span>
            <strong>2 s</strong>
          </li>
          <li>
            <span>Gnani has heard speech it has not transcribed yet</span>
            <strong>keep waiting</strong>
          </li>
          <li>
            <span>Silence after a question</span>
            <strong>offer help at 12 s</strong>
          </li>
        </ul>
        <p>
          Speaking over the interviewer fades its voice within about 0.2 s. The rest of the reply is cancelled once that speech lasts 0.6 s or turns out to hold words, so a cough does not cut a question in half.
        </p>
      </section>

      <section className={styles.section}>
        <h2>The model interprets, code decides</h2>
        <p>
          A first-round screen has to treat every candidate the same way. So the model never controls the interview: it
          reports which of the recruiter&rsquo;s points an answer supported, quotes the candidate, and suggests a move.
          The engine accepts or overrides that suggestion against fixed limits.
        </p>
        <QuestionFlow />
        <p>
          The same split shapes the review. A finding counts only if its quote appears word for word in what the
          candidate said; anything else is discarded before a recruiter sees it. A question never reached is shown as Not
          assessed, not as a fail.
        </p>
      </section>

      <section className={styles.section}>
        <h2>What runs where</h2>
        <SystemMap />
        <table className={styles.stack}>
          <tbody>
            <tr>
              <th scope="row">Speech</th>
              <td>Gnani streaming STT (prisma-v3, Indic auto-detect) and streaming TTS (timbre-v3)</td>
            </tr>
            <tr>
              <th scope="row">Model</th>
              <td>Gemini for answers and analysis, Gnani Evon for the rest and as backup, through Google ADK; code checks every reply</td>
            </tr>
            <tr>
              <th scope="row">Backend</th>
              <td>FastAPI, asyncio, one task group per call</td>
            </tr>
            <tr>
              <th scope="row">Frontend</th>
              <td>Next.js and TypeScript, Web Audio for capture and playback</td>
            </tr>
            <tr>
              <th scope="row">Data</th>
              <td>PostgreSQL for roles, transcripts, checkpoints and decisions; Redis for sign-in sessions and attempt limits</td>
            </tr>
            <tr>
              <th scope="row">Hosting</th>
              <td>Docker Compose on one Azure VM, Caddy for HTTPS</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section className={styles.section}>
        <h2>Surviving a refresh or a redeploy</h2>
        <p>
          After every turn the session writes the transcript, the current question, the follow-ups used, the points shown and the
          interview&rsquo;s deadline to Postgres. A reconnecting tab claims the interview, which stops any older
          connection from writing, and resumes on the same question with the original time left. No answer is recorded
          twice.
        </p>
      </section>

      <section className={styles.section}>
        <h2>Running many interviews at once</h2>
        <p>
          A call needs one backend process for its lifetime, but nothing about it lives only in memory. More backend
          instances behind a load balancer that keeps each WebSocket on one instance is enough to scale out. At thousands
          of concurrent calls the limits are the speech provider&rsquo;s socket quota and the model&rsquo;s rate limit,
          not this service.
        </p>
      </section>

      <section className={styles.section}>
        <h2>Known limits</h2>
        <ul className={styles.limits}>
          <li>
            The model usually answers in about a second but sometimes takes several. After 4 s the interviewer moves on
            and that answer is shown as Not assessed.
          </li>
          <li>
            Gnani ends a recognition session after 60 s without speech. The interviewer checks in at 12 s and again
            later, but a candidate who stays silent past a minute has to reconnect.
          </li>
          <li>Latency is measured on the server, so the candidate&rsquo;s own network is not included.</li>
        </ul>
      </section>
    </main>
  );
}
