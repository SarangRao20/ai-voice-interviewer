"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import styles from "@/app/home.module.css";

export function HeroMap() {
  const diagram = useRef<HTMLObjectElement>(null);
  const [paused, setPaused] = useState(false);

  function togglePlayback() {
    const svg = diagram.current?.contentDocument?.documentElement;
    if (!(svg && "pauseAnimations" in svg)) return;
    const canvas = svg as unknown as SVGSVGElement;
    if (paused) canvas.unpauseAnimations();
    else canvas.pauseAnimations();
    setPaused(!paused);
  }

  return (
    <figure className={styles.map}>
      <figcaption className={styles.mapBar}>
        <Link href="/architecture">System architecture ↗</Link>
        <button type="button" onClick={togglePlayback}>
          {paused ? "Resume animation" : "Pause animation"}
        </button>
      </figcaption>
      <div className={styles.viewport} tabIndex={0} role="region" aria-label="Scrollable interview system map">
        <object ref={diagram} tabIndex={-1} data="/system-architecture.svg#flow" type="image/svg+xml"
          aria-label="The live voice path through FastAPI, Gnani and Gemini, followed by the report path through PostgreSQL, Redis and Celery">
          <a href="/architecture">View the interview architecture</a>
        </object>
      </div>
    </figure>
  );
}
