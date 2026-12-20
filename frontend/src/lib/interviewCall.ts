import type { InterviewStatus } from "./types";

type CallEvent =
  | { type: "clock"; seconds: number }
  | { type: "config"; playback_sample_rate: number }
  | { type: "status"; status: InterviewStatus }
  | { type: "question"; index: number; total: number; text: string; intro?: boolean; wrapUp?: boolean; explore?: boolean }
  | { type: "caption" | "reply_start"; text: string }
  | { type: "interrupt"; reply_id: number }
  | { type: "reply_end" | "ended" };

export interface Caption {
  speaker: "interviewer" | "candidate";
  text: string;
}

// How much audio is held back before a reply starts playing.
const BUFFER_SECONDS = 0.15;

interface CallView {
  status(value: InterviewStatus): void;
  clock(seconds: number): void;
  /** `index` is 0 during the introduction, before the first question. */
  question(text: string, index: number, total: number, stage?: "wrapUp" | "explore"): void;
  caption(caption: Caption): void;
  finish(error?: string): void;
}

export function openInterviewCall(
  id: string,
  context: AudioContext,
  microphone: MediaStreamAudioSourceNode,
  view: CallView,
) {
  const origin = process.env.NEXT_PUBLIC_VOICE_URL ?? (
    process.env.NODE_ENV === "development" ? "http://localhost:8000" : location.origin
  );
  const url = new URL(`/ws/interviews/${id}`, origin);
  url.protocol = ["https:", "wss:"].includes(url.protocol) ? "wss:" : "ws:";
  const socket = new WebSocket(url);
  socket.binaryType = "arraybuffer";
  const capture = new AudioWorkletNode(context, "microphone", { numberOfOutputs: 0 });
  const playing = new Set<AudioBufferSourceNode>();
  const volume = context.createGain();
  volume.connect(context.destination);
  // Measures what the candidate hears, so the interviewer on screen moves with its own voice.
  const output = context.createAnalyser();
  output.fftSize = 512;
  volume.connect(output);
  const outputSamples = new Float32Array(output.fftSize);
  let muted = false;
  let loudFrames = 0;
  let quietFrames = 0;
  let ducked = false;
  let playbackRate = 0;
  let nextStart = 0;
  let interrupted = 0;
  let status: InterviewStatus = "connecting";
  let ended = false;
  let closed = false;
  let ready = false;

  function stopPlayback() {
    for (const source of playing) {
      source.onended = null;
      source.stop();
      source.disconnect();
    }
    playing.clear();
    nextStart = 0;
    loudFrames = quietFrames = 0;
    ducked = false;
    volume.gain.cancelScheduledValues(context.currentTime);
    volume.gain.setValueAtTime(1, context.currentTime);
  }

  function close() {
    if (closed) return;
    closed = true;
    clearTimeout(timeout);
    capture.port.close();
    microphone.disconnect(capture);
    stopPlayback();
    volume.disconnect();
    output.disconnect();
    socket.close();
  }

  function finish(error?: string) {
    if (closed) return;
    close();
    view.finish(error);
  }

  function syncPlayback() {
    if (playing.size) return;
    if (ended) finish();
    else view.status(status);
  }

  function play(frame: ArrayBuffer) {
    if (new DataView(frame).getUint32(0) <= interrupted) return;
    const pcm = new Int16Array(frame, 4);
    const buffer = context.createBuffer(1, pcm.length, playbackRate);
    const samples = buffer.getChannelData(0);
    for (let i = 0; i < pcm.length; i++) samples[i] = pcm[i] / 32768;
    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(volume);
    playing.add(source);
    source.onended = () => {
      source.disconnect();
      playing.delete(source);
      syncPlayback();
    };
    // Start a reply slightly late, so an uneven network does not leave gaps inside a sentence.
    const start = nextStart > context.currentTime ? nextStart : context.currentTime + BUFFER_SECONDS;
    source.start(start);
    nextStart = start + buffer.duration;
  }

  let timeout = window.setTimeout(() => finish("The voice service did not connect in time."), 20000);
  microphone.connect(capture);
  capture.port.onmessage = ({ data }) => {
    if (!ready || ended || status === "ending" || socket.readyState !== WebSocket.OPEN) return;
    if (socket.bufferedAmount > 64000) return finish("The connection is too slow for live audio.");
    // Muted: keep the stream running in real time, with silence, so recognition stays in step.
    if (muted) return socket.send(new ArrayBuffer((data as ArrayBuffer).byteLength));
    // Two voiced microphone frames lower the interviewer locally while STT confirms barge-in.
    // A transient sound can only lower volume; it cannot discard words or change the transcript.
    if (playing.size || ducked) {
      const samples = new Int16Array(data);
      let energy = 0;
      for (const sample of samples) energy += sample * sample;
      const loud = energy / samples.length > (0.025 * 32768) ** 2;
      loudFrames = loud ? loudFrames + 1 : 0;
      quietFrames = loud ? 0 : quietFrames + 1;
      if ((!ducked && loudFrames >= 2) || (ducked && quietFrames >= 4)) {
        ducked = !ducked;
        volume.gain.setTargetAtTime(ducked ? 0.2 : 1, context.currentTime, 0.012);
      }
    }
    socket.send(data);
  };

  socket.onmessage = ({ data }) => {
    if (closed) return;
    if (data instanceof ArrayBuffer) {
      if (status !== "ending") play(data);
      return;
    }
    const event: CallEvent = JSON.parse(data);
    if (status === "ending" && event.type !== "ended") return;
    switch (event.type) {
      case "clock":
        view.clock(event.seconds);
        break;
      case "config":
        playbackRate = event.playback_sample_rate;
        break;
      case "question":
        ready = true;
        clearTimeout(timeout);
        view.question(
          event.text,
          event.intro ? 0 : event.index + 1,
          event.total,
          event.wrapUp ? "wrapUp" : event.explore ? "explore" : undefined,
        );
        break;
      case "caption":
        view.caption({ speaker: "candidate", text: event.text });
        break;
      case "reply_start":
        // Short acknowledgements ("Okay.") arrive without text: heard, not captioned.
        if (event.text) view.caption({ speaker: "interviewer", text: event.text });
        break;
      case "status":
        status = event.status;
        // While audio already sent is still playing, the interviewer is still speaking on screen.
        if (status === "speaking" || !playing.size) view.status(status);
        break;
      case "interrupt":
        interrupted = event.reply_id;
        stopPlayback();
        view.status("listening");
        break;
      case "ended":
        status = "ending";
        view.status(status);
        ended = true;
        syncPlayback();
        break;
    }
  };
  socket.onclose = () => {
    if (!ended) finish("The voice connection closed before the interview finished.");
  };

  return {
    close,
    /** Loudness of the interviewer's voice right now, 0 to 1. */
    outputLevel() {
      output.getFloatTimeDomainData(outputSamples);
      let power = 0;
      for (const sample of outputSamples) power += sample * sample;
      return Math.min(Math.sqrt(power / outputSamples.length) * 5, 1);
    },
    setMuted(value: boolean) {
      muted = value;
    },
    /** The candidate's own say over when their turn ends. */
    signal(message: "done" | "hold:on" | "hold:off") {
      if (socket.readyState === WebSocket.OPEN) socket.send(message);
    },
    end() {
      if (socket.readyState !== WebSocket.OPEN) return finish("You left before the call connected.");
      status = "ending";
      view.status(status);
      stopPlayback();
      socket.send("end");
      clearTimeout(timeout);
      timeout = window.setTimeout(() => finish("The server did not confirm the end of the interview."), 10000);
    },
  };
}
