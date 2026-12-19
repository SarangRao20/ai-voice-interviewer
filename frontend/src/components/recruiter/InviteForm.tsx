"use client";

import { useState, type FormEvent } from "react";
import { postJson } from "@/lib/api";
import { CopyLink } from "./CopyLink";
import styles from "./recruiter.module.css";

interface Invite {
  path: string;
  sent: boolean;
}

export function InviteForm({ roleId }: { roleId: number }) {
  const [invite, setInvite] = useState<(Invite & { email: string }) | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form)) as { candidate_name: string; email: string };
    setBusy(true);
    setError("");
    try {
      setInvite({ ...(await postJson<Invite>(`/api/roles/${roleId}/invites`, body)), email: body.email });
      form.reset();
    } catch (failure) {
      setError((failure as Error).message);
    }
    setBusy(false);
  }

  return (
    <details className={styles.invite}>
      <summary>Invite a candidate by email</summary>
      <form onSubmit={submit}>
        <input name="candidate_name" placeholder="Candidate name" aria-label="Candidate name" required maxLength={80} />
        <input name="email" type="email" placeholder="Email" aria-label="Candidate email" required maxLength={200} />
        <button type="submit" disabled={busy}>{busy ? "Sending…" : "Send invite"}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {invite && (
        <div role="status">
          <p>{invite.sent ? `Invite sent to ${invite.email}.` : "No email was sent. Share this single-use link yourself."}</p>
          <CopyLink key={invite.path} path={invite.path} />
        </div>
      )}
    </details>
  );
}
