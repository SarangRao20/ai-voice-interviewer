"use client";

import { gsap } from "gsap";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { AiBlob } from "@/components/interview/AiBlob";
import styles from "@/app/home.module.css";

// Peak heights from the sample, so playback can start without decoding the whole file.
const waveform = [11, 17, 17, 20, 18, 12, 14, 15, 12, 19, 22, 17, 14, 17, 17, 17, 7, 19, 16, 14, 14, 12, 18, 20, 16, 15, 11, 10, 9, 5, 5, 4, 4, 4, 7, 16, 15, 17, 15, 20, 26, 9, 13, 13, 12, 15, 15, 16, 20, 16, 8, 12, 18, 17, 15, 14, 14, 15, 15, 10, 17, 13, 11, 5];

// The pause between the two sentences sits just before the middle of the recording.
const SENTENCES = [
  { text: "“You mentioned working on the payments service.", at: 0 },
  { text: "Could you walk me through one change you made there?”", at: 0.54 },
];

/** The first screen: the interviewer itself, what it sounds like, and what it is for. */
export function VoicePreview({ children, action }: { children: ReactNode; action: ReactNode }) {
  const preview = useRef<HTMLDivElement>(null);
  const audio = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const player = audio.current!;
    const media = gsap.matchMedia(preview);
    media.add("(prefers-reduced-motion: no-preference)", () => {
      gsap.timeline({ defaults: { ease: "power3.out" } })
        .from("[data-avatar]", { y: 18, opacity: 0, duration: 0.9 })
        .from("[data-rise]", { y: 14, opacity: 0, stagger: 0.09, duration: 0.6 }, 0.15);

      // Each word of the caption firms up as it is said. At rest the caption is fully readable.
      const speech = gsap.timeline({ paused: true });
      speech.set("[data-sentence] span", { opacity: 0.25 }, 0);
      SENTENCES.forEach(({ at }, index) => {
        speech.to(`[data-sentence="${index}"] span`, { opacity: 1, duration: 0.03, stagger: { amount: 0.4 } }, at);
      });
      speech.to("[data-wave]", { "--played": "100%", ease: "none", duration: 1 }, 0);

      function sync() {
        speech.progress(player.duration ? player.currentTime / player.duration : 0);
      }
      function start() {
        gsap.ticker.add(sync);
      }
      function stop() {
        gsap.ticker.remove(sync);
        sync();
      }
      player.addEventListener("playing", start);
      player.addEventListener("pause", stop);
      player.addEventListener("ended", stop);
      if (!player.paused) start();
      return () => {
        gsap.ticker.remove(sync);
        player.removeEventListener("playing", start);
        player.removeEventListener("pause", stop);
        player.removeEventListener("ended", stop);
      };
    });
    return () => media.revert();
  }, []);

  async function toggle() {
    const player = audio.current;
    if (!player) return;
    if (!player.paused) return player.pause();
    setFailed(false);
    try {
      await player.play();
    } catch {
      setFailed(true);
    }
  }

  function voiceLevel() {
    const player = audio.current;
    if (!player || player.paused || !player.duration) return 0;
    const index = Math.floor(player.currentTime / player.duration * waveform.length);
    return (waveform[index] ?? 0) / 26;
  }

  return (
    <header ref={preview} className={styles.hero}>
      <div className={styles.copy}>
        <div data-rise>{children}</div>
        <div className={styles.actions} data-rise>
          {action}
          <button className={styles.listen} onClick={toggle} aria-pressed={playing}>
            <span className={styles.icon} data-playing={playing} aria-hidden="true" />
            {playing ? "Pause" : "Hear it ask"}
            <span className={styles.wave} data-wave aria-hidden="true">
              {waveform.filter((_, index) => index % 3 === 0).map((height, index) => (
                <i key={index} style={{ height: height * 0.8 }} />
              ))}
            </span>
          </button>
        </div>
      </div>
      {/* The call screen as a candidate sees it, with the interviewer asking a follow-up. */}
      <figure className={styles.call} data-avatar>
        <figcaption className={styles.callBar}>
          <span>Backend Engineer interview</span>
          <span className={styles.callState} data-speaking={playing}>{playing ? "Speaking" : "Listening"}</span>
        </figcaption>
        <div className={styles.avatar}>
          <AiBlob status={playing ? "speaking" : "listening"} voiceLevel={voiceLevel} />
        </div>
        <blockquote className={styles.caption}>
          {SENTENCES.map(({ text }, index) => (
            <span key={index} data-sentence={index}>
              {text.split(" ").map((word, at) => <span key={at}>{word} </span>)}
            </span>
          ))}
        </blockquote>
        <p className={styles.callMeta}>Follow-up on the candidate’s resume · 6:40 left</p>
      </figure>
      {failed && <p role="alert">Couldn’t play the sample. Please try again.</p>}
      <audio
        ref={audio}
        preload="none"
        src="/interviewer-sample.mp3"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
      />
    </header>
  );
}
