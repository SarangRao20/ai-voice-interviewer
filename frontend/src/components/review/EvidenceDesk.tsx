"use client";

import { ArrowLeft } from "@/components/workspace/Icons";
import Link from "next/link";
import { useState } from "react";
import type { Evidence, Review } from "@/lib/types";
import { formatClock } from "@/lib/time";
import { SignOutButton } from "@/components/auth/SignOutButton";
import { DecisionBar } from "./DecisionBar";
import { Responsiveness } from "./Responsiveness";
import { RubricList } from "./RubricList";
import { Transcript } from "./Transcript";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import styles from "./review.module.css";

export function EvidenceDesk({ review }: { review: Review }) {
  const [selected, setSelected] = useState<Evidence | null>(null);

  function select(evidence: Evidence) {
    setSelected(evidence);
    document.getElementById(evidence.turnId)?.scrollIntoView({ block: "nearest" });
  }

  return (
    <div className={styles.desk}>
      <header>
          <div>
            <Link className={styles.back} href="/recruiter"><ArrowLeft /> Interviews</Link>
            <h1>{review.candidate}</h1>
            <p>
              {review.role}, {formatClock(review.durationSeconds)} interview.{review.email && ` ${review.email}`}
            </p>
            {review.score && (
              <p title="Share of the role's expected points shown in answers. Points that needed a follow-up count for three quarters. The range is an 80% credible interval.">
                <strong>Score {review.score.value} of 100.</strong> Likely between {review.score.low} and{" "}
                {review.score.high}, from {review.score.points} points assessed.
              </p>
            )}
            {review.responsiveness && <Responsiveness summary={review.responsiveness} />}
          </div>
          <div className={styles.tools}><ThemeToggle /><SignOutButton /></div>
      </header>
      <RubricList review={review} selected={selected} onSelect={select} />
      <Transcript turns={review.transcript} selected={selected} />
      {review.id && <DecisionBar id={review.id} saved={review.decision ?? null} />}
    </div>
  );
}
