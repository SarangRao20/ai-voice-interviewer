import { useState, type FormEvent } from "react";
import { postJson } from "@/lib/api";
import type { PublicRole } from "@/lib/types";
import styles from "./interview.module.css";

interface Props {
  token: string;
  role: PublicRole;
  onConsent: (interviewId: string, name: string) => void;
}

export function ConsentStep({ token, role, onConsent }: Props) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    const name = form.get("name");
    try {
      const started = await postJson<{ interview_id: string }>(`/api/public/roles/${encodeURIComponent(token)}/interviews`, {
        candidate_name: name,
        consent: true,
        email: form.get("email") ?? undefined,
      });
      onConsent(started.interview_id, String(name ?? ""));
    } catch (failure) {
      setError((failure as Error).message);
      setBusy(false);
    }
  }

  return (
    <form className={styles.consentForm} onSubmit={submit}>
      <h1>You will be speaking with an AI interviewer</h1>
      <ul>
        <li>
          {role.question_count} questions, up to {role.duration_minutes} minutes.
        </li>
        <li>Your microphone audio is streamed for transcription. The hiring team can review the saved transcript.</li>
        <li>The hiring team reviews your answers. A person makes the decision, not the AI.</li>
        <li>You can interrupt, ask for a question again, or stop at any time.</li>
      </ul>
      <label className={styles.field}>
        Your name
        <input name="name" autoComplete="name" required maxLength={80} defaultValue={role.candidate_name} />
      </label>
      {!role.candidate_name && (
        <label className={styles.field}>
          Your email
          <input name="email" type="email" autoComplete="email" required maxLength={200} />
        </label>
      )}
      <label className={styles.consent}>
        <input type="checkbox" required />
        I agree to share my microphone audio and be interviewed by an AI.
      </label>
      <p className={styles.error} role="alert">
        {error}
      </p>
      <button className={styles.primary} disabled={busy}>
        Agree and check my microphone
      </button>
    </form>
  );
}
