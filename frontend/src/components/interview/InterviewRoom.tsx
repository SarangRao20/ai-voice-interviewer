import { useState } from "react";
import { LiveTape } from "@/components/voice/LiveTape";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import { useCountdown } from "@/hooks/useCountdown";
import type { Caption } from "@/lib/interviewCall";
import { formatClock } from "@/lib/time";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import styles from "./room.module.css";

const STATE_LABELS: Record<InterviewStatus, string> = {
  connecting: "Connecting you",
  speaking: "Interviewer is speaking",
  thinking: "Interviewer is thinking",
  listening: "Listening to you",
  ending: "Saving your interview",
};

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
  const { role, candidate, status, question, progress, caption, muted } = props;
  const remaining = useCountdown(props.seconds);
  const [captions, setCaptions] = useState(true);
  const total = Number(progress.split(" of ")[1] ?? 0);
  const current = Number(progress.match(/\d+/)?.[0] ?? 0);

  return (
    <div className={styles.room}>
      <header className={styles.topbar}>
        <p className={styles.title}>
          <strong>{role.title}</strong>
          <span>{progress || "Interview"}</span>
        </p>
        <div className={styles.clock}>
          <time aria-label="Time left">{formatClock(remaining)}</time>
          <ThemeToggle />
        </div>
        <span className={styles.progress} aria-hidden="true">
          {Array.from({ length: total }, (_, index) => (
            <i key={index} data-state={index + 1 < current ? "done" : index + 1 === current ? "now" : "next"} />
          ))}
        </span>
      </header>

      <main className={styles.stage}>
        {/* Keyed so each new question fades in. */}
        <h1 key={question} className={styles.question}>{question || "Joining the room…"}</h1>
        <p className={styles.said} aria-live="polite">
          {captions && caption?.speaker === "candidate" ? caption.text : ""}
        </p>
        <div className={styles.recording}>
          <p className={styles.state} data-status={status} role="status">{STATE_LABELS[status]}</p>
          <LiveTape
            above={status === "speaking" ? props.voiceLevel : undefined}
            below={muted ? 0 : props.micLevel}
            thinking={status === "thinking" || status === "connecting"}
            label="Live audio of the interview"
          />
          <p className={styles.you}>{muted ? "Your microphone is off" : candidate || "You"}</p>
        </div>
      </main>

      <footer className={styles.controls}>
        <p className={styles.hint}>Pauses are fine. You can interrupt, or ask to hear the question again.</p>
        <div className={styles.buttons}>
          <button aria-pressed={muted} onClick={() => props.onMute(!muted)}>{muted ? "Unmute" : "Mute"}</button>
          <button aria-pressed={captions} onClick={() => setCaptions(!captions)}>{captions ? "Hide captions" : "Show captions"}</button>
          <button className={styles.leave} disabled={status === "ending"} onClick={props.onEnd}>End interview</button>
        </div>
      </footer>
    </div>
  );
}
