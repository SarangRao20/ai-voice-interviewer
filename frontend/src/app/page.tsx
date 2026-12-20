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

export default function Home() {
  return (
    <main className={styles.page}>
      <nav className={styles.nav} aria-label="Main navigation">
        <Brand />
        <div>
          <ThemeToggle />
          <Suspense fallback={<WorkspaceLink />}><AccountLink /></Suspense>
        </div>
      </nav>

      <VoicePreview
        action={<Link className={styles.primary} href="/recruiter">Set up an interview</Link>}
      >
        <h1>Hear the answer. <br />See the evidence.</h1>
        <p>A first-round AI voice interview, reviewed through the candidate’s own words.</p>
      </VoicePreview>

      <Evidence />

      <section className={styles.close} aria-labelledby="close">
        <h2 id="close">Try it with one of your own roles.</h2>
        <Link className={styles.primary} href="/recruiter">Set up an interview</Link>
      </section>

      <footer className={styles.footer}>
        <p>Candidates join from a link and are told the interviewer is an AI.</p>
        <Link href="/architecture">System architecture</Link>
      </footer>

    </main>
  );
}
