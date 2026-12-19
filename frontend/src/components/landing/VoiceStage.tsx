"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./stage.module.css";

// Real follow-ups from the sample interview: the stage "speaks" them one word at a time.
const LINES = [
  "How did your service know what a user was allowed to do?",
  "If the token is still valid but the role is revoked, what happens on the next request?",
  "What does that lookup cost you, and what would you change?",
];
const WORD_MS = 240;
const LISTEN_MS = 1800;
const BARS = 72;

type Phase = { line: number; words: number; listening: boolean };

export function VoiceStage() {
  const stage = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [phase, setPhase] = useState<Phase>({ line: 0, words: 0, listening: false });
  const speaking = useRef(0);

  // The script: reveal words, then listen, then the next question.
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      // Without motion, show one whole question instead of speaking it.
      timer = setTimeout(() => setPhase({ line: 1, words: LINES[1].split(" ").length, listening: false }));
      return () => clearTimeout(timer);
    }
    let line = 0;
    let words = 0;
    const step = () => {
      const total = LINES[line].split(" ").length;
      if (words < total) {
        words += 1;
        speaking.current = 1;
        setPhase({ line, words, listening: false });
        timer = setTimeout(step, WORD_MS);
      } else {
        speaking.current = 0;
        setPhase({ line, words, listening: true });
        timer = setTimeout(() => {
          line = (line + 1) % LINES.length;
          words = 0;
          step();
        }, LISTEN_MS);
      }
    };
    timer = setTimeout(step, 700);
    return () => clearTimeout(timer);
  }, []);

  // The waveform: speech drives the bars, the pointer adds its own swell.
  useEffect(() => {
    const el = canvas.current;
    const box = stage.current;
    if (!el || !box) return;
    const ctx = el.getContext("2d");
    if (!ctx) return;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const pointer = { x: -1, strength: 0, target: 0 };
    let energy = 0;
    let rise = still ? 1 : 0;
    let frame = 0;

    const resize = () => {
      const ratio = window.devicePixelRatio || 1;
      el.width = el.clientWidth * ratio;
      el.height = el.clientHeight * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    };
    const move = (event: PointerEvent) => {
      const rect = box.getBoundingClientRect();
      pointer.x = (event.clientX - rect.left) / rect.width;
      pointer.target = 1;
      box.style.setProperty("--x", `${event.clientX - rect.left}px`);
      box.style.setProperty("--y", `${event.clientY - rect.top}px`);
    };
    const leave = () => { pointer.target = 0; };

    const draw = (time: number) => {
      const width = el.clientWidth;
      const height = el.clientHeight;
      const color = getComputedStyle(box).getPropertyValue("--signal").trim() || "#f5b54a";
      energy += ((still ? 0.6 : speaking.current) - energy) * 0.06;
      pointer.strength += (pointer.target - pointer.strength) * 0.08;
      rise = Math.min(1, rise + 0.012);

      ctx.clearRect(0, 0, width, height);
      ctx.fillStyle = color;
      const gap = width / BARS;
      const barWidth = Math.max(2, gap * 0.42);
      for (let i = 0; i < BARS; i++) {
        const u = i / (BARS - 1);
        const envelope = Math.sin(Math.PI * u) ** 0.8;
        const t = still ? 0 : time / 1000;
        const voice = (Math.sin(t * 7.3 + i * 0.55) * 0.5 + 0.5) * (Math.sin(t * 3.1 - i * 0.23) * 0.5 + 0.5);
        const near = pointer.x < 0 ? 0 : Math.exp(-(((u - pointer.x) / 0.08) ** 2)) * pointer.strength;
        const stagger = Math.min(1, Math.max(0, rise * 1.6 - u * 0.6));
        const level = (0.05 + envelope * (0.12 + voice * 0.78 * energy) + near * 0.55) * stagger;
        const barHeight = Math.max(barWidth, Math.min(1, level) * height * 0.92);
        ctx.globalAlpha = 0.35 + Math.min(1, level) * 0.65;
        ctx.beginPath();
        ctx.roundRect(i * gap + (gap - barWidth) / 2, (height - barHeight) / 2, barWidth, barHeight, barWidth / 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (!still) frame = requestAnimationFrame(draw);
    };

    resize();
    const observer = new ResizeObserver(() => { resize(); if (still) draw(0); });
    observer.observe(el);
    box.addEventListener("pointermove", move);
    box.addEventListener("pointerleave", leave);
    frame = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      box.removeEventListener("pointermove", move);
      box.removeEventListener("pointerleave", leave);
    };
  }, []);

  const words = LINES[phase.line].split(" ");
  return (
    <div className={styles.stage} ref={stage}>
      <div className={styles.glow} aria-hidden="true" />
      <p className={styles.state} aria-hidden="true">
        <span className={phase.listening ? styles.listening : styles.asking} />
        {phase.listening ? "Listening" : `Asking question ${phase.line + 1}`}
      </p>
      <canvas ref={canvas} className={styles.wave} aria-hidden="true" />
      <p className={styles.line} aria-label={`Example question: ${LINES[phase.line]}`}>
        {words.map((word, i) => (
          <span key={`${phase.line}-${i}`} className={i < phase.words ? styles.said : undefined}>{word} </span>
        ))}
      </p>
    </div>
  );
}
