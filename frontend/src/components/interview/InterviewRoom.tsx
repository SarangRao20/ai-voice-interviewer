import { useState } from "react";
import { useCountdown } from "@/hooks/useCountdown";
import type { Caption } from "@/lib/interviewCall";
import { formatClock } from "@/lib/time";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import { InterviewerPresence } from "./InterviewerPresence";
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

  const total = Number(progress.split(" of ")[1] ?? 0);
  const current = Number(progress.match(/\d+/)?.[0] ?? 0);

  return (
    <div className={styles.room}>
      <header className={styles.topbar}>
        <span className={styles.live}>{role.title} interview</span>
        <span className={styles.progress} role="img" aria-label={progress || "Starting"}>
          {Array.from({ length: total }, (_, index) => (
            <i key={index} data-state={index + 1 < current ? "done" : index + 1 === current ? "now" : "next"} />
          ))}
        </span>
        <time aria-label="Time left">{formatClock(remaining)}</time>
      </header>

      <main className={styles.stage}>
        <InterviewerPresence status={status} voiceLevel={props.voiceLevel} micLevel={muted ? 0 : micLevel} />
        {/* Keyed so each new question fades in. */}
        <h1 key={question} className={styles.question}>{question || "Joining the room…"}</h1>
        <p className={styles.said} aria-live="polite">
          {captions && caption?.speaker === "candidate" ? caption.text : ""}
        </p>
      </main>

      <footer className={styles.controls}>
        <span className={styles.you}>
          <span className={styles.avatar} style={{ "--mic": muted ? 0 : micLevel } as React.CSSProperties} aria-hidden="true">
            {initials || "You"}
          </span>
          <span>{candidate || "You"}</span>
        </span>
        <span className={styles.buttons}>
          <button aria-pressed={muted} onClick={() => props.onMute(!muted)}>{muted ? "Unmute" : "Mute"}</button>
          <button aria-pressed={captions} onClick={() => setCaptions(!captions)}>Captions</button>
          <button className={styles.leave} disabled={status === "ending"} onClick={props.onEnd}>End interview</button>
        </span>
        <span className={styles.hint}>You can interrupt, or ask to hear it again.</span>
      </footer>
    </div>
  );
}
