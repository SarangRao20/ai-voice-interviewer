"use client";

import type { ReactNode } from "react";
import type { OverviewNodeId } from "./data";
import s from "./architecture.module.css";

function LineLegend() {
  return (
    <div className={s.lineLegend} aria-hidden="true">
      <span className={s.legendItem}>
        <svg width="28" height="10" viewBox="0 0 28 10">
          <line x1="0" y1="5" x2="28" y2="5" className={s.connectorSolid} />
        </svg>
        During the call
      </span>
      <span className={s.legendItem}>
        <svg width="28" height="10" viewBox="0 0 28 10">
          <line x1="0" y1="5" x2="28" y2="5" className={s.connectorDashed} />
        </svg>
        After the call / in the background
      </span>
    </div>
  );
}

function FlowArrow({ dashed = false, accent = false, down = false }: { dashed?: boolean; accent?: boolean; down?: boolean }) {
  const cls = accent ? s.connectorAccent : dashed ? s.connectorDashed : s.connectorSolid;
  if (down) {
    return (
      <span className={s.arrowDown} aria-hidden="true">
        <svg width="14" height="24" viewBox="0 0 14 24">
          <line x1="7" y1="0" x2="7" y2="18" className={cls} />
          <path d="M2 14 L7 22 L12 14" className={accent ? s.arrowHeadAccent : dashed ? s.arrowHeadDashed : s.arrowHead} />
        </svg>
      </span>
    );
  }
  return (
    <span className={s.arrowRight} aria-hidden="true">
      <svg width="24" height="14" viewBox="0 0 24 14">
        <line x1="0" y1="7" x2="18" y2="7" className={cls} />
        <path d="M14 2 L22 7 L14 12" className={accent ? s.arrowHeadAccent : dashed ? s.arrowHeadDashed : s.arrowHead} />
      </svg>
    </span>
  );
}

function NodeButton({
  id,
  title,
  sub,
  selected,
  onSelect,
  dashed = false,
}: {
  id: OverviewNodeId;
  title: string;
  sub?: string;
  selected: OverviewNodeId;
  onSelect: (id: OverviewNodeId) => void;
  dashed?: boolean;
}) {
  const active = selected === id;
  return (
    <button
      type="button"
      className={`${s.dBox} ${s.dNodeBtn} ${active ? s.dNodeSelected : ""} ${dashed ? s.dBoxDashed : ""}`}
      aria-pressed={active}
      onClick={() => onSelect(id)}
    >
      <span className={s.dBoxTitle}>{title}</span>
      {sub && <span className={s.dBoxSub}>{sub}</span>}
    </button>
  );
}

function EdgeChip({ text, dashed = false }: { text: string; dashed?: boolean }) {
  return (
    <div className={s.edgeSlot} aria-hidden="true">
      <span className={dashed ? s.edgeLineDashed : s.edgeLineSolid} />
      <span className={s.edgeChip}>{text}</span>
    </div>
  );
}

export function OverviewDiagram({
  selected,
  onSelect,
}: {
  selected: OverviewNodeId;
  onSelect: (id: OverviewNodeId) => void;
}) {
  return (
    <div
      className={s.diagramWrap}
      role="img"
      aria-label="Candidate and recruiter browsers connect through Caddy to the web app and interview server, which talks to Gnani speech services, language models, Postgres, Redis, and the background grading worker."
    >
      <LineLegend />

      <div className={s.overviewGrid}>
        {/* Column 1: Browsers */}
        <div className={s.ovCol}>
          <p className={s.ovColLabel}>Browsers</p>
          <NodeButton id="candidate" title="Candidate's browser" sub="Mic and speaker" selected={selected} onSelect={onSelect} />
          <NodeButton id="recruiter" title="Recruiter's browser" sub="Roles and reviews" selected={selected} onSelect={onSelect} />
        </div>

        {/* Connector column 1 -> 2 */}
        <div className={s.ovEdges}>
          <EdgeChip text="audio and replies" />
        </div>

        {/* Column 2: Our server */}
        <div className={s.ovServer}>
          <p className={s.ovColLabel}>Our server</p>
          <div className={s.ovServerTop}>
            <NodeButton id="caddy" title="Caddy" sub="HTTPS proxy" selected={selected} onSelect={onSelect} />
            <FlowArrow />
            <div className={s.ovPair}>
              <NodeButton id="web" title="Web app" sub="Next.js" selected={selected} onSelect={onSelect} />
              <NodeButton id="server" title="Interview server" sub="FastAPI + ADK" selected={selected} onSelect={onSelect} />
            </div>
          </div>

          <div className={s.ovMidLabels} aria-hidden="true">
            <span className={s.edgeChip}>saves every turn</span>
            <span className={s.edgeChip}>after the call</span>
          </div>

          <div className={s.ovServerBottom}>
            <NodeButton id="postgres" title="Postgres" sub="Saved turns" selected={selected} onSelect={onSelect} />
            <FlowArrow dashed />
            <NodeButton id="redis" title="Redis" sub="Queue" selected={selected} onSelect={onSelect} dashed />
            <FlowArrow dashed />
            <NodeButton id="worker" title="Grading worker" sub="Celery" selected={selected} onSelect={onSelect} dashed />
          </div>
          <p className={s.ovReturnNote} aria-hidden="true">
            <span className={s.dashedInline} /> Grading worker calls models and saves ratings back to Postgres.
          </p>
        </div>

        {/* Connector column 2 -> 3 */}
        <div className={s.ovEdges}>
          <EdgeChip text="words / speech" />
          <EdgeChip text="one call per turn" />
          <EdgeChip text="after the call" dashed />
        </div>

        {/* Column 3: Outside services */}
        <div className={s.ovCol}>
          <p className={s.ovColLabel}>Outside services</p>
          <NodeButton id="stt" title="Gnani speech-to-text" sub="Streaming words" selected={selected} onSelect={onSelect} />
          <NodeButton id="tts" title="Gnani text-to-speech" sub="Streaming voice" selected={selected} onSelect={onSelect} />
          <NodeButton id="models" title="Language models" sub="Groq, Gemini" selected={selected} onSelect={onSelect} />
        </div>
      </div>
    </div>
  );
}

export function OneTurnDiagram() {
  return (
    <div
      className={s.diagramWrap}
      role="img"
      aria-label="Six steps from listening to speaking, forking at step three where simple requests like explain it slightly take the 0 ms rules path highlighted in accent color."
    >
      <LineLegend />

      <div className={s.turnFlow}>
        <div className={s.turnStep}>
          <div className={s.dBox}>
            <span className={s.dBoxTitle}>1. Listen</span>
          </div>
          <span className={s.stepTime}>32 ms pieces</span>
        </div>

        <FlowArrow />

        <div className={s.turnStep}>
          <div className={s.dBox}>
            <span className={s.dBoxTitle}>2. End of turn</span>
          </div>
          <span className={s.stepTime}>0.8 – 3.5 s pause</span>
        </div>

        <FlowArrow />

        <div className={s.turnFork}>
          <div className={`${s.dBox} ${s.dBoxAccent}`}>
            <span className={s.dBoxTitle}>3. Simple request</span>
            <span className={s.dBoxSub}>reply in 0 ms</span>
          </div>
          <div className={s.dBox}>
            <span className={s.dBoxTitle}>4. Anything else</span>
            <span className={s.dBoxSub}>one model call (≤ 4 s)</span>
          </div>
        </div>

        <FlowArrow accent />

        <div className={s.turnStep}>
          <div className={`${s.dBox} ${s.dBoxAccent}`}>
            <span className={s.dBoxTitle}>5. Apply rules</span>
          </div>
          <span className={s.stepTime}>&lt; 1 ms</span>
        </div>

        <FlowArrow accent />

        <div className={s.turnStep}>
          <div className={`${s.dBox} ${s.dBoxAccent}`}>
            <span className={s.dBoxTitle}>6. Speak</span>
          </div>
          <span className={s.stepTime}>0.4 s filler · 0.6 s stop</span>
        </div>
      </div>

      <p className={s.forkCaption}>
        Highlighted path: <span className={s.spokenInline}>“Can you explain it slightly?”</span> is caught by step 3 in 0 ms, then phrased by the Help helper.
      </p>
    </div>
  );
}

export function StagesDiagram() {
  const stages: Array<{ title: string; sub?: string }> = [
    { title: "Mic check" },
    { title: "Introduction", sub: "not scored" },
    { title: "Role questions", sub: "same for everyone" },
    { title: "Resume questions", sub: "optional" },
    { title: "Strengths", sub: "not scored" },
    { title: "Wrap-up" },
    { title: "Goodbye" },
  ];

  return (
    <div
      className={s.diagramWrap}
      role="img"
      aria-label="Seven interview stages running left to right from mic check to goodbye, with a dashed escape line underneath showing stop or time's up jumping straight to goodbye."
    >
      <div className={s.stagesRow}>
        {stages.map((st, idx) => (
          <div key={st.title} className={s.stageItem}>
            <div className={s.dBox}>
              <span className={s.dBoxTitle}>{st.title}</span>
              {st.sub && <span className={s.dBoxSub}>{st.sub}</span>}
            </div>
            {idx < stages.length - 1 && <FlowArrow />}
          </div>
        ))}
      </div>

      <div className={s.escapeTrack} aria-hidden="true">
        <span className={s.escapeLine} />
        <span className={s.edgeChip}>stop, or time&apos;s up → Goodbye</span>
      </div>
    </div>
  );
}

export function AgentDiagram() {
  const helpers = [
    { title: "Warm-up", sub: "mic check and intro" },
    { title: "Help", sub: "hints and rephrasing" },
    { title: "Core", sub: "role questions" },
    { title: "Strengths", sub: "unscored chat" },
    { title: "Wrap-up", sub: "final words" },
  ];

  return (
    <div
      className={s.diagramWrap}
      role="img"
      aria-label="Interviewer agent at the top hands each turn either to plain rules or to one of five helper agents, while a separate question rewriter runs in the background."
    >
      <LineLegend />

      <div className={s.agentGrid}>
        <div className={s.agentMain}>
          <div className={`${s.dBox} ${s.agentRoot}`}>
            <span className={s.dBoxTitle}>Interviewer agent</span>
          </div>

          <FlowArrow down />

          <div className={s.agentChildren}>
            <div className={s.dBox}>
              <span className={s.dBoxTitle}>Plain rules</span>
              <span className={s.dBoxSub}>0 ms, no model</span>
            </div>
            {helpers.map((h) => (
              <div key={h.title} className={s.dBox}>
                <span className={s.dBoxTitle}>{h.title}</span>
                <span className={s.dBoxSub}>{h.sub}</span>
              </div>
            ))}
          </div>
        </div>

        <div className={s.agentSide}>
          <div className={`${s.dBox} ${s.dBoxDashed}`}>
            <span className={s.dBoxTitle}>Question rewriter</span>
            <span className={s.dBoxSub}>in the background</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function ReportPipelineDiagram(): ReactNode {
  const steps = [
    "Call ends",
    "Saved",
    "Worker grades",
    "Quotes checked word for word",
    "Recruiter decides",
  ];

  return (
    <div
      className={s.diagramWrap}
      role="img"
      aria-label="Five post-call steps from call ends to saved, worker grades, quotes checked word for word, and recruiter decides."
    >
      <div className={s.reportRow}>
        {steps.map((label, idx) => (
          <div key={label} className={s.stageItem}>
            <div className={`${s.dBox} ${idx >= 2 && idx <= 3 ? s.dBoxDashed : ""}`}>
              <span className={s.dBoxTitle}>{label}</span>
            </div>
            {idx < steps.length - 1 && <FlowArrow dashed={idx === 1 || idx === 2} />}
          </div>
        ))}
      </div>
    </div>
  );
}
