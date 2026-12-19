import Link from "next/link";
import { Suspense } from "react";
import { Evidence } from "@/components/landing/Evidence";
import { HeroCall } from "@/components/landing/HeroCall";
import { Reveal } from "@/components/landing/Reveal";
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
  { title: "Write the role", body: "Add the questions you would ask and what a strong answer should cover. The candidate never sees those notes." },
  { title: "Send one link", body: "The candidate talks to the interviewer in their browser. A thin answer gets a follow-up." },
  { title: "Read the evidence", body: "Each criterion comes back rated, with the candidate's own words behind it. You decide who moves on." },
];

const PROMISES = [
  { title: "Interrupt any time", body: "Start talking and the interviewer stops to listen." },
  { title: "Take a moment", body: "A pause to think is not treated as the end of an answer." },
  { title: "Speak naturally", body: "English, Hindi, or both. The interviewer replies in English." },
  { title: "A person decides", body: "The AI never advances or rejects anyone." },
];

export default function Home() {
  return (
    <main className={styles.page}>
      <nav className={styles.nav} aria-label="Main navigation">
        <Brand />
        <div>
          <Link className={styles.arch} href="/architecture">How it works</Link>
          <ThemeToggle />
          <Suspense fallback={<WorkspaceLink />}><AccountLink /></Suspense>
        </div>
      </nav>

      <header className={styles.hero}>
        <div>
          <h1>
            <span><i>Hear the</i></span> <span><i>answer.</i></span> <span><i>See why it</i></span> <span><i>was rated.</i></span>
          </h1>
          <p>An AI interviewer runs your first round by voice and follows up when an answer is thin. Every rating links back to what the candidate said.</p>
          <div className={styles.actions}>
            <Link className={styles.primary} href="/recruiter">Set up an interview</Link>
            <Link className={styles.secondary} href="/architecture">See how it works</Link>
          </div>
        </div>
        <HeroCall />
      </header>

      <Evidence />

      <Reveal className={styles.how}>
        <span className={styles.line} data-draw />
        <ol className={styles.steps}>
          {STEPS.map((step) => (
            <li key={step.title} data-reveal>
              <h2>{step.title}</h2>
              <p>{step.body}</p>
            </li>
          ))}
        </ol>
      </Reveal>

      <Reveal>
        <section className={styles.candidates}>
          <h2>What your candidates get</h2>
          <dl>
            {PROMISES.map((item) => (
              <div key={item.title} data-reveal>
                <dt>{item.title}</dt>
                <dd>{item.body}</dd>
              </div>
            ))}
          </dl>
        </section>
      </Reveal>

      <Reveal className={styles.closing}>
        <h2 data-reveal>Your next first round can run itself.</h2>
        <Link className={styles.primary} href="/recruiter" data-reveal>Set up an interview</Link>
      </Reveal>

      <footer className={styles.footer}>
        <Brand />
        <Link href="/architecture">Architecture and latency</Link>
      </footer>
    </main>
  );
}
