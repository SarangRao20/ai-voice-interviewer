import { useState } from "react";
import styles from "./review.module.css";

import { postJson } from "@/lib/api";
import type { HiringDecision } from "@/lib/types";

export function DecisionBar({ id, saved }: { id: string; saved: HiringDecision | null }) {
  const [note, setNote] = useState(saved?.note ?? "");
  const [decision, setDecision] = useState(saved);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function save(outcome: HiringDecision["outcome"]) {
    setBusy(true);
    setError("");
    try {
      setDecision(await postJson<HiringDecision>(`/api/reviews/${id}/decision`, { outcome, note: note.trim() }));
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <footer className={styles.decision}>
      <input
        aria-label="Reason for your decision"
        placeholder="Reason for your decision"
        maxLength={1000}
        disabled={busy}
        value={note}
        onChange={(event) => setNote(event.target.value)}
      />
      {(["Advance", "Reject"] as const).map((option) => (
        <button
          key={option}
          aria-pressed={decision?.outcome === option}
          disabled={busy || !note.trim()}
          onClick={() => save(option)}
        >
          {option}
        </button>
      ))}
      <p role="status">{error || (busy ? "Saving…" : decision && decision.note === note.trim() ? `Saved: ${decision.outcome}.` : "Choose a decision to save your reason.")}</p>
    </footer>
  );
}
