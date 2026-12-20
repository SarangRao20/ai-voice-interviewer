"use client";

import { useEffect, useState } from "react";
import {
  ROUTER_ROWS,
  SYSTEM_NODES,
  TOC_ITEMS,
  type FlowFilter,
  type RouterCategory,
  type SystemNodeId,
} from "./data";
import { SystemMapDiagram } from "./diagrams";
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
      { rootMargin: "-14% 0px -68% 0px", threshold: 0.01 },
    );
    for (const el of sections) observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <nav className={s.toc} aria-label="On this page">
      <p className={s.tocTitle}>Contents</p>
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

const FLOW_OPTIONS: Array<{ value: FlowFilter; label: string; dot?: string }> = [
  { value: "all", label: "All" },
  { value: "web", label: "Web", dot: "var(--muted)" },
  { value: "live", label: "Live call", dot: "var(--accent)" },
  { value: "adapter", label: "Q2+ adapter", dot: "var(--warn)" },
  { value: "report", label: "Reports", dot: "var(--partial-ink)" },
];

export function SystemMapSection() {
  const [flow, setFlow] = useState<FlowFilter>("all");
  const [selectedNode, setSelectedNode] = useState<SystemNodeId>("fastapi");
  const info = SYSTEM_NODES[selectedNode];

  return (
    <div className={s.mapShell}>
      <figure className={s.figure}>
        <div className={s.figBar}>
          <span className={s.figTitle}>Services, audio paths &amp; external providers</span>
          <div className={s.filterGroup} role="group" aria-label="Isolate system flow">
            {FLOW_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                aria-pressed={flow === option.value}
                className={flow === option.value ? `${s.filterBtn} ${s.filterBtnActive}` : s.filterBtn}
                onClick={() => setFlow(option.value)}
              >
                {option.dot && <span className={s.swatch} style={{ background: option.dot }} />}
                {option.label}
              </button>
            ))}
          </div>
        </div>
        <div className={s.scrollFrame} tabIndex={0} role="region" aria-label="Scrollable interactive system map">
          <SystemMapDiagram flow={flow} selectedNode={selectedNode} onSelectNode={setSelectedNode} />
        </div>
        <figcaption className={s.figFoot}>
          Click any box (or use Tab + Enter) to inspect its source files, limits, and failure recovery.
        </figcaption>
      </figure>

      <aside className={s.inspector} aria-live="polite" aria-label="Selected component details">
        <div className={s.inspectorHead}>
          <div>
            <span className={s.inspectorGroup}>{info.group}</span>
            <h3 className={s.inspectorTitle}>{info.name}</h3>
          </div>
          <div className={s.inspectorFiles}>
            {info.files.map((file) => (
              <code key={file}>{file}</code>
            ))}
          </div>
        </div>
        <dl className={s.inspectorGrid}>
          <div>
            <dt>Responsibility</dt>
            <dd>{info.role}</dd>
          </div>
          <div>
            <dt>Key limits</dt>
            <dd>{info.limits}</dd>
          </div>
          <div>
            <dt>On failure</dt>
            <dd>{info.failure}</dd>
          </div>
        </dl>
      </aside>
    </div>
  );
}

const ROUTER_FILTERS: Array<{ value: RouterCategory; label: string }> = [
  { value: "all", label: "All routes" },
  { value: "rules", label: "0 ms rules" },
  { value: "clarity", label: "Clarity & fairness" },
  { value: "core", label: "Core & explore" },
];

export function RouterTable() {
  const [filter, setFilter] = useState<RouterCategory>("all");
  const rows = filter === "all" ? ROUTER_ROWS : ROUTER_ROWS.filter((row) => row.category === filter);

  return (
    <>
      <div className={s.inlineFilters} role="group" aria-label="Filter routing rules">
        {ROUTER_FILTERS.map((opt) => (
          <button
            key={opt.value}
            type="button"
            aria-pressed={filter === opt.value}
            className={filter === opt.value ? `${s.filterBtn} ${s.filterBtnActive}` : s.filterBtn}
            onClick={() => setFilter(opt.value)}
          >
            {opt.label}
          </button>
        ))}
      </div>
      <div className={s.tableWrap} tabIndex={0} role="region" aria-label="Scrollable turn routing table">
        <table className={s.table}>
          <thead>
            <tr>
              <th>Candidate says</th>
              <th>Route</th>
              <th>Target</th>
              <th>Behavior</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.route}>
                <td className={s.spokenCell}>{row.said}</td>
                <td>
                  <span
                    className={`${s.routeTag} ${
                      row.tone === "live"
                        ? s.routeLive
                        : row.tone === "warn"
                          ? s.routeWarn
                          : s.routeNeutral
                    }`}
                  >
                    {row.route}
                  </span>
                </td>
                <td><code>{row.target}</code></td>
                <td>{row.outcome}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
