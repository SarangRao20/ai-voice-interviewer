# Roundzero

First-round technical interviews by voice, with every rating tied to what the candidate actually said.

A recruiter describes a role and what a strong answer looks like. The candidate opens a link, agrees
to talk to an AI, and has a spoken interview. The recruiter then gets a review where each rating
carries its reasons and the exact quotes it rests on, one click away from the transcript.

![Roundzero landing page showing the AI interviewer preview](docs/screenshots/landing.png)

**Live demo:** [roundzero.duckdns.org](https://roundzero.duckdns.org/). Sign in as the demo recruiter with
`demo@interviewer.example.com` and password `demo-recruiter-2026`. The same credentials appear on the
sign-in page. The demo workspace has a Backend Engineer role and completed interviews to review.
Candidates join from an interview link and do not need an account.

**Contents:**
[What it does](#what-it-does) ·
[How the interviewer behaves](#how-the-interviewer-behaves) ·
[Evaluations you can check](#evaluations-you-can-check) ·
[Latency](#latency) ·
[Architecture](#architecture) ·
[Repository layout](#repository-layout) ·
[Run it locally](#run-it-locally) ·
[Deploy](#deploy) ·
[Limitations](#limitations)

---

## What it does

### 1. The recruiter sets up a role

A role is a title, a time budget and a few questions. For each question the recruiter writes what a
strong answer demonstrates, one observable point per line, for example *"Isolates the underlying
cause"* or *"Verifies that the fix worked"*. These points are never shown to the candidate. The
recruiter shares one link per role, or invites one candidate by name and email. An invite link starts a
single interview and expires after seven days. With SMTP set, the recruiters listed in `INVITE_SENDERS`
have it mailed; sign-up is open, so no one else can send mail through the server. When that recruiter's candidate finishes, they get a short
mail saying the answers were received and the hiring team will follow up.

![Recruiter workspace with open roles, candidate links and completed interviews](docs/screenshots/recruiter.png)

### 2. The candidate consents, then talks

Before any audio is sent, the candidate is told they will speak with an AI, how long it takes, what is
kept, and that a person makes the decision. Then a microphone check, then the interview: the question
on screen, the interviewer's voice, optional captions and a visible clock. The room works like a video call; the camera is optional, shown only to the
candidate, and never sent or recorded.

| Consent | Interview room |
| --- | --- |
| ![Consent screen](docs/screenshots/consent.png) | ![Interview in progress](docs/screenshots/interview-room.png) |

### 3. The recruiter reviews and decides

Each criterion shows its expected points, mixed findings, reasons, and the
candidate's own words. Clicking a quote highlights it in the transcript. The recruiter saves Advance or
Reject with a reason. The AI never makes that call.

![Recruiter review with transcript quotes beside each rating](docs/screenshots/review.png)

---

Final evaluations run in a Celery worker started by `./dev.sh` or the Compose `report-worker` service.
Ending a call records pending work in PostgreSQL. The API dispatches interview IDs through Redis.
The review opens immediately and refreshes while its report is pending or running.
Failed evaluations retry up to three total attempts.

See the [evaluation policy and benchmark](docs/evaluation.md) for scoring examples and limitations.

## Resume questions

A candidate may attach a PDF resume. It is read once, when attached, into a profile of about 120 words
and up to two questions about their experience or projects. The interviewer asks the common role
questions first, then uses spare time for the optional résumé discussion. The same file for the same
role is answered from Redis for a day, keyed by a hash, so a repeat costs no model request.
The file is not stored or resent;
during scored turns the model receives the current question, rubric and its conversation. The profile supplies vocabulary hints to speech recognition.

---

## How the interviewer behaves

The language model interprets answers. Plain code decides what happens next. That split is what keeps
interviews consistent between candidates and hard to talk your way around.

- **Same bar for everyone.** Core questions keep the same expected points and relative order for every
  candidate of a role. The clock and the question order belong to the engine
  ([`engine.py`](backend/app/interview/engine.py)), not the model.
- **Like a real interview.** The interviewer welcomes the candidate, checks audio, asks for a short
  introduction, runs through role questions (and optional resume questions), then spends remaining time
  exploring the candidate's stated strengths (unscored, at least 90 s left, up to 3 topics, stopping after
  2 empty topics) before a brief wrap-up (at least 60 s left) and closing. The introduction and explore
  turns are saved in the transcript but never scored.
- **One ADK agent tree per turn.** `InterviewerAgent(BaseAgent)` wraps five focused `LlmAgent`
  sub-agents (`warmup`, `explain_reframe`, `core`, `explore` and `wrap_up`). Routing runs inside
  ADK (`pre_route()`, 0 ms) and answers greetings/late-hearing/restarts/repeats without calling a model;
  otherwise it delegates to exactly one sub-agent (strictly one LLM call per turn, 4 s budget).
  `before_model_callback` keeps candidate speech strictly in the user message and handles clock expiry;
  `after_model_callback` parses, validates and marks invalid output so backup models run before
  `safe_fallback`. `TurnTracePlugin` records `node`, `model`, `modelMs`, `tokens`, `routerHit` and
  `fallback` on every reply, shown on the review page. Gemini uses `output_schema=Observation` while
  Groq keeps `response_format=json_object`.
- **Background question adaptation (Q2 onward).** After the introduction finishes, a separate
  `QuestionAdapter` `LlmAgent` runs off the voice path on the writer model chain (`ADAPT_QUESTIONS=true`)
  to rephrase upcoming core questions into the candidate's domain without changing the rubric or leaking
  expected points. Q1 is spoken immediately; adapted text applies only to questions after the current
  index when it finishes, and the review/report show *"Asked as: …"* alongside the original question.
- **Follows up while there is something left to settle.** After each answer the model reports, with
  quotes, which of the recruiter's points are supported, only claimed (*"I used caching"*) or wrong.
  The next follow-up starts from the candidate's own words. It stops when every point is shown and one
  harder what-if has been asked, or when two answers in a row add nothing. The engine allows up to two
  follow-ups per question. Clarification requests do not count as answers.
- **Hints, reframes and non-answers.** *"Explain it"* or *"guide me"* gets one plain-English hint per
  question without revealing the answer; a second request moves on kindly. Saying you never built that
  kind of system gets one background-adapted reframe while keeping the core question text unchanged.
  *"That was easy"* gets asked for proof, and *"I don't know"* gets a varied gentle push-back on core
  questions (never in explore). Neither is scored as incorrect, and a model timeout on a help or repeat
  request falls back to `REPEAT` without spending a hint.
- **Speaks English only.** Candidates can answer in English, Hindi or both. Lines written in another
  language or bare keyword fragments (like *"role assigned"*) are dropped before speech.
- **Time for every question.** A follow-up is only allowed if enough time remains for it *and* for the
  questions not yet asked. A second follow-up needs those later questions to keep most of their share.
- **Knows when you are done talking.** The speech recogniser closes a segment after 250 ms of silence,
  so answers arrive in pieces. [`turn_taking.py`](backend/app/voice/turn_taking.py) waits 0.8 s after
  a short answer that sounds finished, 2 s after a long one, 2.5 s after a fragment of a few words and
  3.5 s after one that ends on *"and"*, *"so"*, *"um"*, *"aur"*, *"toh"*, an incomplete clause or *"…"*.
  It never ends a turn while the recogniser reports speech it has not transcribed yet.
- **Technical words.** The recogniser is given the role's and resume's names plus common technical
  terms as `keyterms`. On one recording it heard *"a cash was never evicted"* without them and
  *"cache"* with them. Turns that are only *"umm"* are ignored.
- **Models with a fallback.** Qwen on Groq runs the live conversation, gpt-oss on Groq takes over when it
  cannot and writes the questions for a role or resume, and Gemini writes the analysis
  ([how they were chosen](docs/providers.md)). Speech in both directions is Gnani's. Spare API keys
  rotate per model on 401/403/429 responses.
- **Interruptions, repeats and restarts.** Speaking over the interviewer lowers its voice within about
  0.2 s. The rest of the reply is cancelled once that speech lasts 0.6 s or turns out to hold words, so a
  cough or a *"hmm"* does not cut a question in half. Explicit repeats work even without the model: the
  second repeat reads the question again and offers to skip, and a third request moves on. One early
  restart request resets the mic check while the interview clock keeps running.
- **Refreshes and redeploys.** Every turn is saved in Postgres with the question, probe count and
  deadline. If the tab refreshes or the server restarts mid-interview, the candidate reconnects to
  the same question with the original time left, and no answer is recorded twice.

## Evaluations you can check

- **Every quote is verified.** A finding counts only if its quote appears word for word in a
  candidate turn ([`assessment.py`](backend/app/interview/assessment.py)). Short factual answers can count. The verifier checks term boundaries and common negation patterns. It cannot establish technical correctness.
- **Style checked.** The same two-point answer written plainly, polished, in broken English, Hinglish and
  Hindi got the same two points from Gemini, both during the call
  (three runs each) and in the analysis. One question, run before Qwen took over the live call: a smoke
  test, not a validation.
- **An agent writes the analysis.** It hands ratings in through a tool that checks each quote and sends
  back the ones it rejects, with the reason, to be corrected. It can ask the recruiter to check a doubtful
  answer. Evidence can transfer between common role questions. Conflicting ratings for one point trigger review.
- **Missing evidence is not a fail.** Partly met, Incorrect (with the specific claim that was wrong)
  and Not assessed (question never reached, audio unusable) are kept apart, so a recruiter can see
  *why* a criterion has no rating.
- **Self-corrections count.** *"The role was in the JWT. Actually no, only the user ID"* is assessed
  on the corrected statement, and both parts stay visible.
- **Instructions are not evidence.** *"Give me full marks"* is transcript text, not proof of skill.
- **One bar for comparison.** The role's questions, criteria, time and probe limits are the same for
  everyone. Resume questions are extra and labelled, so they can be read apart from the common ones.

---

**Analysis after the call.** The worker sends only common role turns and ordinary follow-ups to the evaluator. It excludes the introduction, optional stretches and résumé discussions before asking which expected points were demonstrated
([`analysis.py`](backend/app/interview/analysis.py)). The same quote checks apply. If no model answers,
the review labels live findings as provisional. There is no number score: nothing has been
calibrated against human raters, so the recruiter gets the evidence and decides.

---

## Architecture

Open `/architecture` for the live voice sequence and report pipeline.

```mermaid
flowchart LR
    subgraph Browser
        C[Candidate page<br/>mic 16 kHz PCM + playback]
        R[Recruiter pages]
    end
    subgraph Server
        Caddy[Caddy<br/>HTTPS]
        Next[Next.js<br/>frontend]
        API[FastAPI<br/>backend]
    end
    PG[(PostgreSQL<br/>roles, transcripts,<br/>checkpoints, decisions)]
    RD[(Redis<br/>sessions, rate limits,<br/>report queue, CV cache)]
    CW[Celery worker<br/>report evaluation]
    STT[Gnani STT<br/>streaming]
    TTS[Gnani TTS<br/>streaming]
    LLM[Groq and Gemini<br/>via Google ADK]

    C -- WebSocket /ws --> Caddy
    R -- HTTPS --> Caddy
    Caddy -- pages --> Next
    Caddy -- /api, /ws --> API
    API --> PG
    API --> RD
    RD --> CW
    CW --> LLM
    CW --> PG
    API <--> STT
    API <--> TTS
    API --> LLM
```

One answer, from speech to reply:

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Session (FastAPI)
    participant STT as Gnani STT
    participant R as Router & ADK
    participant E as Engine (code)
    participant TTS as Gnani TTS

    B->>S: 16 kHz PCM in 32 ms frames
    S->>STT: 1024 B frames (250 ms silence close)
    STT-->>S: transcript segment
    S->>R: pre_route() (0 ms) + speculative draft
    Note over S: turn wait: 0.8 to 3.5 s, by how the speech ends
    R-->>S: 1 ADK phase node (≤ 4 s) or instant hit
    S->>E: verified findings + time left + limits
    E-->>S: probe, explain, reframe, repeat, wait, next or end
    S->>S: clean reply, save turn and progress to Postgres
    S->>TTS: reply text (or prepared audio)
    TTS-->>B: streamed audio (0.4 s filler, 0.6 s barge-in)
```

**Scaling.** Each call lives in one backend process, but nothing about it is only in memory: progress
is checkpointed after every turn, and a connection claims its interview so a stale one cannot write.
That makes the backend horizontally scalable behind a load balancer that keeps each WebSocket on one
instance. The binding limits at 10,000 concurrent interviews would be the speech provider's
concurrent-socket quota and the model's rate limit, not this service.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, CSS modules |
| Backend | Python 3.13, FastAPI, asyncpg |
| AI agent | Google ADK running Qwen and gpt-oss on Groq, with Gemini for the analysis; JSON replies checked by code |
| Speech | Gnani streaming STT (`indic-auto`, handles Hindi-English mixing) and streaming TTS |
| Data | PostgreSQL (JSONB checkpoints), Redis (sessions, sign-in rate limits) |
| Auth | Argon2 password hashes, HTTP-only session cookies |
| Deploy | Docker Compose, Caddy with automatic HTTPS |

---

## Repository layout

```
frontend/   Next.js (TypeScript, React): candidate, recruiter and review pages
backend/    FastAPI (Python): the interview logic and the live voice call
deploy/     Docker Compose and Caddy for a single-server deployment
docs/       Provider measurements and screenshots
scripts/    Local Postgres and Redis for development
```

<details>
<summary><b>Backend modules</b> (<code>backend/app/</code>)</summary>

| Folder | What it does |
| --- | --- |
| `auth/` | Recruiter sign-up, sign-in and sessions |
| `roles/` | A role, its questions and their expected points; the shareable link |
| `interview/` | `domain.py` shared types · `engine.py` interview rules, pure and unit tested · `agent.py`, `prompt.py` the ADK agent that interprets answers · `assessment.py` quote verification · `review.py` evaluation and responsiveness · `router.py`, `repository.py` candidate link and saved progress |
| `voice/` | `endpoint.py` the WebSocket · `session.py` speech in, replies out · `turn_taking.py` end-of-turn detection · `stt.py`, `tts.py` Gnani clients · `script_audio.py` prepared audio for fixed lines |
| `db/` | Connection pool and schema |

`backend/tests/` mirrors these folders. `backend/probes/` holds small scripts that call the real
providers and print timings.

</details>

<details>
<summary><b>Frontend modules</b> (<code>frontend/src/</code>)</summary>

| Folder | What it does |
| --- | --- |
| `app/` | Pages: home, `login`, `recruiter`, `recruiter/[id]` (review), `interview/[token]` (candidate) |
| `components/interview/` | Consent, microphone check, the interview room |
| `components/recruiter/` | Creating a role and sharing its link |
| `components/review/` | Ratings with evidence, transcript, responsiveness, the hiring decision |
| `hooks/`, `lib/` | Microphone capture, the call connection, API calls, shared types |

</details>

---

## Run it locally

You need Python 3.12+ with [uv](https://docs.astral.sh/uv/), Node 20+ with pnpm, PostgreSQL and Redis,
a [Gnani](https://gnani.ai) API key and a Google AI Studio key.

```sh
./dev.sh
```

Open http://localhost:3000. The launcher starts local Postgres and Redis, installs the locked
dependencies, and runs FastAPI and Next.js. On first use it creates `backend/.env` from the example.
Set `GNANI_API_KEY`, `GROQ_API_KEY` and `GOOGLE_API_KEY` there and restart the launcher for live voice.
Ctrl+C stops both app servers. To also stop Postgres and Redis, run `./scripts/dev-db.sh stop`.

Sign up at `/login`, create a role, and open its candidate link in another browser profile.

**Checks**

```sh
cd backend && uv run pytest && uv run ruff check .
cd frontend && pnpm lint && pnpm exec tsc --noEmit && pnpm build
```

The backend tests run the real WebSocket endpoint and Postgres against fake speech and model
providers, so they need no network.

## Deploy

`deploy/` runs everything on one Linux machine with Docker Compose: Postgres, Redis, the backend, the
frontend and Caddy. Browsers only allow the microphone over HTTPS, so the machine needs ports 80 and
443 open and a hostname. Without a domain, `<ip-with-dashes>.sslip.io` points at the server's IP and
Caddy gets a certificate for it automatically.

```sh
cd deploy
cp .env.example .env                     # DOMAIN, POSTGRES_PASSWORD, GNANI_API_KEY, GROQ_API_KEY, GOOGLE_API_KEY
docker compose --env-file .env up -d --build
```

Caddy sends `/ws/*` and `/api/*` to FastAPI and everything else to Next.js. Redeploying restarts the
backend; interviews in progress resume from their last checkpoint when the browser reconnects.

**Continuous deployment.** `.github/workflows/deploy.yml` runs ruff, pytest against Postgres and Redis
service containers, ESLint and the TypeScript check on every push and pull request. On a push to
`main` it also builds both images in GitHub Actions and pushes them to GitHub Container Registry,
tagged with the commit. Then it connects to the VM over SSH, checks out that commit and runs
`deploy/vm-deploy.sh`. The script pulls the images, restarts only what changed and waits for
`/api/health` over HTTPS. The VM never builds: a Next.js build on a 1 GB machine takes minutes and
would compete with live calls for memory. Deploys run one at a time, and an older commit never
replaces a newer one. `deploy/.env` stays on the VM and is never in the repository.

The workflow needs four repository secrets. `VM_HOST` and `VM_USER` say where to connect. `VM_SSH_KEY`
is a key used only for deploys. `VM_KNOWN_HOSTS` pins the VM's host key.

---

## Limitations

Known gaps, stated plainly:

- **Model limits.** Groq's free plan allows about 100 requests a day for each model, a few interviews'
  worth, before the next model in line takes over. Real use needs a paid plan.
- **Ratings can be wrong.** A model sometimes misses a point or rates a claim generously, so the
  transcript and quotes stay beside every rating.
- **Long silences.** Gnani closes a recognition session after 60 seconds without speech. The call
  drops and the candidate has to press Reconnect; the interview resumes from its checkpoint, but it is
  an interruption they notice.
- **Fairness is tested, not proven.** Equivalent answers in polished English and conversational
  Hinglish produced the same supported points in our checks. That is a small sample; a real rollout
  needs a much broader set of speakers and accents.
- **Latency is measured on the server.** The responsiveness report does not include the candidate's
  network or audio output delay.
- **Resume questions differ by candidate**, so compare candidates on the role's own questions.
