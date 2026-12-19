import Link from "next/link";
import { Suspense } from "react";
import { Evidence } from "@/components/landing/Evidence";
import { HeroMap } from "@/components/landing/HeroMap";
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

      <header className={styles.hero}>
        <div className={styles.heroIntro}>
          <div>
            <h1>Hear the answer. See the evidence.</h1>
            <p>Run a first-round voice interview and review the candidate’s own words behind each finding.</p>
          </div>
          <Link className={styles.primary} href="/recruiter">Set up an interview</Link>
        </div>
        <HeroMap />
      </header>

      <Evidence />

    </main>
  );
}
