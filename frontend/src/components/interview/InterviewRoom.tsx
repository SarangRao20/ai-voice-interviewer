import { useState } from "react";
import { useCountdown } from "@/hooks/useCountdown";
import type { Caption } from "@/lib/interviewCall";
import { formatClock } from "@/lib/time";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import { InterviewerPresence } from "./InterviewerPresence";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import styles from "./room.module.css";

interface Props {
  role: PublicRole;
  candidate: string;
  micLevel: number;
  voiceLevel: () => number;
  seconds: number;
  status: InterviewStatus;
  question: string;
  progress: string;
  caption: Caption | null;
  muted: boolean;
  onMute: (muted: boolean) => void;
  onEnd: () => void;
}

export function InterviewRoom(props: Props) {
  const { role, candidate, micLevel, status, question, progress, caption, muted } = props;
  const remaining = useCountdown(props.seconds);
  const [captions, setCaptions] = useState(true);
  const initials = candidate
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className={styles.room}>
      <header className={styles.topbar}>
        <span className={styles.live}>{role.title} interview</span>
        <span className={styles.meta}>
          {progress && <span>{progress}</span>}
          <ThemeToggle /><time aria-label="Time left">{formatClock(remaining)}</time>
        </span>
      </header>

      <main className={styles.stage}>
        <div className={styles.primary}>
          <InterviewerPresence status={status} voiceLevel={props.voiceLevel} micLevel={muted ? 0 : micLevel} />
          {captions && caption && (
            <p className={styles.caption} data-speaker={caption.speaker} aria-live="polite">
              <span>{caption.speaker === "interviewer" ? "Interviewer" : "You"}</span>
              {caption.text}
            </p>
          )}
        </div>

        <aside className={styles.side}>
          <section className={styles.questionCard} aria-label="Current question">
            <p>Current question</p>
            <h1>{question || "The interviewer will introduce the interview."}</h1>
            <ul className={styles.tips}>
              <li>Take your time. A pause is fine.</li>
              <li>Say &ldquo;repeat the question&rdquo; whenever you need it.</li>
              <li>You can interrupt the interviewer by speaking.</li>
              <li>Answer in English, Hindi, or a mix.</li>
            </ul>
          </section>
          <section className={styles.you} aria-label="You">
            <span
              className={styles.avatar}
              style={{ "--mic": muted ? 0 : micLevel } as React.CSSProperties}
              aria-hidden="true"
            >
              {initials || "You"}
            </span>
            <span>
              {candidate || "You"} <span className={styles.muted}>(you)</span>
            </span>
            {muted && <span className={styles.mutedBadge}>Muted</span>}
          </section>
        </aside>
      </main>

      <footer className={styles.controls}>
        <button aria-pressed={muted} onClick={() => props.onMute(!muted)}>
          {muted ? "Unmute" : "Mute"}
        </button>
        <button aria-pressed={captions} onClick={() => setCaptions(!captions)}>
          Captions {captions ? "on" : "off"}
        </button>
        <button className={styles.leave} disabled={status === "ending"} onClick={props.onEnd}>
          End interview
        </button>
      </footer>
    </div>
  );
}
