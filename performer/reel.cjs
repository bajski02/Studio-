// Review reel with a short local narration sample. No recording gets committed.
const { rig, at, prepare, createCanvas, once } = require('./render.cjs'),
  { GlobalFonts } = require('@napi-rs/canvas');
const fs = require('node:fs');
GlobalFonts.registerFromPath('../assets/fonts/BarlowCondensed_700Bold_Italic.ttf', 'Label');
GlobalFonts.registerFromPath('../assets/DejaVuSans-Bold.ttf', 'Sans');
let dir = process.argv[2] || '/tmp';
const stage = createCanvas(1280, 720),
  c = stage.getContext('2d'),
  ink = '#1c1d1a',
  paper = '#f3e4c9',
  gold = '#eec073',
  rust = '#99422b';
const small = createCanvas(397, 480),
  face = createCanvas(620, 660);
function box(x, y, w, h, color, r = 0) {
  c.fillStyle = color;
  c.beginPath();
  c.roundRect(x, y, w, h, r);
  c.fill();
}
function label(text, x, y, size, color = paper, align = 'left', font = 'Label') {
  c.font = size + 'px ' + font;
  c.textAlign = align;
  c.fillStyle = color;
  c.fillText(text, x, y);
}
let talk = prepare({
  lips: dir + '/lip.json',
  pcm: dir + '/samples.pcm',
  frame: 'face',
  move: 'idle',
  emotion: 'neutral',
  lockHead: true,
  background: paper,
  timeline: [
    { at: 2.4, emotion: 'skeptical', fade: 0.4 },
    { at: 4.2, emotion: 'disappointed', fade: 0.5 },
  ],
});
const phrases = [
  [0, 'WHEN I FIRST'],
  [1.17, 'ARRIVED TO'],
  [1.76, 'AMERICA,'],
  [2.94, 'I ACCIDENTALLY'],
  [3.6, 'SHRUNK'],
  [4.22, 'HALF MY'],
  [4.76, 'WARDROBE.'],
];
function draw(t) {
  box(0, 0, 1280, 720, ink);
  if (t < 5.6) {
    rig.render(face.getContext('2d'), at(talk, t));
    c.drawImage(face, 29, 30);
    label('R U N E     /     S T E V A N', 710, 100, 20, gold, 'left', 'Sans');
    label('01    SPEECH', 710, 254, 34, gold);
    let str = phrases.filter(([s]) => t >= s).pop()[1];
    label(str, 710, 356, 78, paper);
    box(710, 430, 490, 2, '#635844');
    box(710, 430, (490 * t) / 5.6, 3, gold);
    label('Head locked    /    Original voice', 710, 497, 23, paper, 'left', 'Sans');
    label('60 FPS     •     9 MOUTH SHAPES', 710, 630, 18, gold, 'left', 'Sans');
    return;
  }
  let section = Math.floor((t - 5.6) / 4),
    u = t - 5.6 - section * 4;
  let groups = [
    [
      ['idle', 'neutral', 'nod', 'grin'],
      ['idle', 'curious', 'shake head', 'skeptical'],
      ['idle', 'deadpan', 'laugh', 'laughing'],
    ],
    [
      ['idle', 'surprised', 'double take', 'shocked'],
      ['idle', 'sad', 'idle', 'crying'],
      ['idle', 'focused', 'idle', 'angry'],
    ],
    [
      ['wave', 'pleased', 'peace', 'wink'],
      ['think', 'curious', 'shrug', 'confused'],
      ['check phone', 'skeptical', 'facepalm', 'embarrassed'],
    ],
    [
      ['walk', 'focused', 'run', 'focused'],
      ['jump', 'delighted', 'celebrate', 'grin'],
      ['point', 'neutral', 'dance', 'pleased'],
    ],
  ];
  label('R U N E    /    S T E V A N', 39, 55, 18, gold, 'left', 'Sans');
  label(
    ['02    EXPRESSIONS', '03    REACTIONS', '04    GESTURES', '05    MOVEMENT'][section],
    1240,
    62,
    40,
    paper,
    'right',
  );
  let full = section >= 2,
    blend = (u - 1.66) / 0.49;
  groups[section].forEach(([a, b, d, e], i) => {
    let x = 30 + i * 411;
    box(x, 96, 397, 572, paper, 15);
    rig.render(small.getContext('2d'), {
      time: u,
      frame: full ? 'full' : 'face',
      fromMove: a,
      fromEmotion: b,
      move: d,
      emotion: e,
      blend,
      zoom: full ? 0.99 : 0.9,
      carry: i == 1 ? 'waist' : 'crossbody',
      shadow: full,
    });
    c.drawImage(small, x, 103);
    box(x + 32, 585, 333, 1, '#b69e7a');
    let title = full ? (blend < 0.5 ? a : d) : blend < 0.5 ? b : e;
    label(title.toUpperCase(), x + 198, 641, 44, rust, 'center');
  });
  box(30, 695, (1219 * u) / 4, 3, gold);
}
async function main() {
  for (let i = 0; i < 1296; i++) {
    draw(i / 60);
    if (!process.stdout.write(stage.data())) await once(process.stdout, 'drain');
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
