"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useCamera } from "@/hooks/useCamera";
import { useMicrophone } from "@/hooks/useMicrophone";
import { openInterviewCall, type Caption } from "@/lib/interviewCall";
import type { InterviewStatus, PublicRole } from "@/lib/types";
import { ConsentStep } from "./ConsentStep";
import { InterviewRoom } from "./InterviewRoom";
import { MicCheckStep } from "./MicCheckStep";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import styles from "./interview.module.css";

type Step = "restoring" | "consent" | "mic-check" | "live" | "done";

export function InterviewFlow({ token, role }: { token: string; role: PublicRole }) {
  const [step, setStep] = useState<Step>("restoring");
  const [interviewId, setInterviewId] = useState<string | null>(null);
  const storageKey = `interview:${token}`;
  const [seconds, setSeconds] = useState(role.duration_minutes * 60);
  const microphone = useMicrophone();
  const camera = useCamera();

  const call = useRef<ReturnType<typeof openInterviewCall> | null>(null);
  const [status, setStatus] = useState<InterviewStatus>("connecting");
  const [question, setQuestion] = useState("");
  const [progress, setProgress] = useState("");
  const [caption, setCaption] = useState<Caption | null>(null);
  const [muted, setMuted] = useState(false);
  const [candidate, setCandidate] = useState("");
  const voiceLevel = useCallback(() => call.current?.outputLevel() ?? 0, []);
  const [error, setError] = useState("");
  useEffect(() => () => call.current?.close(), []);

  useEffect(() => {
    const id = sessionStorage.getItem(storageKey);
    const controller = new AbortController();
    async function restore() {
      if (!id) {
        if (role.used) setError("This invite link has already been used. Ask the hiring team for a new one.");
        setStep(role.used ? "done" : "consent");
        return;
      }
      const res = await fetch(`/api/public/roles/${encodeURIComponent(token)}/interviews/${id}`, { signal: controller.signal });
      if (res.status === 404) {
        sessionStorage.removeItem(storageKey);
        setStep("consent");
        return;
      }
      if (!res.ok) throw new Error("Could not restore interview");
      const { status } = await res.json();
      if (status === "ended") {
        sessionStorage.removeItem(storageKey);
        setStep("done");
      } else {
        setInterviewId(id);
        setCandidate(sessionStorage.getItem(`${storageKey}:name`) ?? "");
        setStep("mic-check");
      }
    }
    restore().catch(() => {
      if (!controller.signal.aborted) {
        setError("Could not restore the interview. Refresh to try again.");
        setStep("done");
      }
    });
    return () => controller.abort();
  }, [storageKey, token, role.used]);

  function consented(interviewId: string, name: string) {
    sessionStorage.setItem(storageKey, interviewId);
    sessionStorage.setItem(`${storageKey}:name`, name);
    setCandidate(name);
    setInterviewId(interviewId);
    setStep("mic-check");
  }

  function finish(reason = "") {
    if (!reason) {
      sessionStorage.removeItem(storageKey);
      sessionStorage.removeItem(`${storageKey}:name`);
    }
    microphone.stop();
    camera.stop();
    setError(reason);
    setStep("done");
  }

  function end() {
    if (call.current) call.current.end();
    else finish("You left before the call connected.");
  }

  async function join() {
    const input = microphone.input.current;
    if (!interviewId || !input) return;
    setStep("live");
    try {
      await input.context.resume();
      await input.context.audioWorklet.addModule("/microphone.js");
      if (microphone.input.current !== input) return;
      call.current = openInterviewCall(interviewId, input.context, input.source, {
        clock: setSeconds,
        status: setStatus,
        question(text, index, total, stage) {
          setQuestion(text);
          if (stage === "wrapUp") setProgress("Final thoughts");
          else if (stage === "explore") setProgress("Your experience");
          else setProgress(index ? `Question ${index} of ${total}` : "Introduction");
        },
        caption: setCaption,
        finish,
      });
    } catch {
      finish("Could not start the audio connection. Check your microphone and connection.");
    }
  }

  if (step === "live") {
    return (
      <InterviewRoom
        role={role}
        candidate={candidate}
        camera={camera}
        seconds={seconds}
        micLevel={microphone.level}
        voiceLevel={voiceLevel}
        status={status}
        question={question}
        progress={progress}
        caption={caption}
        muted={muted}
        onMute={(value) => {
          setMuted(value);
          call.current?.setMuted(value);
        }}
        onEnd={end}
        onSignal={(message) => call.current?.signal(message)}
      />
    );
  }

  return (
    <main className={styles.lobby}>
      <header className={styles.top}><p>{role.title} interview</p><ThemeToggle /></header>
      {step === "restoring" && <p className={styles.narrow} role="status">Opening interview…</p>}
      {step === "consent" && <ConsentStep token={token} role={role} onConsent={consented} />}
      {step === "mic-check" && <MicCheckStep microphone={microphone} camera={camera} name={candidate} onJoin={join} />}
      {step === "done" && (
        <div className={styles.narrow}>
          <h1>{role.used && !interviewId ? "Link already used" : error ? "Call disconnected" : "Interview complete"}</h1>
          {error && !role.used && <button onClick={() => location.reload()}>Reconnect</button>}
          <p>{error || "Thank you for your time. You can close this tab."}</p>
        </div>
      )}
    </main>
  );
}
