"use client";

import { useEffect, useState } from "react";
import { OVERVIEW_NODES, TOC_ITEMS, type OverviewNodeId } from "./data";
import { OverviewDiagram } from "./diagrams";
import s from "./architecture.module.css";

export function ArchitectureToc() {
  const [active, setActive] = useState<string>(TOC_ITEMS[0].id);

  useEffect(() => {
    const sections = TOC_ITEMS.map((item) => document.getElementById(item.id)).filter(
      (el): el is HTMLElement => el !== null,
    );
    if (!sections.length) return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]) setActive(visible[0].target.id);
      },
      { rootMargin: "-15% 0px -65% 0px", threshold: 0.01 },
    );
    for (const el of sections) observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <nav className={s.toc} aria-label="On this page">
      <ul className={s.tocList}>
        {TOC_ITEMS.map((item) => {
          const isCurrent = active === item.id;
          return (
            <li key={item.id}>
              <a
                href={`#${item.id}`}
                aria-current={isCurrent ? "location" : undefined}
                className={isCurrent ? `${s.tocLink} ${s.tocLinkActive}` : s.tocLink}
              >
                {item.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

export function InteractiveOverview() {
  const [selected, setSelected] = useState<OverviewNodeId>("server");
  const info = OVERVIEW_NODES[selected];

  return (
    <div>
      <OverviewDiagram selected={selected} onSelect={setSelected} />
      <p className={s.caption}>
        Everything except speech and language models runs on one server. Click a box to see what it does and what happens if it fails.
      </p>
      <aside className={s.inspector} aria-live="polite" aria-label="Selected box details">
        <p className={s.inspectorTitle}>{info.name}</p>
        <p>{info.does}</p>
        <p className={s.inspectorFile}><code>{info.file}</code></p>
        <p><strong>If it fails:</strong> {info.ifFails}</p>
      </aside>
    </div>
  );
}
