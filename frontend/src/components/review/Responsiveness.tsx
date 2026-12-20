import type { Responsiveness as Summary } from "@/lib/types";
import { LATENCY_STAGES, formatSeconds } from "@/lib/latency";
import { formatClock } from "@/lib/time";
import styles from "./review.module.css";

/** How quickly the interviewer replied, and which stage the time went to. */
export function Responsiveness({ summary }: { summary: Summary }) {
  const total = LATENCY_STAGES.reduce((sum, stage) => sum + summary.stagesMs[stage.key], 0) || 1;

  return (
    <section className={styles.responsiveness} aria-label="Interviewer responsiveness">
      <p>
        Replies started {formatSeconds(summary.medianMs)} after the candidate stopped (median of {summary.replies}),
        slowest {formatSeconds(summary.slowestMs)}.
      </p>
      <div className={styles.stages} aria-hidden="true">
        {LATENCY_STAGES.map((stage, index) => (
          <span
            key={stage.key}
            data-stage={index}
            style={{ flexGrow: summary.stagesMs[stage.key] / total }}
          />
        ))}
      </div>
      <ol className={styles.legend}>
        {LATENCY_STAGES.map((stage, index) => (
          <li key={stage.key} data-stage={index}>
            {stage.label} {formatSeconds(summary.stagesMs[stage.key])}
          </li>
        ))}
      </ol>
      {!!summary.traces?.length && (
        <ul aria-label="Per-turn agent trace" style={{ listStyle: "none", padding: 0, marginTop: "0.75rem", display: "grid", gap: "0.3rem", fontSize: "0.82rem", color: "var(--muted)" }}>
          {summary.traces.map((trace, index) => (
            <li key={`${trace.at}-${index}`}>
              {formatClock(trace.at)} · {trace.node || "agent"} · {trace.routerHit ? "router (0 LLM)" : trace.model || "fallback"} · {formatSeconds(trace.modelMs)}
              {trace.fallback ? " · fallback" : ""}
              {trace.tokens != null ? ` · ${trace.tokens} tok` : ""}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
