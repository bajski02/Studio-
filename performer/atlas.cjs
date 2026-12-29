// Scale-independent source -> Godot 4 SpriteFrames with one horizontal strip per clip.
const { rig, createCanvas } = require('./render.cjs'),
  fs = require('fs'),
  path = require('path');
let out = process.argv[2],
  names = process.argv.slice(3);
if (!out || !names.length || names.some((n) => !rig.moves.includes(n)))
  throw Error('Usage: node atlas.cjs DIRECTORY wave walk ...');
fs.mkdirSync(out, { recursive: true });
const w = 256,
  h = 288,
  cols = 8,
  count = 60;
let header = '[gd_resource type="SpriteFrames" format=3]\n',
  resources = '',
  animations = [];
for (let [i, n] of names.entries()) {
  let id = 'clip' + i,
    file = id + '.png',
    strip = createCanvas(cols * w, Math.ceil(count / cols) * h),
    tile = createCanvas(w, h),
    frames = [];
  header += '\n[ext_resource type="Texture2D" path="' + file + '" id="' + id + '"]\n';
  for (let j = 0; j < count; j++) {
    rig.render(tile.getContext('2d'), { time: j / 30, move: n, emotion: 'pleased' });
    let x = (j % cols) * w,
      y = Math.floor(j / cols) * h;
    strip.getContext('2d').drawImage(tile, x, y);
    const sub = id + '_' + j;
    resources +=
      '\n[sub_resource type="AtlasTexture" id="' +
      sub +
      '"]\natlas = ExtResource("' +
      id +
      '")\nregion = Rect2(' +
      [x, y, w, h].join(', ') +
      ')\n';
    frames.push('{"duration":1.0, "texture":SubResource("' + sub + '")}');
  }
  fs.writeFileSync(path.join(out, file), strip.toBuffer('image/png'));
  animations.push(
    '{"name":&"' + n + '", "loop":true, "speed":30.0, "frames":[' + frames.join(',') + ']}',
  );
}
fs.writeFileSync(
  path.join(out, 'Stevan.tres'),
  header + resources + '\n[resource]\nanimations = [' + animations.join(',\n') + ']\n',
);
