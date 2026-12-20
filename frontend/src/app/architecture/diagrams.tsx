import s from "./architecture.module.css";

/* Diagrams are drawn by hand: fixed coordinates in a 1000 × 480 box, so nothing can overlap.
   Below 900 px the map would shrink below readable size, so a plain grouped list replaces it. */

type Box = { x: number; y: number; w: number; h: number; title: string; lines: string[]; strong?: boolean };

function Node({ x, y, w, h, title, lines, strong }: Box) {
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx={10} className={strong ? s.nodeStrong : s.node} />
      <text x={x + 14} y={y + 26} className={s.nodeTitle}>{title}</text>
      {lines.map((line, i) => (
        <text key={line} x={x + 14} y={y + 47 + i * 19} className={s.nodeText}>{line}</text>
      ))}
    </g>
  );
}

const BOXES: Box[] = [
  { x: 20, y: 95, w: 150, h: 70, title: "Candidate", lines: ["browser, mic, speaker"] },
  { x: 20, y: 330, w: 150, h: 70, title: "Recruiter", lines: ["sets up, reviews"] },
  { x: 225, y: 330, w: 150, h: 70, title: "Web app", lines: ["Next.js pages"] },
  {
    x: 410, y: 65, w: 335, h: 135, title: "Backend", strong: true,
    lines: ["FastAPI with a Google ADK agent", "Runs the live call and the API.", "Saves the interview after every turn."],
  },
  { x: 410, y: 260, w: 160, h: 70, title: "PostgreSQL", lines: ["interviews, ratings"] },
  { x: 595, y: 260, w: 150, h: 70, title: "Redis", lines: ["report queue"] },
  { x: 595, y: 390, w: 150, h: 70, title: "Report worker", lines: ["grades after the call"] },
  { x: 825, y: 62, w: 160, h: 66, title: "Gnani STT", lines: ["audio in, words out"] },
  { x: 825, y: 138, w: 160, h: 66, title: "Gnani TTS", lines: ["words in, audio out"] },
  { x: 825, y: 260, w: 160, h: 70, title: "Language models", lines: ["Groq, Gemini backup"] },
];

export function SystemMap() {
  return (
    <figure className={s.figure}>
      <svg
        className={s.map}
        viewBox="0 0 1000 480"
        role="img"
        aria-label="System map: the candidate's browser streams audio to the backend, which talks to Gnani speech services and a language model, saves to PostgreSQL, and queues the report for a worker."
      >
        <defs>
          <marker id="arrow-live" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className={s.headLive} />
          </marker>
          <marker id="arrow-plain" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className={s.headPlain} />
          </marker>
        </defs>

        <rect x={205} y={20} width={560} height={450} rx={16} className={s.boundary} />
        <text x={20} y={48} className={s.groupLabel}>People</text>
        <text x={225} y={48} className={s.groupLabel}>One server, Docker Compose</text>
        <text x={825} y={48} className={s.groupLabel}>Outside services</text>

        {/* During the call */}
        <path d="M170 130 H410" className={s.live} markerStart="url(#arrow-live)" markerEnd="url(#arrow-live)" />
        <text x={290} y={119} textAnchor="middle" className={s.edgeLabel}>live audio</text>
        <path d="M745 95 H825" className={s.live} markerStart="url(#arrow-live)" markerEnd="url(#arrow-live)" />
        <path d="M745 171 H825" className={s.live} markerStart="url(#arrow-live)" markerEnd="url(#arrow-live)" />
        <path d="M745 190 H790 V295 H825" className={s.live} markerEnd="url(#arrow-live)" />
        <text x={782} y={236} textAnchor="end" className={s.edgeLabel}>1 call a turn</text>

        {/* Saving and the recruiter side */}
        <path d="M170 365 H225" className={s.plain} markerEnd="url(#arrow-plain)" />
        <path d="M300 330 V180 H410" className={s.plain} markerEnd="url(#arrow-plain)" />
        <text x={308} y={243} className={s.edgeLabel}>API</text>
        <path d="M490 200 V260" className={s.plain} markerEnd="url(#arrow-plain)" />
        <text x={498} y={236} className={s.edgeLabel}>every turn</text>

        {/* After the call */}
        <path d="M670 200 V260" className={s.after} markerEnd="url(#arrow-plain)" />
        <path d="M670 330 V390" className={s.after} markerEnd="url(#arrow-plain)" />
        <path d="M595 425 H490 V330" className={s.after} markerEnd="url(#arrow-plain)" />
        <text x={543} y={415} textAnchor="middle" className={s.edgeLabel}>ratings</text>
        <path d="M745 425 H905 V330" className={s.after} markerEnd="url(#arrow-plain)" />
        <text x={825} y={415} textAnchor="middle" className={s.edgeLabel}>grading</text>

        {BOXES.map((box) => <Node key={box.title} {...box} />)}
      </svg>

      <div className={s.mapList}>
        <dl>
          <dt>People</dt>
          <dd><b>Candidate</b> speaks through the browser. Audio streams to the backend both ways.</dd>
          <dd><b>Recruiter</b> sets up roles and reviews reports in the web app.</dd>
          <dt>One server, Docker Compose</dt>
          <dd><b>Backend</b> (FastAPI with a Google ADK agent) runs the live call and the API, and saves after every turn.</dd>
          <dd><b>PostgreSQL</b> holds interviews, transcripts and ratings.</dd>
          <dd><b>Redis</b> queues the report when a call ends.</dd>
          <dd><b>Report worker</b> grades the transcript after the call.</dd>
          <dd><b>Web app</b> (Next.js) serves the pages.</dd>
          <dt>Outside services</dt>
          <dd><b>Gnani STT and TTS</b> turn audio into words and words into audio.</dd>
          <dd><b>Language models</b> on Groq, with Gemini as the backup: at most one call per turn.</dd>
        </dl>
      </div>

      <figcaption className={s.legend}>
        <span><i className={s.keyLive} /> during the call</span>
        <span><i className={s.keyPlain} /> saving and the recruiter&rsquo;s pages</span>
        <span><i className={s.keyAfter} /> after the call</span>
      </figcaption>
    </figure>
  );
}

/* Seconds after the candidate's last word. Sources: docs/providers.md (measured 18–19 Dec 2026)
   and backend/app/voice/turn_taking.py. */
const SCALE = 3;
const WATERFALL = [
  { label: "Gnani returns the last words", detail: "0.83 s", from: 0, to: 0.83, kind: "speech" },
  { label: "Wait to be sure they are done", detail: "0.8 s, at the same time", from: 0.83, to: 1.63, kind: "wait" },
  { label: "Model writes the reply", detail: "0.84 s median", from: 0.83, to: 1.67, kind: "model" },
  { label: "Gnani starts the audio", detail: "about 0.4 s", from: 1.67, to: 2.07, kind: "speech" },
] as const;

const pct = (seconds: number) => `${(seconds / SCALE) * 100}%`;

export function ReplyWaterfall() {
  return (
    <figure className={s.figure}>
      <div
        className={s.waterfall}
        role="img"
        aria-label="Timeline of one reply: speech-to-text 0.83 seconds, then the model call of 0.84 seconds overlapping a 0.8 second wait, then about 0.4 seconds to first audio. About 2.1 seconds in total; real calls measured 1.5 to 2.5 seconds."
      >
        {WATERFALL.map((row) => (
          <div className={s.wfRow} key={row.label}>
            <p className={s.wfLabel}>{row.label} <span>{row.detail}</span></p>
            <div className={s.wfTrack}>
              <span className={s.wfBar} data-kind={row.kind} style={{ left: pct(row.from), width: pct(row.to - row.from) }} />
            </div>
          </div>
        ))}
        <div className={s.wfRow}>
          <p className={s.wfLabel}>Measured in real calls <span>1.5 to 2.5 s</span></p>
          <div className={s.wfTrack}>
            <span className={s.wfRange} style={{ left: pct(1.51), width: pct(2.46 - 1.51) }} />
            <span className={s.wfMarker} style={{ left: pct(2.07) }} />
          </div>
        </div>
        <div className={s.wfRow} aria-hidden="true">
          <span />
          <div className={s.wfAxis}>
            {[0, 0.5, 1, 1.5, 2, 2.5, 3].map((t) => (
              <span key={t} style={{ left: pct(t) }}>{t === 0 ? "0 s" : `${t}`}</span>
            ))}
          </div>
        </div>
      </div>
      <figcaption className={s.caption}>
        Built from the median of each stage, not a single recorded turn. The line marks where they add up: about 2.1 s.
      </figcaption>
    </figure>
  );
}

const STAGES = [
  { name: "Mic check", note: "Can you hear me?" },
  { name: "Introduction", note: "not scored" },
  { name: "Role questions", note: "same for everyone" },
  { name: "Resume questions", note: "if there is time" },
  { name: "Strengths", note: "not scored" },
  { name: "Wrap-up", note: "needs 60 s left" },
  { name: "Goodbye", note: "ends on time" },
];

export function Stages() {
  return (
    <figure className={s.figure}>
      <ol className={s.stages} aria-label="Interview stages in order">
        {STAGES.map((stage) => (
          <li key={stage.name}>
            <b>{stage.name}</b>
            <span>{stage.note}</span>
          </li>
        ))}
      </ol>
      <figcaption className={s.caption}>
        If the candidate says stop, or time runs out, any stage goes straight to goodbye. One restart is allowed, and it
        does not reset the clock.
      </figcaption>
    </figure>
  );
}

const HELPERS = [
  { name: "Warm-up", job: "mic check and introduction" },
  { name: "Help", job: "a hint or a simpler wording" },
  { name: "Core", job: "role questions and follow-ups" },
  { name: "Strengths", job: "unscored talk about their work" },
  { name: "Wrap-up", job: "last corrections, goodbye" },
];

export function AgentTree() {
  return (
    <figure className={s.figure}>
      <div className={s.agent} role="img" aria-label="Each turn goes first through plain rules; if none match, exactly one of five stage helpers makes one model call.">
        <div className={s.agentStep}>
          <b>The candidate&rsquo;s turn</b>
          <span>a transcript from Gnani</span>
        </div>
        <div className={s.agentStep}>
          <b>Plain rules</b>
          <span>&ldquo;repeat that&rdquo;, &ldquo;start again&rdquo;, a hello at the mic check: answered in 0 ms with no model call</span>
        </div>
        <div className={s.agentStep}>
          <b>One helper for the current stage</b>
          <ul>
            {HELPERS.map((h) => (
              <li key={h.name}><b>{h.name}</b> {h.job}</li>
            ))}
          </ul>
        </div>
        <div className={s.agentStep}>
          <b>Interview rules in code</b>
          <span>accept the suggested move, or overrule it</span>
        </div>
      </div>
    </figure>
  );
}
