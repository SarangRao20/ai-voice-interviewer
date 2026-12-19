"use client";

import { useState, type FormEvent } from "react";
import { postJson } from "@/lib/api";
import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import styles from "./login.module.css";

type Mode = "login" | "register";

// A shared demo account, shown on purpose so reviewers can get in without signing up. Not a secret.
const DEMO = { email: "demo@interviewer.example.com", password: "demo-recruiter-2026" };

export function LoginForm() {
  const [mode, setMode] = useState<Mode>("login");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function switchTo(next: Mode) {
    setMode(next);
    setError("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await postJson(`/api/auth/${mode}`, Object.fromEntries(new FormData(event.currentTarget)));
      // Full navigation so the new session cookie is on the next request.
      // A client-side push was replaying the logged-out recruiter redirect.
      window.location.assign("/recruiter");
    } catch (failure) {
      setError((failure as Error).message);
      setBusy(false);
    }
  }

  const register = mode === "register";

  return (
    <main className={styles.page}>
      <header className={styles.top}><Brand /><ThemeToggle /></header>
      <div className={styles.split}>
        <form className={styles.form} onSubmit={submit}>
          <h1>{register ? "Create your account" : "Welcome back."}</h1>
          <p>{register ? "Set up roles and invite candidates to their first interview." : "Sign in to your hiring workspace."}</p>
          <div className={styles.modes} role="group" aria-label="Account access">
            <button type="button" disabled={busy} aria-pressed={!register} onClick={() => switchTo("login")}>Sign in</button>
            <button type="button" disabled={busy} aria-pressed={register} onClick={() => switchTo("register")}>Create account</button>
          </div>
          {register && (
            <label>
              Name
              <input name="name" autoComplete="name" required maxLength={80} />
            </label>
          )}
          <label>
            Work email
            <input name="email" type="email" autoComplete="email" placeholder="you@company.com" required />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete={register ? "new-password" : "current-password"}
              required
              minLength={8}
            />
          </label>
          {error && <p className={styles.error} role="alert">{error}</p>}
          <button className={styles.submit} type="submit" disabled={busy}>
            {busy ? "One moment…" : register ? "Create account" : "Sign in"}
          </button>
          <aside className={styles.demo}>
            <p><strong>Demo recruiter</strong></p>
            <p>Email: <code>{DEMO.email}</code></p>
            <p>Password: <code>{DEMO.password}</code></p>
            <p><strong>Candidates</strong> do not sign in. Copy a role&rsquo;s link from the workspace and open it in a private window.</p>
          </aside>
        </form>
      </div>
    </main>
  );
}
