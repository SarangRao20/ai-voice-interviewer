import Link from "next/link";
import { Suspense } from "react";
import { VoiceStage } from "@/components/landing/VoiceStage";
import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import { apiGet } from "@/lib/server";
import styles from "./home.module.css";

function WorkspaceLink({ signedIn = false }: { signedIn?: boolean }) {
  return (
    <Link className={styles.account} href={signedIn ? "/recruiter" : "/login"}>
      {signedIn ? <><span className={styles.wide}>Open workspace</span><span className={styles.narrow}>Workspace</span></> : "Sign in"}
    </Link>
  );
}

async function AccountLink() {
  const response = await apiGet("/api/auth/me").catch(() => null);
  return <WorkspaceLink signedIn={response?.ok} />;
}

const STEPS = [
  { title: "Write the role", body: "Add the questions you would ask and what a strong answer should cover." },
  { title: "Send one link", body: "The candidate talks to the interviewer in their browser. Thin answers get a follow-up." },
  { title: "Read the evidence", body: "Each criterion comes back rated, with the candidate's own words behind the rating." },
];

export default function Home() {
  return (
    <main className={styles.page}>
      <nav className={styles.nav} aria-label="Main navigation">
        <Brand />
        <div>
          <ThemeToggle />
          <Link className={styles.arch} href="/architecture">How it works</Link>
          <Suspense fallback={<WorkspaceLink />}><AccountLink /></Suspense>
        </div>
      </nav>

      <header className={styles.hero}>
        <h1>First-round interviews, by voice.</h1>
        <div className={styles.lede}>
          <p>Send a candidate a link. An AI interviewer asks your questions, follows up when an answer is thin, and hands you ratings backed by quotes.</p>
          <Link className={styles.primary} href="/recruiter">Set up an interview</Link>
        </div>
      </header>

      <VoiceStage />

      <ol className={styles.steps}>
        {STEPS.map((step) => (
          <li key={step.title}>
            <h2>{step.title}</h2>
            <p>{step.body}</p>
          </li>
        ))}
      </ol>

      <footer className={styles.footer}>
        <Brand />
        <Link href="/architecture">Architecture and latency</Link>
      </footer>
    </main>
  );
}
