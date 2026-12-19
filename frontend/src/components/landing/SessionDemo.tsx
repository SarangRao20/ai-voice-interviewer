"use client";

import { useState } from "react";
import { formatClock } from "@/lib/time";
import { CRITERIA, LENGTH, TURNS, type Turn } from "./session";
import styles from "./session.module.css";

const BARS = 160;

// A fixed, speech-like shape: the same on the server and in the browser.
const TAPE = Array.from({ length: BARS }, (_, index) => {
  const time = ((index + 0.5) / BARS) * LENGTH;
  const turn = TURNS.findIndex((item) => time >= item.start && time <= item.end);
  const size = Math.abs(Math.sin(index * 1.7) * 0.6 + Math.sin(index * 0.53) * 0.4);
  return { time, turn, height: turn < 0 ? 0 : Math.round(18 + size * 82) };
});

function quoted(turn: number) {
  return CRITERIA.find((item) => item.turn === turn);
}

function isEvidence(time: number, index: number) {
  const item = quoted(index);
  if (!item) return false;
  const turn = TURNS[index];
  const from = turn.text.indexOf(item.quote) / turn.text.length;
  const to = from + item.quote.length / turn.text.length;
  const at = (time - turn.start) / (turn.end - turn.start);
  return at >= from && at <= to;
}

function Words({ turn, index }: { turn: Turn; index: number }) {
  const quote = quoted(index)?.quote;
  if (!quote) return turn.text;
  const [before, after] = turn.text.split(quote);
  return <>{before}<mark>{quote}</mark>{after}</>;
}

export function SessionDemo() {
  const [active, setActive] = useState(1);
  const asked = TURNS[active].who === "candidate" ? active - 1 : active;
  const answer = asked + 1;

  return (
    <div className={styles.session}>
      <div className={styles.tape} aria-hidden="true">
        {TAPE.map((bar, index) => (
          // A pointer shortcut; the rating buttons are the keyboard way in.
          <span
            key={index}
            className={styles.bar}
            data-who={TURNS[bar.turn]?.who}
            data-active={bar.turn >= asked && bar.turn <= answer}
            data-evidence={isEvidence(bar.time, bar.turn)}
            onClick={bar.turn < 0 ? undefined : () => setActive(bar.turn)}
            style={{ "--h": `${bar.height}%`, "--i": index } as React.CSSProperties}
          />
        ))}
      </div>
      <p className={styles.key}>
        <span data-who="interviewer">Interviewer above the line</span>
        <span data-who="candidate">Candidate below</span>
        <span data-who="evidence">Quoted in the review</span>
      </p>

      <div className={styles.detail}>
        <div className={styles.exchange} aria-live="polite">
          {[asked, answer].map((index) => (
            <div key={index} data-who={TURNS[index].who}>
              <time>{formatClock(TURNS[index].start)}</time>
              <p><Words turn={TURNS[index]} index={index} /></p>
            </div>
          ))}
        </div>

        <ul className={styles.ratings}>
          {CRITERIA.map((item) => (
            <li key={item.name}>
              <button type="button" aria-pressed={item.turn === answer} onClick={() => setActive(item.turn)}>
                <span className={styles.name}>{item.name}</span>
                <span className={styles.rating} data-rating={item.rating}>{item.label}</span>
                <span className={styles.reason}>{item.reason}</span>
                <span className={styles.quote}>“{item.quote}”</span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
