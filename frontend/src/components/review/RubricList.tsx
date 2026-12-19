import type { Evidence, Rating, Review } from "@/lib/types";
import { formatClock } from "@/lib/time";
import { Responsiveness } from "./Responsiveness";
import styles from "./review.module.css";

const RATINGS: Record<Rating, string> = {
  mixed: "Mixed evidence",
  met: "Met",
  incorrect: "Incorrect claim",
  partial: "Partly met",
  not_assessed: "Not assessed",
};

interface Props {
  review: Review;
  selected: Evidence | null;
  onSelect: (evidence: Evidence) => void;
}

export function RubricList({ review, selected, onSelect }: Props) {
  const timeOf = (turnId: string) => review.transcript.find((turn) => turn.id === turnId)?.at ?? 0;

  return (
    <section className={styles.rubric} aria-label="Analysis">
      <article>
        <p>{review.summary ?? (review.reportStatus === "failed"
          ? "Final evaluation failed after retries. Findings from the call are provisional."
          : "Final evaluation in progress. Findings from the call are provisional.")}</p>
        {review.analysisModel && <small>Evaluated by {review.analysisModel}</small>}
      </article>
      {review.criteria.map((criterion) => (
        <article key={criterion.id}>
          <h2>{criterion.name}</h2>
          <p className={styles.rating} data-rating={criterion.rating}>
            {RATINGS[criterion.rating]}
          </p>
          {criterion.note && <p><strong>Check this yourself:</strong> {criterion.note}</p>}
          {criterion.points?.map((point, index) => {
            const evidence = point.evidence;
            return (
              <div key={index}>
                <p><strong>{point.label}</strong> · {point.result}</p>
                {point.reason && <p>{point.reason}</p>}
                {evidence && <button className={styles.quote} aria-pressed={selected === evidence}
                  onClick={() => onSelect(evidence)}>
                  “{evidence.quote}” <time>at {formatClock(timeOf(evidence.turnId))}</time>
                </button>}
              </div>
            );
          })}
          {!criterion.points && <p>{criterion.reasoning}</p>}
          {!criterion.points && criterion.evidence.map((evidence) => (
            <button
              key={evidence.turnId + evidence.quote}
              className={styles.quote}
              aria-pressed={selected === evidence}
              onClick={() => onSelect(evidence)}
            >
              “{evidence.quote}” <time>at {formatClock(timeOf(evidence.turnId))}</time>
            </button>
          ))}
        </article>
      ))}
      {review.responsiveness && (
        <details>
          <summary>How quickly the interviewer replied</summary>
          <Responsiveness summary={review.responsiveness} />
        </details>
      )}
    </section>
  );
}
