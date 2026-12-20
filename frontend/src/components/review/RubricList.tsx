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
      {review.rubricCoverage && (
        <article>
          <h2>Common role evidence</h2>
          <p><strong>{review.rubricCoverage.supported} demonstrated</strong> across {review.rubricCoverage.total} rubric points</p>
          <div role="img" aria-label="Rubric evidence distribution" style={{ display: "flex", height: 8, borderRadius: 4, overflow: "hidden", marginBlock: 12 }}>
            {([ ["supported", "#43856b"], ["partial", "#b78b43"], ["incorrect", "#b85c5c"], ["unresolved", "#999"] ] as const).map(([key, color]) => <span key={key} style={{ flex: review.rubricCoverage![key], background: color }} />)}
          </div>
          <p>{review.rubricCoverage.partial} partial · {review.rubricCoverage.incorrect} incorrect · {review.rubricCoverage.unresolved} unresolved</p>
          <small>
            {review.rubricCoverage.coveragePercent != null && (
              <>{review.rubricCoverage.coveragePercent}% of points assessed. </>
            )}
            Résumé and optional stretch answers are excluded from new assessments.
          </small>
          {review.rubricCoverage.unresolved > 0 && (
            <p><strong>Review needed.</strong> Check gaps against the transcript before deciding.
              Missing evidence carries no negative rating.</p>
          )}
        </article>
      )}
      {review.criteria.map((criterion) => (
        <article key={criterion.id}>
          <h2>{criterion.name}</h2>
          {criterion.askedAs && (
            <p><small>Asked as: {criterion.askedAs}</small></p>
          )}
          {criterion.supplemental ? (
            <>
              <small>Résumé discussion · unscored</small>
              {criterion.evidence.map((evidence) => (
                <button key={evidence.turnId} className={styles.quote} onClick={() => onSelect(evidence)}>
                  “{evidence.quote}” <time>at {formatClock(timeOf(evidence.turnId))}</time>
                </button>
              ))}
            </>
          ) : (
            <p className={styles.rating} data-rating={criterion.rating}>
              {RATINGS[criterion.rating]}
            </p>
          )}
          {(criterion.hintUsed || criterion.reframed || criterion.skipped) && (
            <p>
              <small>
                {[
                  criterion.hintUsed ? "Hint given" : "",
                  criterion.reframed ? "Reframed for background" : "",
                  criterion.skipped ? "Skipped" : "",
                ].filter(Boolean).join(" · ")}
              </small>
            </p>
          )}
          {!!criterion.advancedQuestions?.length && <details>
            <summary>Optional advanced questions (unscored)</summary>
            {criterion.advancedQuestions.map((q) => <button key={q.turnId} className={styles.quote} onClick={() => onSelect(q)}>{q.depth.replaceAll("_", " ")} · {q.quote}</button>)}
          </details>}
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
      {!!review.strengthsHighlights?.length && (
        <article>
          <h2>Strengths &amp; explored topics</h2>
          <small>Unscored background context, kept separate from the common rubric.</small>
          {review.strengthsHighlights.map((item) => (
            <button
              key={item.turnId}
              className={styles.quote}
              aria-pressed={selected?.turnId === item.turnId && selected?.quote === item.quote}
              onClick={() => onSelect({ turnId: item.turnId, quote: item.quote })}
            >
              “{item.quote}” <time>at {formatClock(timeOf(item.turnId))}</time>
            </button>
          ))}
        </article>
      )}
      {review.responsiveness && (
        <details>
          <summary>How quickly the interviewer replied</summary>
          <Responsiveness summary={review.responsiveness} />
        </details>
      )}
    </section>
  );
}
