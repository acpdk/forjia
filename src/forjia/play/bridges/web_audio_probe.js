// forjia's audio probe for browser games. The web bridge injects it before the game's own
// scripts, so the bot hears what the player would hear, whatever the game logs.
// Web Audio: every context's destination is routed through a tap with an analyser. Media
// elements (<audio>, new Audio()): their captured stream is analysed once it has a track.
// Every 50 ms the probe takes the peak sample of all taps; a peak at or above 0.01 of full
// scale is audible (the silence floor of audio-to-engine's check_audio_map.py), and audible
// samples less than 0.5 s apart form one stretch. window.__forjia_audio() returns
// {measured, peak, max_peak, audible_s, longest_s, sources, wall} (wall: real seconds since the
// probe started); it cannot be replaced by the page.
(() => {
  const SAMPLE_MS = 50, AUDIBLE = 0.01, GAP_S = 0.5;
  const taps = [];
  const media = [];
  const Base = window.BaseAudioContext || window.AudioContext;
  const Offline = window.OfflineAudioContext;
  let probeContext = null;
  if (Base) {
    const real = Object.getOwnPropertyDescriptor(Base.prototype, 'destination');
    const createGain = Base.prototype.createGain;
    const createAnalyser = Base.prototype.createAnalyser;
    const connect = AudioNode.prototype.connect;
    Object.defineProperty(Base.prototype, 'destination', {
      configurable: false,
      get() {
        const out = real.get.call(this);
        if ((Offline && this instanceof Offline) || this === probeContext) return out;
        if (!this.__forjiaTap) {
          const tap = createGain.call(this);
          const analyser = createAnalyser.call(this);
          analyser.fftSize = 2048;
          connect.call(tap, out);
          connect.call(tap, analyser);
          // A silent source keeps the graph running: an analyser whose inputs all stopped
          // keeps showing its last buffer, so a beep would look like endless music.
          const keepAlive = createGain.call(this);
          keepAlive.gain.value = 0;
          const constant = new ConstantSourceNode(this);
          connect.call(constant, keepAlive);
          connect.call(keepAlive, analyser);
          constant.start();
          Object.defineProperty(this, '__forjiaTap', { value: tap });
          window.__forjia_tape?.add(this, tap);
          taps.push({ analyser, data: new Float32Array(analyser.fftSize) });
        }
        return this.__forjiaTap;
      },
    });
  }
  // Media elements: their captured stream gets an audio track once the file has loaded.
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function (...args) {
    if (!media.some((m) => m.element === this) && this.captureStream) {
      try { media.push({ element: this, stream: this.captureStream(), analyser: null }); }
      catch { /* not capturable */ }
    }
    return play.apply(this, args);
  };
  // An element the game plays through Web Audio reaches the tape from that context.
  const routed = new WeakSet();
  const route = window.AudioContext?.prototype.createMediaElementSource;
  if (route) window.AudioContext.prototype.createMediaElementSource = function (element) {
    routed.add(element);
    return route.call(this, element);
  };
  // The captured stream does not know the element's volume.
  const volume = ({ element }) => (element.muted || routed.has(element) ? 0 : element.volume);
  function attach(entry) {
    if (entry.level) entry.level.gain.value = volume(entry);
    if (entry.analyser || !entry.stream.getAudioTracks().length || !window.AudioContext) return;
    try {
      probeContext = probeContext || new window.AudioContext();
      if (probeContext.state !== 'running') probeContext.resume().catch(() => {});
      const source = probeContext.createMediaStreamSource(entry.stream);
      entry.analyser = probeContext.createAnalyser();
      entry.analyser.fftSize = 2048;
      entry.data = new Float32Array(entry.analyser.fftSize);
      source.connect(entry.analyser);
      if (window.__forjia_tape) {
        entry.level = probeContext.createGain();
        entry.level.gain.value = volume(entry);
        source.connect(entry.level);
        window.__forjia_tape.add(probeContext, entry.level);
      }
    } catch { /* not measurable */ }
  }
  const getData = AnalyserNode.prototype.getFloatTimeDomainData;
  const now = () => performance.now() / 1000;
  const stats = { peak: 0, max_peak: 0, audible_s: 0, longest_s: 0, sources: 0 };
  const born = now();
  let start = null, last = null, sampled = born, quiet = true;
  setInterval(() => {
    let peak = 0;
    media.forEach(attach);
    const live = [...taps, ...media.filter((m) => m.analyser && !m.element.paused
                                               && !m.element.muted && m.element.volume > 0)];
    for (const tap of live) {
      getData.call(tap.analyser, tap.data);
      for (const v of tap.data) peak = Math.max(peak, Math.abs(v));
    }
    // A busy page (a software renderer, a long load) runs this timer late: count the real time
    // since the last sample, not the interval asked for. A long wait between two audible samples is
    // sound; next to a silent one it counts as half a second at most.
    const t = now(), passed = quiet ? Math.min(t - sampled, GAP_S) : t - sampled;
    sampled = t;
    stats.peak = peak;
    stats.max_peak = Math.max(stats.max_peak, peak);
    stats.sources = taps.length + media.filter((m) => m.analyser).length;
    if (peak >= AUDIBLE) {
      if (last === null || (quiet && t - last > GAP_S)) start = t;
      last = t;
      stats.audible_s += passed;
      stats.longest_s = Math.max(stats.longest_s, last - start + SAMPLE_MS / 1000);
    }
    quiet = peak < AUDIBLE;
  }, SAMPLE_MS);
  Object.defineProperty(window, '__forjia_audio', {
    configurable: false, writable: false, enumerable: false,
    value: () => ({ measured: true, ...stats, wall: now() - born }),
  });
})();
