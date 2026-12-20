import { Brand } from "@/components/workspace/Identity";
import { ThemeToggle } from "@/components/workspace/ThemeToggle";
import s from "./architecture.module.css";

export const metadata = { title: "Architecture · AI Voice Interviewer" };

export default function Architecture() {
  return <main className={s.page}>
    <header className={s.nav}><Brand /><ThemeToggle /></header>
    <h1>System architecture</h1>
    <p className={s.intro}>Follow the live interview across the top and the evaluation worker along the bottom.</p>

    <figure className={s.systemMap}>
      <div className={s.mapBar}>
        <figcaption>System map</figcaption>
        <a href="/system-architecture.svg" target="_blank" rel="noreferrer">Open full size ↗</a>
      </div>
      <div className={s.mapScroll} tabIndex={0} role="region" aria-label="Scrollable architecture diagram">
        <img src="/system-architecture.svg" width="1400" height="730" alt="Recruiter and candidate browsers connect through Caddy to Next.js and FastAPI. The live session calls Gnani speech and an ADK agent. PostgreSQL stores checkpoints and evidence. Redis delivers report jobs to Celery, which saves verified findings for recruiter review." />
      </div>
    </figure>

    <dl className={s.notes}>
      <div><dt>Interview control</dt><dd>The agent proposes a follow-up. FastAPI checks the remaining time, evidence and probe limits before speaking. An optional résumé helps draft questions before the call.</dd></div>
      <div><dt>Reconnect &amp; resume</dt><dd>A new socket claims the saved checkpoint and original deadline. Only that connection can write the next turn. Speech still awaiting transcription can be lost.</dd></div>
      <div><dt>Evidence &amp; review</dt><dd>The worker scores only common role questions and their baseline follow-ups. It checks quotes against candidate turns and flags conflicting ratings for review. Résumé discussions and optional harder questions stay in the transcript. The recruiter can read the transcript while the report runs, then record an advance or reject decision.</dd></div>
    </dl>
  </main>;
}
