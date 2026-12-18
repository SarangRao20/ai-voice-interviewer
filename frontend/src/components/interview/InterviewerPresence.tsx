import { useEffect, useRef } from "react";
import type { InterviewStatus } from "@/lib/types";
import styles from "./room.module.css";

const STATE_LABELS: Record<InterviewStatus, string> = {
  connecting: "Connecting",
  speaking: "Speaking",
  thinking: "Thinking",
  listening: "Listening",
  ending: "Ending",
};

interface Props {
  status: InterviewStatus;
  /** Loudness of the interviewer's own voice, read every frame. */
  voiceLevel: () => number;
  /** Loudness of the candidate's microphone. */
  micLevel: number;
}

/** The interviewer on screen: a calm shape that speaks with its own voice, leans in while
 * the candidate talks, and turns over slowly while it thinks. */
export function InterviewerPresence({ status, voiceLevel, micLevel }: Props) {
  const orb = useRef<HTMLDivElement>(null);
  const mic = useRef(micLevel);
  mic.current = micLevel;

  useEffect(() => {
    let voice = 0;
    let listen = 0;
    let frame = requestAnimationFrame(function tick() {
      // Smoothed so the shape breathes with speech instead of flickering with every syllable.
      voice += ((status === "speaking" ? voiceLevel() : 0) - voice) * 0.25;
      listen += ((status === "listening" ? mic.current : 0) - listen) * 0.15;
      orb.current?.style.setProperty("--voice", voice.toFixed(3));
      orb.current?.style.setProperty("--listen", listen.toFixed(3));
      frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [status, voiceLevel]);

  return (
    <section className={styles.interviewer} aria-label="AI interviewer">
      <div className={styles.orb} ref={orb} data-status={status} aria-hidden="true">
        <span className={styles.halo} />
        <span className={styles.core} />
        <span className={styles.ring} />
      </div>
      <div className={styles.nameplate}>
        <span>AI Interviewer</span>
        <span className={styles.state} data-status={status} role="status">
          {STATE_LABELS[status]}
        </span>
      </div>
    </section>
  );
}
