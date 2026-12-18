import type { InterviewStatus } from "@/lib/types";
import styles from "./interview.module.css";

const LABELS: Record<InterviewStatus, string> = {
  listening: "Listening to you",
  thinking: "One moment",
  speaking: "Interviewer speaking. Start talking to interrupt.",
  connecting: "Connecting audio…",
  ending: "Ending interview…",
};

export function StatusLine({ status }: { status: InterviewStatus }) {
  return (
    <p className={styles.status} data-status={status} role="status">
      {LABELS[status]}
    </p>
  );
}
