// The AudioContext runs at 16 kHz. Send 32 ms of mono PCM per message.
class MicrophoneProcessor extends AudioWorkletProcessor {
  frame = new Int16Array(512);
  offset = 0;

  process(inputs) {
    const channel = inputs[0]?.[0];
    if (!channel) return true;
    for (const sample of channel) {
      this.frame[this.offset++] = Math.round(Math.max(-1, Math.min(1, sample)) * 32767);
      if (this.offset === this.frame.length) {
        this.port.postMessage(this.frame.buffer, [this.frame.buffer]);
        this.frame = new Int16Array(512);
        this.offset = 0;
      }
    }
    return true;
  }
}

registerProcessor("microphone", MicrophoneProcessor);
