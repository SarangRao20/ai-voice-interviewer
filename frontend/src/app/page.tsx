import Link from "next/link";
import { EvidenceDesk } from "@/components/review/EvidenceDesk";
import { sampleReview } from "@/lib/sample";
import styles from "./home.module.css";

export default function Home() {
  return (
    <main className={styles.page}>
      <nav>
        <strong>AI Voice Interviewer</strong>
        <Link href="/login">Recruiter sign in</Link>
      </nav>
      <h1>First-round voice interviews, with the evidence attached.</h1>
      <p>
        Click a quote to see where the candidate said it. This is sample data.{" "}
        <Link href="/recruiter">Set up an interview</Link>
      </p>
      <EvidenceDesk review={sampleReview} embedded />
    </main>
  );
}
