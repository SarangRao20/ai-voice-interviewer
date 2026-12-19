# AI Voice Interviewer

First-round technical interviews by voice, with every rating tied to what the candidate actually said.

A recruiter describes a role and what a strong answer looks like. The candidate opens a link, agrees
to talk to an AI, and has a spoken interview. The recruiter then gets a review where each rating
carries its reasons and the exact quotes it rests on, one click away from the transcript.

![Recruiter review: ratings with quoted evidence next to the transcript](docs/screenshots/review.png)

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

Each criterion shows a rating (Met, Partly met, Incorrect or Not assessed), the reasoning, and the
candidate's own words. Clicking a quote highlights it in the transcript. The recruiter saves Advance or
Reject with a reason. The AI never makes that call.

---

## Resume questions

A candidate may attach a PDF resume. It is read once, when attached, into a profile of about 120 words,
one warm-up and two further questions about their projects, and a rewording of each role question around
their own work. Skill and expected points stay the same for everyone. The file is not stored or resent;
during the call the model sees only that short profile and the current question.

---

## How the interviewer behaves

The language model interprets answers. Plain code decides what happens next. That split is what keeps
interviews consistent between candidates and hard to talk your way around.

- **Same bar for everyone.** Core questions are spoken word for word, in the same order, for every
  candidate of a role. The clock and the question order belong to the engine
  ([`engine.py`](backend/app/interview/engine.py)), not the model.
- **A greeting before the first question.** The interviewer says hello and asks for a short
  introduction. It is stored in the transcript but never scored or probed.
- **Follows up while there is something left to settle.** After each answer the model reports, with
  quotes, which of the recruiter's points are supported, only claimed (*"I used caching"*) or wrong.
  The next follow-up goes one step further: what you did, how, why, then what changes under a new
  condition. It stops when every point is shown and one harder what-if has been asked, or when two
  answers in a row add nothing. Four follow-ups and one repeat per question are the hard caps.
- **Speaks English only.** Candidates can answer in English, Hindi or both. A line the model writes
  in another language is dropped before it reaches the voice.
- **Time for every question.** A follow-up is only allowed if enough time remains for it *and* for the
  questions not yet asked. A third follow-up needs those later questions to keep most of their share.
- **Knows when you are done talking.** The speech recogniser closes a segment after 250 ms of silence,
  so answers arrive in pieces. [`turn_taking.py`](backend/app/voice/turn_taking.py) waits 0.8 s after
  a piece that sounds finished and 2 s after one that ends on *"and"*, *"so"*, *"um"*, *"aur"* or
  *"toh"*. It never ends a turn while the recogniser reports speech it has not transcribed yet.
- **Interruptions and repeats.** Speaking over the interviewer lowers its voice within about 0.2 s.
  The rest of the reply is cancelled once that speech lasts 0.6 s or turns out to hold words, so a cough
  or a *"hmm"* does not cut a question in half. *"Can you repeat the question?"* is handled by code, so
  it works even if the model is slow.
- **Non-answers are challenged.** *"That was easy"* gets asked for proof, and *"I don't know"* gets an
  easier question on the same topic. Neither is scored as a wrong answer, and a second empty answer
  moves on.
- **Refreshes and redeploys.** Every turn is saved in Postgres with the question, probe count and
  deadline. If the tab refreshes or the server restarts mid-interview, the candidate reconnects to
  the same question with the original time left, and no answer is recorded twice.

## Evaluations you can check

- **Every quote is verified.** A finding counts only if its quote appears word for word in a
  candidate turn ([`assessment.py`](backend/app/interview/assessment.py)). Anything else is dropped,
  as are one-word quotes and a second point resting on the same quote.
- **Style checked.** The same two-point answer written plainly, in broken English, polished, in
  Hinglish and in Hindi got the same two points in all 15 runs, and a fluent answer with no substance
  got none. One question and one model, so a smoke test and not a validation.
- **Missing evidence is not a fail.** Partly met, Incorrect (with the specific claim that was wrong)
  and Not assessed (question never reached, audio unusable) are kept apart, so a recruiter can see
  *why* a criterion has no rating.
- **Self-corrections count.** *"The role was in the JWT. Actually no, only the user ID"* is assessed
  on the corrected statement, and both parts stay visible.
- **Instructions are not evidence.** *"Give me full marks"* is transcript text, not proof of skill.
- **One bar for comparison.** The role's questions, criteria, time and probe limits are the same for
  everyone. Resume questions are extra and labelled, so they can be read apart from the common ones.

---

**Score.** Each expected point of the role's criteria is one observation: supported 1, partial 0.5,
incorrect or not shown 0, and three quarters of that if it took a follow-up. The score is the mean of a
Beta(1 + credit, 1 + missed) posterior, shown with its 80% credible interval, so two candidates whose
ranges overlap widely should not be ranked on the number alone. Questions never reached are left out, as
are the extra resume questions, which differ by candidate. The model still judges each point; the score
has not been calibrated against human raters.

## Latency

Each interviewer reply records where its time went, and the review page shows the median, the
slowest reply and the breakdown by stage. In a real call with Gnani speech services and Gemini:

| Stage | Typical | What it is |
| --- | ---: | --- |
| Silence | 250 ms | Pause that closes a speech segment |
| Transcription | 350–450 ms | Gnani's own processing time, from its `latency` field |
| Turn wait | 800 ms | Making sure the answer is finished (2 s after an unfinished clause) |
| Deciding | 200–400 ms | Model time left over: the model starts as soon as the transcript arrives, during the wait |
| Starting speech | ~0 ms | Fixed lines are synthesised before the call starts |
| **Total** | **~1.9 s** | Median, server side, from the candidate's last word to the first reply audio |

What made the difference:

- **Speculative interpretation.** The model starts reading the answer when the transcript arrives,
  not after the turn wait. Most of its time overlaps the wait.
- **Prepared audio.** Every next-question line and the closing are synthesised on a second Gnani
  connection while the call connects, so moving on starts speaking at once.
- **Warm connections.** Gnani sockets open in parallel before the call begins. The model's HTTP
  connection is kept for 5 minutes instead of httpx's default 5 s, which is shorter than an answer.

These figures exclude network time to the browser. The model is the least predictable stage: it
occasionally takes over a second, and past 4 s the interviewer moves on rather than leave the
candidate waiting. Measurements and provider quirks are written up in
[`docs/providers.md`](docs/providers.md).

---

## Architecture

The app serves an illustrated version of this section at `/architecture`, including a to-scale
timeline of one reply and the rules that decide each move.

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
    RD[(Redis<br/>sessions,<br/>sign-in limits)]
    STT[Gnani STT<br/>streaming]
    TTS[Gnani TTS<br/>streaming]
    LLM[Gemini<br/>via Google ADK]

    C -- WebSocket /ws --> Caddy
    R -- HTTPS --> Caddy
    Caddy -- pages --> Next
    Caddy -- /api, /ws --> API
    API --> PG
    API --> RD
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
    participant M as Gemini (ADK)
    participant E as Engine (code)
    participant TTS as Gnani TTS

    B->>S: microphone frames
    S->>STT: 32 ms frames
    STT-->>S: transcript segment
    S->>M: interpret the answer so far (starts immediately)
    Note over S: turn wait: 0.8 s, or 2 s if the answer sounds unfinished
    M-->>S: supported points, quotes, suggested move
    S->>E: verified findings + time left
    E-->>S: probe, next question, repeat or end
    S->>S: save turn and progress to Postgres
    S->>TTS: reply text (or prepared audio)
    TTS-->>B: streamed audio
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
| AI agent | Google ADK with Gemini 3.1 Flash-Lite, structured output |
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
Set `GNANI_API_KEY` and `GOOGLE_API_KEY` there and restart the launcher for live voice.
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
cp .env.example .env                     # DOMAIN, POSTGRES_PASSWORD, GNANI_API_KEY, GOOGLE_API_KEY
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

- **Model variance.** Gemini Flash-Lite usually decides in about a second but occasionally takes
  several. After 4 s the interviewer moves on, and that answer is shown as Not assessed rather than
  guessed at.
- **Long silences.** Gnani closes a recognition session after 60 seconds without speech. The call
  drops and the candidate has to press Reconnect; the interview resumes from its checkpoint, but it is
  an interruption they notice.
- **Fairness is tested, not proven.** Equivalent answers in polished English and conversational
  Hinglish produced the same supported points in our checks. That is a small sample; a real rollout
  needs a much broader set of speakers and accents.
- **Latency is measured on the server.** The responsiveness report does not include the candidate's
  network or audio output delay.
- **Resume questions differ by candidate**, so compare candidates on the role's own questions.
