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

## Gemini via Google ADK (earlier choice, no longer used)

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
- `app/voice/turn_taking.py` waits 0.8 s after a segment that sounds finished and 2.0 s after one that
  ends on a conjunction, filler or preposition. The 0.8 s mostly overlaps the model call that starts
  when the transcript arrives.
- The first real calls with 250 ms cut candidates off twice: a segment's transcript arrived after the
  candidate had already resumed speaking, so the timer fired mid-sentence. The session now counts
  utterances the recogniser started but has not transcribed, and never ends a turn while one is open.
- After that fix, two calls (same Python client as above, answers with a 1.2 s pause after "and then")
  kept every answer whole. First reply audio after speech end: 1.51 to 2.46 s in one call, 1.95 to
  3.95 s in the other, where the model took about 1.1 s of decision time instead of about 0.3 s. The
  model call is now the largest and least predictable stage.

## Gnani Evon (LLM)

- `evon-v3.5` at `api.vachana.ai/v1/chat/completions`, same key as speech.
- With thinking off it replied in 0.8 to 1.8 s. With `reasoning_effort: low` it took 15 to 16 s and the
  content came back empty.
- With only a JSON schema the reply was once padded with blank lines until it was unusable. Writing the
  shape into the prompt worked; it still sometimes adds an empty finding, which we drop.
- Free and pay-as-you-go limits from the docs: 1 request a second, 1 at a time, 100,000 tokens a day.
- Checked before making Evon the only model: with placeholders in the prompt it copied them back
  (`"result": "supported|partial"`, empty intent). A worked example fixed that.
