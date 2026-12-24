// Records what the player hears in a browser game, for `forjia play run --record`. The web bridge
// injects it after web_audio_probe.js, whose taps hand over every sound of the page: the output of
// each Web Audio context and each media element. All are mixed into one stream and encoded as Opus
// (256 kbit/s, so the measures stay close to the source); each piece goes to the bridge as it is
// ready, which adds it to the file, so a long run never fills the memory of the page.
(() => {
  const PIECE_MS = 2000;
  let context = null, mix = null, recorder = null;
  let sent = Promise.resolve();
  const text = (blob) => new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.slice(reader.result.indexOf(',') + 1));
    reader.readAsDataURL(blob);
  });
  function begin() {
    context = new AudioContext();
    mix = context.createMediaStreamDestination();
    recorder = new MediaRecorder(mix.stream, { mimeType: 'audio/webm;codecs=opus', audioBitsPerSecond: 256000 });
    let first = true;
    recorder.ondataavailable = ({ data }) => {
      const opens = first;
      first = false;
      sent = sent.then(async () => window.__forjia_save_sound(opens, await text(data)));
    };
    recorder.start(PIECE_MS);
    // A browser starts sound only after the first input of the player.
    const wake = setInterval(() => (context.state === 'running' ? clearInterval(wake) : context.resume().catch(() => {})), 50);
  }
  Object.defineProperty(window, '__forjia_tape', {
    value: {
      add(from, node) {
        if (!context) begin();
        const out = from.createMediaStreamDestination();
        node.connect(out);
        context.createMediaStreamSource(out.stream).connect(mix);
      },
      async stop() {
        if (!recorder || recorder.state === 'inactive') return;
        await new Promise((resolve) => { recorder.onstop = resolve; recorder.stop(); });
        await sent;
      },
    },
  });
})();
