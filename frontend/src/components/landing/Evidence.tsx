"use client";

import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useEffect, useRef } from "react";
import { FINDINGS } from "./session";
import styles from "./evidence.module.css";

/** Scrolling marks each quote in the answer, and its rating arrives beside it. */
export function Evidence() {
  const section = useRef<HTMLElement>(null);

  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const media = gsap.matchMedia(section);
    media.add("(prefers-reduced-motion: no-preference)", () => {
      gsap.utils.toArray<HTMLElement>("[data-finding]").forEach((row) => {
        gsap
          .timeline({ scrollTrigger: { trigger: row, start: "top 78%", end: "top 42%", scrub: 0.6 } })
          .fromTo(row.querySelector("mark"), { backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%", ease: "none" })
          .from(row.querySelector("article"), { autoAlpha: 0, x: 60, rotate: 2, ease: "power2.out" }, "-=0.2");
      });
    });
    return () => media.revert();
  }, []);

  return (
    <section className={styles.evidence} ref={section} aria-labelledby="evidence">
      <header>
        <h2 id="evidence">No rating without a sentence behind it</h2>
        <p>A sample review. Each rating is tied to words the candidate actually said.</p>
      </header>
      <ol>
        {FINDINGS.map((finding) => (
          <li key={finding.criterion} data-finding>
            <div className={styles.turn}>
              <p className={styles.asked}>{finding.question}</p>
              <p className={styles.said}>
                {finding.before}
                <mark>{finding.quote}</mark>
                {finding.after}
              </p>
            </div>
            <article>
              <h3>{finding.criterion}</h3>
              <span data-rating={finding.rating}>{finding.label}</span>
              <p>{finding.reason}</p>
            </article>
          </li>
        ))}
      </ol>
    </section>
  );
}
