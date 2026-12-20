# Provider notes

What was confirmed by calling the real services, and where it differs from the docs. Measured from
a home connection in India on 2026-12-18/19; numbers are single runs, not a benchmark.

## Gnani text-to-speech, WebSocket

Docs: https://docs.gnani.ai/api/TTS/tts-websocket.md

- Opening the connection: 1.8 to 2.3 s. First audio on an already open connection: about 0.4 s.
  So the connection is opened before it is needed and reused.
- Not in the docs: every request ends with two `complete` messages. The first carries `data`
  (the last, empty audio frame); the second has `message: "Streaming completed"` and no `data`.
  Sending the next request before the second one arrives returns no audio.
- Request used: `model: timbre-v3.0`, `voice: Sunaina`, `language: en-IN`,
  `audio_config: {sample_rate, container: raw, encoding: pcm_s16le}`. Audio arrives as base64 in JSON.
- Synthesis runs faster than real time: 9.3 s of speech finished in about 4.8 s.

## Gnani speech-to-text, WebSocket

Docs: https://docs.gnani.ai/api/STT/stt-websocket.md

- Opening the connection: 1.5 to 2.2 s, so it is opened once per interview.
- Differs from the docs: `language_code: en-IN,hi-IN` is rejected with "exactly one locale is
  required"; the error suggests `multi_lang_codes`. `indic-auto` works.
- With `en-IN`, a spoken sentence was split at the pause after "JWT", and the first part came back
  as its own final transcript. With `indic-auto` the same audio came back whole. Either way, a turn
  must be assembled from segments rather than answered on the first transcript.
- Transcript arrived about 1.7 s after the speech ended (silence threshold 500 ms plus processing);
  the service reported 0.7 to 1.0 s of processing.

## Gemini via Google ADK

- `gemini-3.1-flash-lite`: about 2.1 s for the first call, 1.0 s after that; probed the missing
  point (what happens after a role is revoked) as intended.
- `gemini-3.5-flash-lite`: 503 "high demand" on every try. `gemini-2.5-flash-lite`: 404, closed to new
  users. `gemini-3.5-flash`: no answer within 15 s.

## End-to-end browser checks

Two local Chrome calls used the actual WebSocket endpoint, Gnani STT/TTS and Gemini. Input was a recorded synthetic answer about token identity and a database permission check. From the end of the input file to scheduling the first reply audio buffer, the observed delays were 4.27 s and 3.89 s. These include turn assembly and model time; loudspeaker output was not measured.

The second run refreshed the candidate tab, re-enabled the microphone and interrupted the resumed question. The first queued playback source stopped 743 ms after synthetic speech began. Both reviews contained two citations. The recruiter's saved decision survived refresh. These are individual observations from one machine.

## Latency changes, 2026-12-19

- The model client now keeps idle connections for 5 minutes (httpx's default is 5 s, shorter than an
  answer). Without it, the first call after a 12 s pause took 1.1 to 1.7 s, against 0.8 to 1.0 s right
  after a call. With it, calls after the pause measured 0.9 to 1.3 s, the same as back-to-back calls.
  The connection is also opened while the call connects (`warm()`, about 0.5 s, off the critical path).
- Fixed lines (each next question and the closing) are synthesised on a second Gnani connection while
  the call connects, and kept in memory per worker. Speaking them then starts at once instead of
  after about 0.4 s of synthesis, from the first candidate on.
- Two calls driven by a Python client against the real endpoint (synthetic speech fed as 32 ms frames
  in real time; time from the last speech frame sent to the first reply audio frame received, so no
  browser playback is included): replies moving to the next question arrived after 1.97 to 2.64 s, and
  model-written follow-ups after 2.38 to 3.16 s. Of that, speech-to-text accounts for about 1.2 to
  1.7 s (500 ms silence threshold plus processing), and the service sends final transcripts only.

## Turn-taking, 2026-12-19

- Gnani STT at `x-min-silence-ms` 250 returned the last transcript 829 ms after speech ended, against
  1025 ms at 500. It also splits answers more often: "I check the logs first and then." came back as its
  own segment, with a full stop. Each transcript event carries `latency`, the service's own processing
  time (about 350 to 430 ms), which the latency report uses.
- `app/voice/turn_taking.py` waits 0.8 s after a short answer that sounds finished, 2.0 s after one of more
  than 12 words (a real call cut long answers short), 2.5 s after a fragment of up to three words and 3.5 s after one that ends on a conjunction, filler
  or preposition. The 0.8 s mostly overlaps the model call that starts
  when the transcript arrives.
- The first real calls with 250 ms cut candidates off twice: a segment's transcript arrived after the
  candidate had already resumed speaking, so the timer fired mid-sentence. The session now counts
  utterances the recogniser started but has not transcribed, and never ends a turn while one is open.
- After that fix, two calls (same Python client as above, answers with a 1.2 s pause after "and then")
  kept every answer whole. First reply audio after speech end: 1.51 to 2.46 s in one call, 1.95 to
  3.95 s in the other, where the model took about 1.1 s of decision time instead of about 0.3 s. The
  model call is now the largest and least predictable stage.

## Language models

One recorded call and two short written conversations were replayed through each model with the same
prompt, on 2026-12-19. A small test: it compares follow-up wording and speed, not scoring accuracy.

| Model | Median reply | Follow-ups |
| --- | --- | --- |
| Groq `qwen/qwen3.8-27b` | 0.84 s | Short, built on the candidate's words. Now the live model |
| Groq `openai/gpt-oss-120b` | 1.1 s | Good, asks "why" more often. Second in line, and writes questions |
| NVIDIA Nemotron (30B, 120B, 550B) | 2.1 to 6.2 s, worst 39 s | Too slow for a spoken reply |
| Gemini 3.1 Flash-Lite | about 1.4 s | Longer and more alike. Now writes the analysis, last live fallback |

Gnani's Evon was used before this and was dropped for the quality of its follow-ups in real calls.

- Groq's free plan showed, for each of these models, 8,000 tokens a minute and a limit of 100 requests. The
  request limit refills over about a day. A refused call goes straight to the next model.
- `reasoning_effort` is `none` for Qwen and `low` for gpt-oss.
- `openai/gpt-oss-20b` is third in both lists. Each model has its own limit, so it answers when the first
  two are refused. It was not part of the comparison above.

## The evaluating agent

After the call, a Google ADK agent writes the analysis with two tools: `submit_report`, which checks every
quote and returns the rejected ratings with the reason, and `flag_for_recruiter`. The live call uses none,
because each tool call is another model call while the candidate waits.

One constructed interview of 7 expected points, three runs each, on 2026-12-19 with Gemini 3.1 Flash-Lite:

| Approach | Points rated as expected |
| --- | --- |
| One reply, evidence counted only under its own question | 6/7 |
| One reply, evidence from any answer | 7/7 |
| Agent with search and record tools and a shorter prompt | 6/7 |
| Current agent (`submit_report` with the full prompt, evidence from any answer) | 7/7, 4 to 8 s |

The gain over the first row comes from counting evidence from any answer. The tools add the chance to
correct a rejected quote and to flag doubts. This is a small test, not a validation.
