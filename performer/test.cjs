const assert = require('node:assert/strict');
const { rig, createCanvas } = require('./render.cjs');
const stage = createCanvas(180, 200),
  ctx = stage.getContext('2d');
for (const move of rig.moves) {
  for (let i = 0; i < 18; i++) {
    rig.render(ctx, { move, time: i / 9, texture: false });
    const data = stage.data();
    let painted = 0;
    for (let k = 3; k < data.length; k += 4) {
      if (!data[k]) continue;
      let x = (k >> 2) % 180,
        y = Math.floor((k >> 2) / 180);
      assert(x > 0 && x < 179 && y > 0 && y < 199, 'Cropped ' + move + ' at ' + i / 9);
      painted++;
    }
    assert(painted > 600, move);
  }
}
for (let emotion of rig.emotions) rig.render(ctx, { emotion, time: 0.35, frame: 'face' });
// Locking the head keeps all pixels above the jaw fixed, even on a loud vowel.
function top(t, v) {
  rig.render(ctx, { frame: 'face', lockHead: true, time: t, mouth: rig.mouths[v], blink: 0 });
  return Buffer.from(stage.data().subarray(0, 98 * 180 * 4));
}
assert.deepEqual(top(0.2, 'X'), top(1.6, 'D'));
let prev = 0;
for (let i = 0; i < 120; i++) {
  const [a] = rig.speech(
    [
      { value: 'D', start: 0.2, end: 0.63 },
      { value: 'A', start: 0.63, end: 0.99 },
    ],
    i / 120,
  );
  assert(Math.abs(a - prev) < 0.18, 'Discontinuous jaw');
  prev = a;
}
console.log('Framing, expressions, head lock and mouth interpolation passed');
