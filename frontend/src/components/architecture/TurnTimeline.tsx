import styles from "./diagrams.module.css";

/** Median stage times from real calls (server side, see docs/providers.md). */
const SILENCE = 250;
const TRANSCRIBE = 400;
const WAIT = 800;
const LEFT_OVER = 400;
const HEARD = SILENCE + TRANSCRIBE;
const TURN_ENDS = HEARD + WAIT;
const REPLY = TURN_ENDS + LEFT_OVER;
const SCALE_END = 2000;

const LEFT = 150;
const WIDTH = 820;
const x = (ms: number) => LEFT + (ms / SCALE_END) * WIDTH;

type Bar = { row: number; from: number; to: number; tone: "quiet" | "plain" | "mark"; label: string };

const ROWS = ["Candidate", "Gnani STT", "Turn taking", "Gemini (ADK)", "Gnani TTS"];

const BARS: Bar[] = [
  { row: 0, from: -400, to: 0, tone: "plain", label: "" },
  { row: 1, from: 0, to: SILENCE, tone: "quiet", label: "silence" },
  { row: 1, from: SILENCE, to: HEARD, tone: "plain", label: "transcribing" },
  { row: 2, from: HEARD, to: TURN_ENDS, tone: "quiet", label: "is the answer finished?" },
  { row: 3, from: HEARD, to: REPLY, tone: "mark", label: "reading the answer, started early" },
  { row: 4, from: REPLY, to: REPLY + 150, tone: "plain", label: "" },
];

const TICKS = [0, 500, 1000, 1500, 2000];
const ROW_TOP = 40;
const ROW_GAP = 44;
const y = (row: number) => ROW_TOP + row * ROW_GAP;

export function TurnTimeline() {
  return (
    <figure className={styles.figure}>
      <div className={styles.scroll}>
        <svg viewBox="0 0 1000 300" className={styles.svg} role="img" aria-labelledby="timeline-title timeline-desc">
          <title id="timeline-title">One reply, drawn to scale</title>
          <desc id="timeline-desc">
            The candidate stops speaking at zero. The recogniser waits 250 milliseconds of silence and takes about 400
            milliseconds to transcribe. The model starts reading the transcript immediately, while the turn-taking wait of
            800 milliseconds runs in parallel, and finishes about 400 milliseconds after it. Prepared audio starts at once,
            so the first sound reaches the candidate at about 1.9 seconds.
          </desc>

          {TICKS.map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={24} y2={y(ROWS.length - 1) + 30} className={styles.grid} />
              <text x={x(t)} y={y(ROWS.length - 1) + 50} className={styles.tick} textAnchor="middle">
                {t === 0 ? "candidate stops" : `${t / 1000} s`}
              </text>
            </g>
          ))}

          {ROWS.map((name, row) => (
            <text key={name} x={0} y={y(row) + 19} className={styles.rowLabel}>
              {name}
            </text>
          ))}

          {BARS.map((bar) => {
            const from = x(Math.max(bar.from, -SCALE_END * 0.05));
            return (
              <g key={`${bar.row}-${bar.from}`}>
                <rect
                  x={from}
                  y={y(bar.row) + 4}
                  width={x(bar.to) - from}
                  height={22}
                  rx={3}
                  className={styles[bar.tone]}
                />
                {bar.label && (
                  <text x={from + 8} y={y(bar.row) + 19} className={styles.barLabel}>
                    {bar.label}
                  </text>
                )}
              </g>
            );
          })}

          <line x1={x(REPLY)} x2={x(REPLY)} y1={20} y2={y(ROWS.length - 1) + 30} className={styles.reply} />
          <text x={x(0) + 8} y={y(0) + 19} className={styles.barLabel}>
            last word
          </text>
          <text x={x(REPLY) - 8} y={y(4) + 19} textAnchor="end" className={styles.barLabel}>
            first sound, about 1.9 s
          </text>
        </svg>
      </div>
      <figcaption>
        Median stage times from real calls, measured on the server. The yellow bar is the reason the reply is not 1 s
        slower: the model reads the answer while the turn wait is still deciding whether the candidate has finished.
      </figcaption>
    </figure>
  );
}
