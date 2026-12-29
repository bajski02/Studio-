// Deterministic premultiplied drawing in Skia, straight RGBA output to FFmpeg.
const { createCanvas, Path2D } = require('@napi-rs/canvas');
global.Path2D = Path2D;
const rig = require('./rig'),
  fs = require('node:fs'),
  { once } = require('events');
function read(f) {
  return JSON.parse(fs.readFileSync(f, 'utf8'));
}
function prepare(opts) {
  if (!rig.moves.includes(opts.move || 'idle') || !rig.emotions.includes(opts.emotion || 'neutral'))
    throw Error('Unknown rig cue');
  if (opts.lips) {
    let data = read(opts.lips);
    opts.cues = data.mouthCues || data;
  }
  if (opts.pcm) {
    const samples = fs.readFileSync(opts.pcm);
    opts.energyAt = (t) => {
      let power = 0,
        n = 0;
      for (
        let i = Math.max(0, Math.round(t * 16000) - 770);
        i < Math.min(samples.length / 2, Math.round(t * 16000) + 750);
        i += 4
      ) {
        power += (samples.readInt16LE(i * 2) / 32768) ** 2;
        n++;
      }
      let db = 10 * Math.log10(power / Math.max(1, n) + 1e-9);
      return Math.max(0, Math.min(1, (db + 42) / 25));
    };
  }
  return opts;
}
function at(o, t) {
  let state = { ...o };
  if (o.timeline) {
    for (let row of o.timeline) {
      if (t < row.at) break;
      Object.assign(
        state,
        {
          fromMove: state.move || 'idle',
          fromEmotion: state.emotion || 'neutral',
          blend: (t - row.at) / (row.fade || 0.28),
        },
        row,
      );
    }
  }
  return {
    ...state,
    time: t,
    clock: t + (o.offset || 0),
    entrance: o.drawIn ? t / 0.52 : 1,
    energy: o.energyAt?.(t + (o.offset || 0)),
  };
}
async function run() {
  let opts = prepare(read(process.argv[2]));
  const { width = 1080, height = 1920, seconds = 2, fps = 60 } = opts;
  const stage = createCanvas(width, height),
    ctx = stage.getContext('2d');
  for (let i = 0; i < Math.round(seconds * fps); i++) {
    rig.render(ctx, at(opts, i / fps));
    if (!process.stdout.write(Buffer.from(ctx.getImageData(0, 0, width, height).data.buffer)))
      await once(process.stdout, 'drain');
  }
}
module.exports = { rig, at, prepare, createCanvas, once };
if (require.main === module)
  run().catch((e) => {
    console.error(e);
    process.exitCode = 1;
  });
