import { useState } from "react";
import { useCountdown } from "@/hooks/useCountdown";
import { formatClock } from "@/lib/time";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import { LevelMeter } from "./LevelMeter";
import { StatusLine } from "./StatusLine";
import styles from "./interview.module.css";

interface Props {
  role: PublicRole;
  level: number;
  seconds: number;
  status: InterviewStatus;
  question: string;
  progress: string;
  caption: string;
  onEnd: () => void;
}

export function InterviewRoom({ role, level, seconds, status, question, progress, caption, onEnd }: Props) {
  const remaining = useCountdown(seconds);
  const [captions, setCaptions] = useState(true);

  return (
    <div className={styles.room}>
      <header>
        <span>{role.title} interview</span>
        <time>{formatClock(remaining)} left</time>
      </header>

      <main>
        {progress && <p className={styles.progress}>{progress}</p>}
        <h1 className={styles.question}>{question || "Joining your interview"}</h1>
        <StatusLine status={status} />
        {captions && caption && <p className={styles.caption}>{caption}</p>}
      </main>

      <footer>
        <LevelMeter level={level} />
        <button aria-pressed={captions} onClick={() => setCaptions(!captions)}>
          Captions {captions ? "on" : "off"}
        </button>
        <button className={styles.end} disabled={status === "ending"} onClick={onEnd}>
          End interview
        </button>
      </footer>
    </div>
  );
}
