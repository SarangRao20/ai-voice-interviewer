import Link from "next/link";
import { Suspense } from "react";
import { Evidence } from "@/components/landing/Evidence";
import { VoicePreview } from "@/components/landing/VoicePreview";
import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import { apiGet } from "@/lib/server";
import styles from "./home.module.css";

function WorkspaceLink({ signedIn = false }: { signedIn?: boolean }) {
  return (
    <Link className={styles.account} href={signedIn ? "/recruiter" : "/login"}>
      {signedIn ? "Workspace" : "Sign in"}
    </Link>
  );
}

async function AccountLink() {
  const response = await apiGet("/api/auth/me").catch(() => null);
  return <WorkspaceLink signedIn={response?.ok} />;
}

const STEPS = [
  {
    title: "Describe the role",
    body: "Paste a job description. Roundzero drafts the questions and what a strong answer shows. You edit them and get a link to send.",
  },
  {
    title: "The candidate talks it through",
    body: "A spoken interview in the browser. It follows up when an answer is thin, moves on when time runs short, and picks up again after a refresh.",
  },
  {
    title: "Review the evidence",
    body: "Each point you asked for is marked shown, partly shown or not shown, with the candidate’s own words beside it. A person makes the call.",
  },
];

export default function Home() {
  return (
    <main className={styles.page}>
      <nav className={styles.nav} aria-label="Main navigation">
        <Brand />
        <div className={styles.links}>
          <a href="#how">How it works</a>
          <a href="#evidence">Sample review</a>
          <Link href="/architecture">Architecture</Link>
        </div>
        <div className={styles.end}>
          <ThemeToggle />
          <Suspense fallback={<WorkspaceLink />}><AccountLink /></Suspense>
        </div>
      </nav>

      <VoicePreview
        action={<Link className={styles.primary} href="/recruiter">Set up an interview</Link>}
      >
        <h1>First-round interviews, backed by what was said.</h1>
        <p>
          Roundzero runs a structured voice interview for any role, then gives your team a review where every
          rating points to the candidate’s own words.
        </p>
      </VoicePreview>

      <section id="how" className={styles.how} aria-labelledby="how-title">
        <h2 id="how-title">How it works</h2>
        <ol>
          {STEPS.map((step) => (
            <li key={step.title}>
              <h3>{step.title}</h3>
              <p>{step.body}</p>
            </li>
          ))}
        </ol>
      </section>

      <Evidence />

      <section className={styles.close} aria-labelledby="close">
        <div>
          <h2 id="close">Try it with one of your own roles.</h2>
          <p>Create a role, send yourself the link, and read the review a few minutes after you hang up.</p>
        </div>
        <Link className={styles.primary} href="/recruiter">Set up an interview</Link>
      </section>

      <footer className={styles.footer}>
        <Brand />
        <p>Candidates join from a link and are always told the interviewer is an AI.</p>
        <Link href="/architecture">How it is built</Link>
      </footer>
    </main>
  );
}
