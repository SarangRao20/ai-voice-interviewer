"use client";

import { useState } from "react";
import type { Evidence, Review } from "@/lib/types";
import { formatClock } from "@/lib/time";
import { SignOutButton } from "@/components/auth/SignOutButton";
import { DecisionBar } from "./DecisionBar";
import { Responsiveness } from "./Responsiveness";
import { RubricList } from "./RubricList";
import { Transcript } from "./Transcript";
import styles from "./review.module.css";

interface Props {
  review: Review;
  /** Shows only the rubric and transcript, for use inside another page. */
  embedded?: boolean;
}

export function EvidenceDesk({ review, embedded = false }: Props) {
  const [selected, setSelected] = useState<Evidence | null>(null);

  function select(evidence: Evidence) {
    setSelected(evidence);
    document.getElementById(evidence.turnId)?.scrollIntoView({ block: "nearest" });
  }

  return (
    <div className={embedded ? `${styles.desk} ${styles.embedded}` : styles.desk}>
      {!embedded && (
        <header>
          <div>
            <h1>{review.candidate}</h1>
            <p>
              {review.role}, {formatClock(review.durationSeconds)} interview.
            </p>
            {review.responsiveness && <Responsiveness summary={review.responsiveness} />}
          </div>
          <SignOutButton />
        </header>
      )}
      <RubricList review={review} selected={selected} onSelect={select} />
      <Transcript turns={review.transcript} selected={selected} />
      {!embedded && review.id && <DecisionBar id={review.id} saved={review.decision ?? null} />}
    </div>
  );
}
