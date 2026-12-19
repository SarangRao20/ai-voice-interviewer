import { useState } from "react";
import { Camera, CameraOff, Captions, Chat, HangUp, Mic, MicOff } from "@/components/workspace/Icons";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import type { useCamera } from "@/hooks/useCamera";
import { useCountdown } from "@/hooks/useCountdown";
import type { Caption } from "@/lib/interviewCall";
import { formatClock } from "@/lib/time";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import { CallTile, initialsOf } from "./CallTile";
import styles from "./call.module.css";

const STATE_LABELS: Record<InterviewStatus, string> = {
  connecting: "Connecting…",
  speaking: "Speaking",
  thinking: "Thinking…",
  listening: "Listening",
  ending: "Saving your interview…",
};

interface Props {
  role: PublicRole;
  candidate: string;
  camera: ReturnType<typeof useCamera>;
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
  const { role, candidate, camera, status, question, progress, caption, muted } = props;
  const remaining = useCountdown(props.seconds);
  const [captions, setCaptions] = useState(true);
  const [panel, setPanel] = useState(true);
  const total = Number(progress.split(" of ")[1] ?? 0);
  const current = Number(progress.match(/\d+/)?.[0] ?? 0);

  return (
    <div className={styles.room}>
      <main className={styles.stage} data-panel={panel}>
        <div className={styles.tiles}>
          <CallTile
            tone="interviewer"
            name="AI interviewer"
            avatar="AI"
            status={STATE_LABELS[status]}
            level={() => (status === "speaking" ? props.voiceLevel() : 0)}
          />
          <CallTile
            tone="candidate"
            name={candidate ? `${candidate} (you)` : "You"}
            avatar={initialsOf(candidate)}
            stream={camera.stream}
            muted={muted}
            level={() => (muted ? 0 : props.micLevel)}
          />
          {captions && caption?.text && (
            <p className={styles.caption} aria-live="polite">
              <strong>{caption.speaker === "candidate" ? "You" : "Interviewer"}</strong>
              <span>{caption.text}</span>
            </p>
          )}
        </div>

        {panel && (
          <aside className={styles.panel} aria-label="Current question">
            <p className={styles.count}>{progress || "Getting ready"}</p>
            <span className={styles.progress} aria-hidden="true">
              {Array.from({ length: total }, (_, index) => (
                <i key={index} data-done={index < current} />
              ))}
            </span>
            {/* Keyed so each new question fades in. */}
            <h1 key={question}>{question || "Joining the room…"}</h1>
            <p className={styles.tips}>Pauses are fine. You can interrupt, or ask to hear the question again.</p>
          </aside>
        )}
      </main>

      <footer className={styles.bar}>
        <p className={styles.meeting}>
          <time aria-label="Time left">{formatClock(remaining)}</time>
          <span>{role.title} interview</span>
        </p>
        <div className={styles.controls}>
          <button data-off={muted} onClick={() => props.onMute(!muted)} aria-label={muted ? "Unmute" : "Mute"} title={muted ? "Unmute" : "Mute"}>
            {muted ? <MicOff /> : <Mic />}
          </button>
          <button data-off={!camera.stream} onClick={camera.toggle} aria-label={camera.stream ? "Turn camera off" : "Turn camera on"} title={camera.blocked ? "Camera is blocked. Allow it from the address bar." : "Only you see your camera"}>
            {camera.stream ? <Camera /> : <CameraOff />}
          </button>
          <button aria-pressed={captions} onClick={() => setCaptions(!captions)} aria-label="Captions" title="Captions">
            <Captions />
          </button>
          <button aria-pressed={panel} onClick={() => setPanel(!panel)} aria-label="Question panel" title="Question panel">
            <Chat />
          </button>
          <button className={styles.leave} disabled={status === "ending"} onClick={props.onEnd} aria-label="End interview" title="End interview">
            <HangUp />
          </button>
        </div>
        <ThemeToggle />
      </footer>
    </div>
  );
}
