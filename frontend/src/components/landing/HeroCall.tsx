"use client";

import { gsap } from "gsap";
import { useEffect, useRef, useState } from "react";
import { AiBlob } from "@/components/interview/AiBlob";
import type { InterviewStatus } from "@/lib/types";
import { ANSWER, QUESTION } from "./session";
import styles from "./hero.module.css";

// A speech-like loudness, so the face moves as it would on a real call.
const speech = () => {
  const t = performance.now() / 1000;
  return 0.15 + 0.55 * Math.abs(Math.sin(t * 7) * Math.sin(t * 2.3));
};

function Words({ text }: { text: string }) {
  return text.split(" ").map((word, index) => <span key={index}>{word} </span>);
}

/** A few seconds of an interview, playing on a loop: the question, then the answer. */
export function HeroCall() {
  const card = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<InterviewStatus>("speaking");

  useEffect(() => {
    const media = gsap.matchMedia(card);
    media.add("(prefers-reduced-motion: no-preference)", () => {
      gsap
        .timeline({ repeat: -1, repeatDelay: 0.4 })
        .set("[data-line] span", { opacity: 0 })
        .set("[data-line=answer]", { autoAlpha: 0, y: 16 })
        .call(setStatus, ["speaking"])
        .to("[data-line=question] span", { opacity: 1, duration: 0.01, stagger: 0.22 }, 0.5)
        .call(setStatus, ["listening"], "+=0.5")
        .to("[data-line=answer]", { autoAlpha: 1, y: 0, duration: 0.5, ease: "power3.out" }, "+=0.5")
        .to("[data-line=answer] span", { opacity: 1, duration: 0.01, stagger: 0.19 }, "<")
        .call(setStatus, ["thinking"], "+=0.6")
        .to("[data-line]", { opacity: 0, duration: 0.4 }, "+=1.8")
        .set("[data-line=question]", { opacity: 1 });
    });
    return () => media.revert();
  }, []);

  return (
    <div className={styles.card} ref={card} aria-label={`Example. The interviewer asks: ${QUESTION}`} role="img">
      <div className={styles.face}>
        <AiBlob status={status} voiceLevel={speech} />
      </div>
      <p className={styles.state}>{status === "speaking" ? "Asking" : status === "listening" ? "Listening" : "Thinking"}</p>
      <p className={styles.question} data-line="question">
        <Words text={QUESTION} />
      </p>
      <p className={styles.answer} data-line="answer">
        <Words text={ANSWER} />
      </p>
    </div>
  );
}
