import type { Evidence, Turn } from "@/lib/types";
import { formatClock } from "@/lib/time";
import { LATENCY_STAGES, formatSeconds } from "@/lib/latency";
import styles from "./review.module.css";

export function Transcript({ turns, selected }: { turns: Turn[]; selected: Evidence | null }) {
  return (
    <section className={styles.transcript} aria-label="Transcript">
      {turns.map((turn) => (
        <div key={turn.id} id={turn.id} data-speaker={turn.speaker}>
          <time>{formatClock(turn.at)}</time>
          <p>
            <span className={styles.speaker}>
              {turn.speaker === "candidate" ? "Candidate" : "Interviewer"}
              {turn.latency && <ReplyTime latency={turn.latency} />}
            </span>
            {selected?.turnId === turn.id ? <Highlighted text={turn.text} quote={selected.quote} /> : turn.text}
            {turn.intent && <small className={styles.intent}>{turn.intent}</small>}
          </p>
        </div>
      ))}
    </section>
  );
}

function Highlighted({ text, quote }: { text: string; quote: string }) {
  const start = text.indexOf(quote);
  if (start === -1) return text;

  return (
    <>
      {text.slice(0, start)}
      <mark>{quote}</mark>
      {text.slice(start + quote.length)}
    </>
  );
}

function ReplyTime({ latency }: { latency: NonNullable<Turn["latency"]> }) {
  const breakdown = LATENCY_STAGES.map((stage) => `${stage.label}: ${formatSeconds(latency[stage.key])}`).join("\n");
  return (
    <small className={styles.replyTime} title={breakdown}>
      replied in {formatSeconds(latency.totalMs)}
    </small>
  );
}
