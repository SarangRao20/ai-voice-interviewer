import type { ReactNode } from "react";
import type { CriterionResult, Evidence, Rating, Review } from "@/lib/types";
import { formatClock } from "@/lib/time";
import { Responsiveness } from "./Responsiveness";
import styles from "./review.module.css";

/* What the recruiter reads first is the answer to "what did this person show?". Words here are the
   recruiter's, not the grader's: "shown" rather than "supported", "not shown" rather than "unresolved". */

const RATINGS: Record<Rating, string> = {
  met: "All points shown",
  partial: "Some points shown",
  mixed: "Includes an incorrect claim",
  incorrect: "Incorrect claim",
  not_assessed: "Nothing shown yet",
};

type PointKind = "shown" | "partly" | "incorrect" | "missing" | "waiting";

const POINT_LABELS: Record<PointKind, string> = {
  shown: "Shown",
  partly: "Partly",
  incorrect: "Incorrect",
  missing: "Not shown",
  waiting: "Waiting",
};

/** The backend sends either a grade or, for points without one, a sentence saying why. */
function readPoint(result: string, reason: string): { kind: PointKind; reason: string } {
  switch (result.toLowerCase()) {
    case "supported":
      return { kind: "shown", reason };
    case "partial":
      return { kind: "partly", reason };
    case "incorrect":
      return { kind: "incorrect", reason };
    case "unresolved":
      return { kind: "missing", reason };
    case "no verified evidence":
      return { kind: "missing", reason: reason || "The answers did not cover this." };
    case "question not reached":
      return { kind: "missing", reason: "The interview ended before this question." };
    case "no answer recorded":
      return { kind: "missing", reason: "The candidate did not answer this question." };
    default:
      return { kind: "waiting", reason: reason || "Grading has not finished for this point." };
  }
}

type QuoteRenderer = (evidence: Evidence) => ReactNode;

interface Props {
  review: Review;
  selected: Evidence | null;
  onSelect: (evidence: Evidence) => void;
}

export function RubricList({ review, selected, onSelect }: Props) {
  const timeOf = (turnId: string) => review.transcript.find((turn) => turn.id === turnId)?.at ?? 0;

  const quote: QuoteRenderer = (evidence) => (
    <button
      key={evidence.turnId + evidence.quote}
      className={styles.quote}
      aria-pressed={selected?.turnId === evidence.turnId && selected?.quote === evidence.quote}
      onClick={() => onSelect(evidence)}
    >
      &ldquo;{evidence.quote}&rdquo;
      <span className={styles.quoteTime}>{formatClock(timeOf(evidence.turnId))}</span>
    </button>
  );

  const scored = review.criteria.filter((criterion) => !criterion.supplemental);
  const resume = review.criteria.filter((criterion) => criterion.supplemental);

  return (
    <section className={styles.rubric} aria-label="Evaluation">
      <Overview review={review} />

      {scored.map((criterion) => (
        <Criterion key={criterion.id} criterion={criterion} quote={quote} />
      ))}

      {resume.map((criterion) => (
        <article key={criterion.id} className={styles.block}>
          <div className={styles.blockHead}>
            <h2>{criterion.name}</h2>
            <span className={styles.unscored}>Not scored</span>
          </div>
          {criterion.askedAs && <p className={styles.asked}>&ldquo;{criterion.askedAs}&rdquo;</p>}
          <div className={styles.quotes}>
            {criterion.evidence.map(quote)}
          </div>
        </article>
      ))}

      {!!review.strengthsHighlights?.length && (
        <article className={styles.block}>
          <div className={styles.blockHead}>
            <h2>In their own words</h2>
            <span className={styles.unscored}>Not scored</span>
          </div>
          <p className={styles.muted}>What they said about themselves and the work they chose to talk about.</p>
          <div className={styles.quotes}>
            {review.strengthsHighlights.map((item) => quote({ turnId: item.turnId, quote: item.quote }))}
          </div>
        </article>
      )}

      {review.responsiveness && (
        <details className={styles.more}>
          <summary>How quickly the interviewer replied</summary>
          <Responsiveness summary={review.responsiveness} />
        </details>
      )}
    </section>
  );
}

function Overview({ review }: { review: Review }) {
  const coverage = review.rubricCoverage;
  const status =
    review.reportStatus === "failed"
      ? "Grading failed after 3 tries. The points below are from the live call only, so read the transcript."
      : "Grading is still running. This page refreshes on its own.";

  return (
    <article className={styles.overview}>
      <p className={styles.summary}>{review.summary ?? status}</p>

      {coverage && coverage.total > 0 && (
        <>
          <p className={styles.tally}>
            <strong>{coverage.supported} of {coverage.total}</strong> rubric points shown
          </p>
          <div className={styles.bar} role="img"
            aria-label={`${coverage.supported} shown, ${coverage.partial} partly, ${coverage.incorrect} incorrect, ${coverage.unresolved} not shown`}>
            {(["supported", "partial", "incorrect", "unresolved"] as const).map((key) =>
              coverage[key] > 0 ? <span key={key} data-kind={key} style={{ flexGrow: coverage[key] }} /> : null,
            )}
          </div>
          <ul className={styles.key}>
            <li data-kind="supported">{coverage.supported} shown</li>
            <li data-kind="partial">{coverage.partial} partly</li>
            <li data-kind="incorrect">{coverage.incorrect} incorrect</li>
            <li data-kind="unresolved">{coverage.unresolved} not shown</li>
          </ul>
          {coverage.unresolved > 0 && (
            <p className={styles.muted}>
              &ldquo;Not shown&rdquo; is not a mark against the candidate. The topic may not have come up, so check the
              transcript before deciding.
            </p>
          )}
        </>
      )}

      {review.analysisModel && <p className={styles.model}>Graded by {review.analysisModel}</p>}
    </article>
  );
}

function Criterion({ criterion, quote }: { criterion: CriterionResult; quote: QuoteRenderer }) {
  const flags = [
    criterion.hintUsed && "Hint given",
    criterion.reframed && "Reworded for their background",
    criterion.skipped && "Skipped",
  ].filter(Boolean) as string[];

  return (
    <article className={styles.block}>
      <div className={styles.blockHead}>
        <h2>{criterion.name}</h2>
        <span className={styles.rating} data-rating={criterion.rating}>{RATINGS[criterion.rating]}</span>
      </div>
      {criterion.askedAs && <p className={styles.asked}>&ldquo;{criterion.askedAs}&rdquo;</p>}
      {flags.length > 0 && (
        <ul className={styles.flags}>
          {flags.map((flag) => <li key={flag}>{flag}</li>)}
        </ul>
      )}

      {criterion.points ? (
        <ul className={styles.points}>
          {criterion.points.map((point) => {
            const { kind, reason } = readPoint(point.result, point.reason);
            return (
              <li key={point.label} data-kind={kind}>
                <span className={styles.pointKind}>{POINT_LABELS[kind]}</span>
                <div>
                  <p className={styles.pointLabel}>{point.label}</p>
                  {reason && <p className={styles.reason}>{reason}</p>}
                  {point.evidence && quote(point.evidence)}
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <>
          <p className={styles.reason}>{criterion.reasoning}</p>
          <div className={styles.quotes}>
            {criterion.evidence.map(quote)}
          </div>
        </>
      )}

      {criterion.note && (
        <p className={styles.check}><strong>Worth checking:</strong> {criterion.note}</p>
      )}

      {!!criterion.advancedQuestions?.length && (
        <details className={styles.extra}>
          <summary>Harder follow-ups they were asked (not scored)</summary>
          <div className={styles.quotes}>
            {criterion.advancedQuestions.map((question) => quote({ turnId: question.turnId, quote: question.quote }))}
          </div>
        </details>
      )}
    </article>
  );
}
