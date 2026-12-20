"use client";

import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useEffect, useRef } from "react";
import { FINDINGS } from "./session";
import styles from "./evidence.module.css";

/** A sample review. Scrolling draws the highlighter over the words each rating rests on. */
export function Evidence() {
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const media = gsap.matchMedia(section);
    media.add("(prefers-reduced-motion: no-preference)", () => {
      gsap.utils.toArray<HTMLElement>("mark").forEach((mark) => {
        gsap.fromTo(mark, { backgroundSize: "0% 100%" }, {
          backgroundSize: "100% 100%",
          ease: "none",
          scrollTrigger: { trigger: mark, start: "top 90%", end: "clamp(top 60%)", scrub: 0.35 },
        });
      });
    });
    return () => media.revert();
  }, []);

  return (
    <section id="evidence" className={styles.evidence} ref={section} aria-labelledby="evidence-title">
      <header>
        <h2 id="evidence-title">Every rating shows its source</h2>
        <p>A sample review for a backend role.</p>
      </header>
      <ol>
        {FINDINGS.map((finding) => (
          <li key={finding.criterion}>
            <div className={styles.verdict}>
              <h3>{finding.criterion}</h3>
              <span data-rating={finding.rating}>{finding.label}</span>
            </div>
            <div>
              <p className={styles.asked}>{finding.question}</p>
              <p className={styles.said}>
                {finding.before}
                <mark>{finding.quote}</mark>
                {finding.after}
              </p>
              <p className={styles.reason}>{finding.reason}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
