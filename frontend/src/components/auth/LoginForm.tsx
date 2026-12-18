"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { postJson } from "@/lib/api";
import styles from "./login.module.css";

type Mode = "login" | "register";

export function LoginForm() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("login");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await postJson(`/api/auth/${mode}`, Object.fromEntries(new FormData(event.currentTarget)));
      router.push("/recruiter");
    } catch (failure) {
      setError((failure as Error).message);
      setBusy(false);
    }
  }

  const action = mode === "login" ? "Sign in" : "Create account";

  return (
    <main className={styles.page}>
      <form className={styles.form} onSubmit={submit}>
        <h1>{action}</h1>
        <p>For the hiring team. Candidates only need their interview link.</p>
        {mode === "register" && (
          <label>
            Name
            <input name="name" autoComplete="name" required maxLength={80} />
          </label>
        )}
        <label>
          Work email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            required
            minLength={8}
          />
        </label>
        <p className={styles.error} role="alert">
          {error}
        </p>
        <button className={styles.submit} disabled={busy}>
          {action}
        </button>
        <button type="button" className={styles.switch} onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "New here? Create an account" : "Have an account? Sign in"}
        </button>
      </form>
    </main>
  );
}
