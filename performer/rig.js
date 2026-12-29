// Stevan • local coordinates in drawing units. Pose and speech are independent.
const Stevan = (() => {
  const { PI, sin, cos, exp, abs, min, max, sqrt } = Math,
    rad = PI / 180;
  const mix = (a, b, t) => a + (b - a) * t,
    sat = (x) => max(0, min(1, x)),
    smooth = (x) => ((x = sat(x)), x * x * (3 - 2 * x)),
    pulse = (x, w) => exp(-(x * x) / (w * w));
  let c;
  const ink = '#251e1c',
    hair = '#302825',
    light = '#fbdfb8',
    skin = '#efbd91',
    shade = '#bf8062',
    brown = '#794636',
    ember = '#a34937',
    deep = '#602f2a',
    gold = '#d3ac6d';
  const cache = new Map();
  function path(s) {
    if (s instanceof Path2D) return s;
    if (cache.has(s)) return cache.get(s);
    let a = new Path2D(s);
    if (cache.size < 1500) cache.set(s, a);
    return a;
  }
  function p(s, f = null, w = 2, col = ink) {
    let a = path(s);
    if (f) {
      c.fillStyle = f;
      c.fill(a);
    }
    if (w) {
      c.strokeStyle = col;
      c.lineWidth = w;
      c.stroke(a);
    }
    return a;
  }
  const fill = (s, f) => p(s, f, 0),
    line = (s, w = 1, col = ink) => p(s, null, w, col);
  function ell(x, y, a, b, f, w = 0, col = ink) {
    let s = new Path2D();
    s.ellipse(x, y, max(0.01, a), max(0.01, b), 0, 0, 2 * PI);
    return p(s, f, w, col);
  }
  function local(x, y, angle, sx, sy, draw) {
    c.save();
    c.translate(x, y);
    c.rotate(angle * rad);
    c.scale(sx, sy);
    draw();
    c.restore();
  }
  function clip(a, draw) {
    c.save();
    c.clip(path(a));
    draw();
    c.restore();
  }
  function grad(x, y, u, v, ...cols) {
    let g = c.createLinearGradient(x, y, u, v);
    cols.forEach((v, i) => g.addColorStop(i / (cols.length - 1), v));
    return g;
  }
  function hatch(a, x, y, w, h, step = 4, col = '#251b1960', dx = 24) {
    clip(a, () => {
      let b = new Path2D();
      for (let i = -abs(dx); i < w + abs(dx); i += step) {
        b.moveTo(x + i, y);
        b.lineTo(x + i + dx + 1.6 * sin(i), y + h);
      }
      line(b, 0.83, col);
    });
  }
  // [smile, resting jaw, brow elevation, inner brow raise, asymmetry, lids, gaze X/Y, blush]
  const emotions = {
    neutral: [0, 0, 0, 0, 0, 1, 0, 0, 0],
    pleased: [0.65, 0, 2, 0, 1, 0.8, 0, 0, 0.3],
    grin: [1, 0.32, 5, 0, 1, 0.64, 0, 0, 0.3],
    delighted: [1, 0.85, 10, 1, 0, 0.81, 0, 0, 0.5],
    laughing: [1, 1, 1, 3, 0, 0.07, 0, 0, 0.7],
    smug: [0.59, 0, 1, -4, 6, 0.55, -0.35, 0, 0],
    skeptical: [-0.18, 0, 1, -3, 10, 0.7, 0.25, 0, 0],
    deadpan: [-0.06, 0, -1, 0, 0, 0.51, 0, 0, 0],
    confused: [-0.35, 0.23, 0, 3, -9, 0.88, -0.42, 0.1, 0],
    curious: [0.12, 0.11, 6, 0, 5, 1.17, 0.5, -0.35, 0],
    surprised: [0, 0.68, 12, 1, 0, 1.36, 0, 0, 0],
    shocked: [-0.36, 1, 14, 3, 0, 1.48, 0, 0, 0.08],
    anxious: [-0.42, 0.2, 4, 8, 2, 1.22, -0.48, 0, 0.1],
    scared: [-0.73, 0.62, 6, 9, 0, 1.5, 0, -0.25, 0],
    sad: [-0.85, 0, -2, 9, 0, 0.8, 0, 0.62, 0],
    crying: [-0.9, 0.32, -1, 10, 0, 0.15, 0, 0.44, 0.6],
    disappointed: [-0.5, 0, -3, 5, 0, 0.55, 0, 0.68, 0],
    angry: [-0.7, 0.1, -5, -10, 0, 0.84, 0, 0, 0.55],
    furious: [-0.65, 0.87, -5, -11, 1, 1.16, 0, 0, 0.86],
    disgusted: [-0.63, 0.21, -3, -7, 6, 0.53, -0.53, 0.26, 0.23],
    embarrassed: [0.36, 0.1, -2, 5, -4, 0.67, 0.58, 0.56, 1],
    tired: [-0.21, 0.08, -3, 4, 0, 0.37, 0.05, 0.43, 0],
    bored: [-0.14, 0, 0, 0, 0, 0.49, 0.68, -0.3, 0],
    focused: [-0.12, 0, -4, -5, 0, 0.76, 0.05, -0.04, 0],
    proud: [0.55, 0, 1, -2, 3, 0.79, 0.03, -0.35, 0.04],
    relieved: [0.6, 0.14, 1, 4, 0, 0.22, 0, 0, 0.21],
    wink: [0.76, 0.08, 1, 0, 7, 0.83, 0, 0, 0.2],
    suspicious: [-0.3, 0, -3, -4, 4, 0.51, 0.92, 0.08, 0],
    hopeful: [0.34, 0.06, 4, 6, 0, 1.16, 0, -0.38, 0.2],
    embarrassedSmile: [0.8, 0.32, 3, 5, 0, 0.94, -0.69, 0.4, 0.9],
    unimpressed: [-0.33, 0, -1, -2, -6, 0.38, 0, 0, 0],
  };
  // Rhubarb-compatible mouth poses: jaw, width, rounding, teeth, lower lip, tongue.
  const mouths = {
    X: [0, 1, 0, 0, 0, 0],
    A: [0, 0.91, 0, 0, 1, 0],
    B: [0.17, 1.08, 0, 1, 0, 0],
    C: [0.47, 1.09, 0, 0.88, 0, 0],
    D: [0.94, 1, 0, 0.65, 0, 0.14],
    E: [0.64, 0.71, 0.79, 0.23, 0, 0],
    F: [0.28, 0.48, 1, 0, 0, 0],
    G: [0.15, 0.96, 0, 0.98, 1, 0],
    H: [0.42, 1, 0, 0.7, 0, 1],
  };
  function speech(cues, t) {
    if (!cues?.length) return null;
    let lo = 0,
      hi = cues.length;
    while (lo < hi) {
      let m = (lo + hi) >> 1;
      if (cues[m].end < t - 0.092) lo = m + 1;
      else hi = m;
    }
    const weights = {};
    let total = 0;
    for (let i = lo; i < cues.length && cues[i].start < t + 0.092; i++) {
      let { start, end, value } = cues[i],
        w = smooth((t - start + 0.074) / 0.126) * smooth((end - t + 0.057) / 0.126);
      if (!mouths[value]) continue;
      if (value === 'A') w *= 2.7;
      weights[value] = (weights[value] || 0) + w;
      total += w;
    }
    weights.X = (weights.X || 0) + max(0, 1 - total);
    return mouths.X.map(
      (_, i) => Object.keys(weights).reduce((v, k) => v + weights[k] * mouths[k][i], 0) / max(1, total),
    );
  }
  function eye(side, e, blink, dx, dy) {
    let [, , lift, arch, asym, lids, gx, gy] = e;
    let k = lids * (1 - blink),
      top = -10 * k,
      bottom = 7 * k,
      tilt = arch * 0.91;
    // local x points away from the nose
    let shape = `M-18 2 Q-4 ${top * 1.85 - 3} 18 -1 Q2 ${bottom * 1.75 + 2} -18 2Z`;
    if (k > 0.12) {
      fill(shape, '#f9e8cd');
      clip(shape, () => {
        let x = -2 + side * (gx + dx) * 9,
          y = -0.5 + (gy + dy) * 5;
        ell(x, y, 7.4, 8.3, '#825231', 1.6);
        ell(x, y - 1, 4.8, 6, ink);
        fill(`M-22 -22H21V${top + 6} Q0 ${top + 1} -22 ${top + 8}`, '#56342b52');
        ell(x - side * 2.4, y - 3, 1.85, 1.75, '#fff6da');
        ell(x + side * 2.6, y + 2, 0.8, 0.8, light);
      });
      line(`M-18 2 Q-4 ${top * 1.85 - 3} 18 -1 l4 -2`, 2.65);
      line(`M-15 3 Q2 ${bottom * 1.75 + 1} 17 0`, 1.2);
      line(`M-14 ${top + 2} Q0 ${top - 11} 16 ${top - 2}`, 1.17, brown);
    } else line('M-17 1 Q0 7 20 -1', 2.8);
    line(`M-8 ${bottom + 5} Q5 ${bottom + 8} 13 ${bottom + 4}`, 1.1, '#935740');
    if (e[0] > 0.5) line('M20 2l7 -1 M19 4l6 3', 1.15, brown);
    local(0, -20 - lift + side * asym, tilt * 2.1, 1, 1, () => {
      fill('M-21 2 Q-22 -4 -17 -5 C-3 -8 8 -11 16 -6 L25 2 Q16 -2 11 -2 Q4 -2 -15 4 Q-20 5 -21 2', ink);
      line('M-19 1l-3 -6 M-17 -1l-3 -6 M-12 -2l-4 -5 M-7 -3l-3 -5 M14 -4l10 7', 1.1, hair);
      line('M-12 -3Q2 -7 10 -6 M-4 -2L4 -4', 0.83, '#85654f');
    });
  }
  function lips(m, smile, asym) {
    let [op, width, round, teeth, press, tongue] = m;
    let w = 22 * width + 6 * smile * (1 - round),
      h = 20 * op,
      l = -smile * 6 + asym * 0.32,
      r = -smile * 6 - asym * 0.32;
    let cy = -1 - 2.2 * round;
    let upper = `M${-w} ${l} C${-w * 0.68} ${cy - op * 3} ${-w * 0.38} ${cy - 1.2} 0 ${cy} C${w * 0.4} ${cy - 1.2} ${w * 0.72} ${cy - op * 3} ${w} ${r}`;
    let inner = upper + ` C${w * 0.67} ${cy + h * 1.32} ${-w * 0.67} ${cy + h * 1.32} ${-w} ${l} Z`;
    // Lower lip lies on moving mandible, behind the oral cavity
    let bottom = cy + h * 0.98 - (l + r) * 0.08;
    fill(
      `M${-w} ${l} Q0 ${bottom * 2 + 9 - press * 2} ${w} ${r} Q0 ${bottom * 1.35 + 1} ${-w} ${l}`,
      '#b26c55',
    );
    if (op > 0.025) {
      p(inner, '#351b1b', 1.25);
      clip(inner, () => {
        let ty = cy + h + 4 - tongue * 6;
        ell(0, ty, w * 0.69, 6 + tongue * 2, '#ad5950', 1, '#6b302e');
        let d = teeth * min(6, h * 0.94) + 2 * max(0, smile);
        fill(
          `M${-w * 0.91} -14 H${w * 0.9} V${cy + d - 2} Q0 ${cy + d + 1.8} ${-w * 0.91} ${cy + d - 2}Z`,
          grad(0, -5, 0, 6, '#c9a083', '#fff2d4'),
        );
      });
    }
    line(upper, 1.85);
    line(`M-9 ${bottom + 2} q8 2 16 0`, 1, '#f4c092');
    if (smile > 0.3) {
      line(`M${-w - 3} ${l - 2}l-1 5 M${w + 2} ${r - 3}l2 5`, 1.2, brown);
    }
  }
  function head(e, m, blink, dx, dy, yaw, tear, wink) {
    let [smile, , lift, , , lids, , , flush] = e,
      j = m[0] * 12,
      x = 10 + yaw * 11;
    // back hair and high knot
    p('M-68 132 Q-89 101 -66 70 Q-64 28 -19 30 Q31 12 65 53 L74 107Z', hair, 3);
    local(-52, 47, -13, 1, 1, () => {
      p(
        'M-14 28 C-48 22 -52 -9 -29 -22 Q-10 -39 9 -31 Q33 -34 39 -10 Q35 13 17 26Z',
        grad(-21, -27, 10, 29, '#6b5341', ink, hair),
        2.7,
      );
      for (let i = 0; i < 12; i++)
        line(
          `M${-30 + i * 3} 21 Q${-57 + i * 3} ${-20 - i} ${-12 + i * 4} ${-24 + i * 1.5} Q${12 + i * 3} -17 11 20`,
          1.1,
          i % 3 ? '#191715' : '#99765a',
        );
      line(
        'M-28 16 Q-53 11 -56 -9 M-32 19 Q-62 16 -59 -14 M8 -26 Q35 -38 32 -16 M-5 -27 Q20 -48 25 -24',
        1.4,
      );
    });
    let face = `M-67 89 Q-58 46 2 47 Q67 42 74 93 L76 145 L65 ${185 + j * 0.25} Q60 ${203 + j} ${26 + x} ${219 + j} Q${x + 5} ${232 + j} ${x - 20} ${221 + j} L-55 ${193 + j * 0.6} Q-70 179 -68 155Z`;
    p(face, grad(-67, 145, 64, 125, '#aa674d', '#e7aa7d', '#f4cc9f', '#fce0b6', '#e6ab80'), 3.2);
    clip(face, () => {
      fill('M-69 139 L-50 119 Q-51 80 -30 62 L21 54 L-53 45Z', '#88482c85');
      fill('M-44 160 Q-22 179 0 155 Q-20 165 -35 149Z', '#e59e77');
      hatch('M-70 184L-60 107L-38 157L-45 193Z', -80, 100, 65, 100, 3, '#37231c55', -34);
      for (let side of [-1, 1]) {
        let ex = x + side * 32;
        if (flush) {
          c.save();
          c.globalAlpha *= flush * 0.56;
          ell(ex + side * 5, 156, 17, 7, '#d96450');
          c.restore();
        }
        local(ex, 135, side * 1, side * (side === 1 ? 0.92 : 1), 1, () => {
          fill('M-21 8Q-35 -27 4 -27Q22 -25 23 -12 Q-7 -22 -21 8', '#a4563b55');
          eye(side, e, side == 1 ? max(blink, wink) : blink, dx, dy);
          if (tear) {
            c.save();
            c.globalAlpha *= tear;
            p('M5 6Q3 21 7 32Q10 42 5 44Q0 44 2 34L2 7', '#e4ecdb', 0.7, '#885e48');
            c.restore();
          }
        });
      }
      if (lift > 5) line(`M${x - 19} 86 q19 -6 39 1 M${x - 12} 91 q12 -4 26 0`, 1, '#b77b59');
    });
    // ear, beard silhouette with moving jaw
    local(-66, 147, -9, 1, 1, () => {
      p('M3 -17C-17 -37 -28 -12 -13 9Q-6 24 4 16', skin, 2.5);
      line('M-14 -8 Q-14 -21 -4 -11 L-9 -2 Q-3 1 -5 6', 2, brown);
    });
    let beard = `M-57 127Q-48 169 -29 176 L${x - 27} 177 Q${x - 5} 184 ${x + 23} 176Q60 171 71 147 L66 ${187 + j * 0.4} Q58 ${211 + j} ${x + 19} ${226 + j}Q${x + 5} ${235 + j} ${x - 14} ${228 + j}L-50 ${201 + j * 0.55}Q-64 189 -57 127Z`;
    p(beard, grad(-55, 158, 42, 228, '#463124', '#362a23', '#574132', '#28211e'), 2.2);
    hatch(beard, -80, 147, 180, 100, 3.1, '#100e0ba6', 25);
    clip(beard, () => {
      for (let k = 0; k < 28; k++) {
        let a = -54 + 4.2 * k,
          b = 177 + sin(k * 14) * 9;
        line(`M${a} ${b}l6 11 M${a + 1} ${b + 24}l4 8`, 1, '#b78f665c');
      }
    });
    local(x + 2, 190, 0, 1, 1, () => {
      fill(
        `M-33 -3 Q-18 -24 1 -21 Q27 -22 32 -2 Q23 ${16 + j} 1 ${15 + j} Q-23 ${18 + j} -33 -3`,
        grad(-32, 0, 33, 0, '#976047', '#e5aa7e', '#f0bf8c', '#92533a'),
      );
      lips(m, smile, e[4]);
      let up = smile * 6;
      fill(
        `M-37 2 Q-29 -17 -7 -16L0 -13 Q20 -23 34 ${2 - up} Q22 ${-6 - up} 3 -6 L0 -9 L-3 -6 Q-25 ${-9 - up} -37 2`,
        hair,
      );
      line('M-26 -6l12 -6 M-22 -6l11 -5 M8 -12l10 3 M13 -13l12 6', 0.95, '#8d6d53');
      line(`M-8 ${13 + j}q8 2 16 0`, 2.5, hair);
    });
    local(x + 2, 137, 0, 1, 1, () => {
      fill('M0 -9 L-5 17L-13 27 Q-8 34 6 33L15 25Z', '#c78461');
      fill('M2 -6L12 23L-3 24Z', '#ffdfaf');
      line('M4 -6 Q6 9 14 21 Q17 25 8 28 L2 32 Q-3 28 -9 28 M-13 26q-1 -4 4 -6 M14 27q5 0 3 -5', 1.85);
    });
    // shaved temple, swept hair and individual graphite strokes
    let temple = p('M-67 124Q-77 77 -58 68L-27 53Q-54 87 -49 114L-55 140L-59 132Z', '#634b3c', 2);
    hatch(temple, -90, 55, 80, 80, 2.8, '#2e201c', -32);
    p(
      'M-61 97Q-68 56 -39 47C-4 18 66 21 74 68Q83 79 75 108L63 80 Q50 67 28 71Q-18 69 -30 59Q-40 94 -61 97Z',
      grad(-22, 30, -23, 95, ink, '#503e31', hair),
      2.5,
    );
    for (let i = 0; i < 10; i++) {
      line(
        `M-39 ${52 + i * 0.53} C${-13 + i} ${8 + i * 6} ${66 - i} ${21 + i * 5} ${73 - i * 0.7} ${69 + i * 0.85}`,
        i % 3 ? 1.5 : 1,
        i % 3 ? '#251e1c' : '#947559',
      );
      line(`M-33 57 Q-66 ${60 + i * 2} ${-65 + i} ${84 + i}`, 1.15, i % 2 ? '#997a5b' : ink);
    }
    line(
      'M-6 45 Q15 29 44 44 M2 44 Q15 37 26 41 M-21 53 Q7 68 37 64 M68 55Q88 63 82 97',
      1.2,
      '#cda97988',
    );
    line('M64 50Q88 63 85 83 M-55 83Q-77 95 -90 80', 1.3);
  }
  function pack() {
    // wide webbing and center-release buckle
    p('M-128 16L125 16L128 40H-130Z', '#544e41', 3);
    p(
      'M-111 47Q-113 24 -99 -10L-82 -34Q-70 -48 -46 -49H56Q77 -47 87 -30L107 -3L104 36L80 51L-85 54Z',
      grad(-110, 12, 98, -5, '#514739', '#80725b', '#504838'),
      3,
    );
    hatch('M-104 26L-85 -28 L83 -28L101 28Z', -100, -35, 200, 73, 3.3, '#e4cea833', -29);
    line('M-97 -1Q-85 -37 -59 -39H55Q75 -37 85 -16', 5);
    line('M-97 -1Q-85 -37 -59 -39H55Q75 -37 85 -16', 1.25, gold);
    p(
      'M-80 -7Q-78 -24 -65 -25H63Q76 -24 78 -10L72 38Q71 48 56 49H-58Q-75 46 -76 36Z',
      grad(0, -25, 0, 49, '#bca681', '#7c715c', '#5a503f'),
      2.8,
    );
    line('M-72 0H67 M-63 42H48', 1.1, '#e3cc9a');
    line('M-70 -7H69', 5);
    for (let i = -65; i < 64; i += 4) line(`M${i} -9v3`, 1.7, '#a79b80');
    for (let [x, y] of [
      [-55, -8],
      [-76, -33],
    ])
      local(x, y, 8, 1, 1, () => {
        p('M-4 0H4L6 13Q0 21 -5 13Z', gold, 1.9);
        line('M0 6v5', 2);
      });
    line('M42 7l17 14-14 13 M59 7L42 21l15 13', 2.9);
    p('M-85 48Q-96 70 -75 77H71Q89 64 76 46Z', grad(0, 46, 0, 77, '#91816a', '#d6bc96', '#8b795d'), 2.7);
    ell(-77, 62, 13, 15, '#c7b28b', 2.3);
    line('M-81 71Q-95 58 -80 52Q-67 50 -70 66Q-77 76 -82 63Q-82 56 -76 59L-77 65', 1.6);
    for (let x of [-44, 45]) {
      local(x, 47, 0, 1, 1, () => {
        p('M-7 -2H6L9 31H-6Z', '#463f31');
        p('M-10 4H10V17H-10Z', '#352f27', 1.7);
        line('M-6 9H5', 2, gold);
      });
    }
  }
  function body(waist) {
    let coat = p(
      'M-61 253Q-143 251 -138 316L-109 432L-116 498L-106 528Q0 553 106 529L117 497L108 420L134 316Q139 267 59 251Z',
      grad(-120, 425, 116, 398, deep, '#9f4636', '#c96a50', '#944130', '#763325'),
      3.6,
    );
    clip(coat, () => {
      hatch(coat, -150, 280, 300, 255, 4, '#ffe2ba18', 124);
      fill(
        'M-127 322L-75 404L-105 392L-59 445L-95 437L-75 466L-112 484Z M121 329L87 398L107 396L56 454L106 435Z',
        '#4c29265c',
      );
      line(
        'M-119 327L-96 358L-107 331 M-109 408L-60 445 M106 439l-35 14 M-98 484Q-32 512 0 502 M69 514l50 -29',
        2,
        '#592c25',
      );
      p(
        'M-61 423L65 423Q70 463 98 471L88 500Q-6 518 -90 501L-98 471Q-65 453 -61 423Z',
        '#80332855',
        1.75,
        deep,
      );
      line('M-92 472Q-62 456 -55 427M58 429Q63 459 91 474', 2, '#e39771');
      p('M-117 502Q-11 527 116 502L109 534Q4 557 -109 535Z', '#762f25', 2.6);
      for (let i = -110; i <= 110; i += 5) line(`M${i} ${518 - i * i * 0.001}v19`, 1, '#51201b');
    });
    p(
      'M-61 273Q-127 259 -100 211Q-80 169 -32 205L47 199Q114 188 103 245L80 278L7 311Z',
      grad(-46, 201, 5, 305, deep, '#843a2d', '#ce7154'),
      3,
    );
    p(
      'M-55 213Q-23 236 40 207L41 244L79 260L9 303L-67 251L-47 237Z',
      grad(-16, 222, -4, 278, brown, skin),
      2.4,
    );
    p(
      'M-75 209Q-89 246 18 291L7 311Q-27 294 -92 265Q-121 251 -102 222Q-90 204 -75 209Z',
      grad(-56, 237, -75, 269, '#cc6b50', deep),
      2.5,
    );
    p('M71 208Q122 246 -1 304L12 314Q97 282 108 249Q116 215 71 208Z', '#9e4635', 2.7);
    line('M-97 228Q-101 243 -61 263L-5 294 M26 300Q92 258 98 241', 1.7, '#e7926c');
    for (let x of [-25, 37]) {
      ell(x, 298, 5, 5, gold, 1.9);
      let s = `M${x} 298q-6 20 1 59`;
      line(s, 6);
      line(s, 2.5, '#e6b890');
      line(`M${x + 1} 354v9`, 4);
    }
    line('M56 313l13 12-13 14 M69 313l-13 12 13 14', 2.4);
    if (!waist) {
      p('M90 254Q67 288 60 331L-122 446L-112 474L91 356Q98 304 116 270Z', '#493e32', 3);
      line('M95 263Q79 299 72 334M110 271Q92 314 88 344', 1.5, '#ad9572');
      local(87, 296, 19, 1, 1, () => {
        p('M-17 -13H17V13H-17Z', '#332b23', 3);
        line('M-11 -6H11V6H-11Z', 3, '#96856b');
      });
    }
    local(0, waist ? 503 : 396, waist ? 2 : -25, 1, 1, pack);
  }
  function hand(kind) {
    const fist = ['fist', 'thumb', 'point', 'peace', 'phone', 'hold'].includes(kind);
    if (kind === 'phone') {
      p('M-21 11L-25 -71Q-25 -78 -18 -78H20Q26 -78 26 -72L23 12Z', '#303435', 3);
      ell(-12, -66, 6, 6, '#191b1b', 2, '#908977');
    }
    p(
      'M-14 1Q-26 -21 -19 -36Q-15 -48 7 -46Q23 -43 21 -24L13 0Q0 8 -14 1',
      grad(-21, -7, 21, -23, shade, skin, light),
      2.2,
    );
    for (let i = 3; i >= 0; i--) {
      let x = -15 + 10 * i,
        ext = !fist || (kind === 'point' && i === 0) || (kind === 'peace' && i < 2);
      let L = ext ? [36, 41, 37, 28][i] * (kind === 'relax' ? 0.78 : 1) : -2;
      let angle = ext ? (i - 1.5) * (kind === 'peace' ? 21 : kind === 'relax' ? 3 : 8) : 0;
      local(x, -36 + (i === 3 ? 4 : 0), angle, 1, 1, () => {
        if (ext) {
          p(`M-5 3L-5 ${-L + 6} Q-4 ${-L - 4} 3 ${-L + 1}Q6 ${-L + 3} 5 ${-L + 10}L5 4`, skin, 1.85);
          line(`M-4 ${-L * 0.45}l5 -1`, 0.9, brown);
        } else p('M-5 -2Q-7 -11 0 -10Q6 -10 5 -3L5 10Q-1 19 -5 11Z', skin, 1.9);
      });
    }
    if (kind === 'thumb') p('M-17 -11Q-38 -28 -30 -63Q-29 -75 -21 -69L-15 -39L-4 -32', skin, 2.2);
    else if (fist) p('M-19 -12L-23 -29Q-22 -36 -15 -35L6 -28Q13 -24 5 -18L-10 -20L-5 -13', skin, 2);
    else {
      p('M-13 0Q-19 -6 -26 -17L-38 -31Q-38 -39 -30 -38L-17 -29Q-5 -23 -6 -13', skin, 2.2);
      line('M-4 -24q11 1 18 -7 M-2 -18l10 -3', 1, brown);
    }
  }
  function limb(s, angles) {
    let [a, b, h, k, length = 112] = angles;
    local(115 * s, 303, 0, s, 1, () => {
      local(0, 0, -a, 1, 1, () => {
        local(0, 0, 0, 1, length / 112, () => {
          let sleeve = p(
            'M-29 2Q-26 -45 0 -40Q29 -36 35 4L34 83L40 101L31 124Q-4 142 -31 115L-33 83L-29 2Z',
            grad(-31, 11, 35, 2, deep, ember, '#c96c51', '#893929'),
            3,
          );
          hatch(sleeve, -38, 0, 77, 125, 4, '#431b1839', -53);
          line('M8 -32Q27 -12 22 48M-25 56L-12 91L-23 85M28 66L26 99', 1.7, deep);
        });
        local(0, length, a - b, 1, 1, () => {
          p(
            'M-28 -5Q-18 -36 20 -23L33 -5L29 46L32 69L21 107H-23L-32 74L-29 51L-36 24Z',
            grad(-33, 39, 36, 39, deep, ember, '#c96749', '#7d3226'),
            3,
          );
          line('M-24 10Q-7 -3 18 6M-29 34L2 57L-17 51M24 61L12 79L27 70M-22 87L9 77', 2, deep);
          local(0, 113, b + 180 - h, 1, 1, () => hand(k));
          p('M-25 94Q-3 101 25 94L20 119Q0 127 -21 120Z', deep, 2.7);
          for (let i = -18; i < 22; i += 5) line(`M${i} 101v16`, 1.1, '#cb7959');
        });
      });
    });
  }
  function leg(s, hipX, hipY, footX, footY, angle) {
    let dx = footX - hipX,
      dy = footY - hipY,
      d = Math.hypot(dx, dy);
    let bend = sqrt(max(0, 143 * 143 - (d * d) / 4)) * (angle === 0 ? 0.36 : 1),
      dir = angle === 0 ? s : 1;
    let kx = hipX + dx * 0.5 + (dir * bend * dy) / d,
      ky = hipY + dy * 0.5 - (dir * bend * dx) / d;
    function segment(x, y, u, v, w, thigh) {
      local(x, y, -Math.atan2(u - x, v - y) / rad, s, Math.hypot(u - x, v - y) / 143, () => {
        let pants = p(
          thigh
            ? 'M-51 -15Q-11 -59 47 -15L50 69L42 112L45 130Q43 166 0 169Q-42 167 -43 130L-49 103Z'
            : 'M-39 0Q-42 -28 2 -30Q42 -26 39 11L30 97L34 112L27 141H-27L-32 118L-29 102Z',
          grad(-46, 0, 41, 12, '#38352f', '#605848', '#786c58', '#49443a'),
          3.5,
        );
        hatch(pants, -51, -12, 106, 175, 4, '#261f1a40', -49);
        if (thigh) {
          p('M6 27L49 21L53 87L14 96Z', '#655b4b', 2.3);
          p('M4 23L51 17L53 37L30 47L4 42Z', '#817360', 2);
          ell(29, 38, 3, 3, ink);
          line('M21 55L26 86 M31 50L36 82 M-43 74L-23 93L-39 85', 1.7);
        } else {
          line('M-31 5L19 25L-18 21M-23 35L30 44 M25 80L-13 103L21 95M-31 107L23 126', 2.6, '#342b26');
          p('M-32 117L32 123L28 143H-25Z', '#423c33', 2);
        }
      });
    }
    segment(hipX, hipY, kx, ky, 45, true);
    segment(kx, ky, footX, footY, 33, false);
    local(footX, footY, 0, angle === 0 ? s : 1, 1, () => {
      p(
        'M-29 -11L26 -14L33 4L54 18Q69 20 68 38L-31 40Z',
        grad(-18, 8, 53, 11, '#433b32', '#927958', '#706049'),
        3,
      );
      p('M-32 29Q14 37 68 29L69 42Q22 49 -32 43Z', '#342e29', 3);
      line('M-20 -7L-19 18L3 26M40 12Q27 12 24 31', 2);
      for (let i = 0; i < 4; i++) line(`M${i * 5 - 3} ${i * 6 - 6}l23 -5`, 2.6, '#d0b88a');
      for (let i = -24; i < 62; i += 10) line(`M${i} 44l4 -6`, 3, '#141310');
    });
  }
  // Absolute upper arm, forearm and hand angles in degrees, mirrored per side.
  const rest = [7, -1, 1, 'relax'],
    offer = [20, 109, 104, 'palm'],
    raised = [39, 163, 177, 'palm'],
    hip = [22, -32, -52, 'fist'];
  const moves = {
    idle: [rest, rest],
    talk: [rest, offer],
    explain: [offer, [15, 125, 132, 'point']],
    present: [rest, [54, 100, 102, 'palm']],
    wave: [rest, raised],
    hello: [raised, rest],
    shrug: [offer, offer],
    point: [rest, [55, 92, 93, 'point']],
    'point left': [[55, 92, 93, 'point'], rest],
    'point up': [rest, [16, 156, 180, 'point']],
    'point down': [rest, [42, 20, 0, 'point']],
    'thumbs up': [rest, [22, 146, 174, 'thumb']],
    peace: [[35, 160, 181, 'peace'], rest],
    stop: [rest, [15, 142, 180, 'palm']],
    celebrate: [
      [132, 176, 179, 'fist'],
      [132, 176, 179, 'fist'],
    ],
    cheer: [rest, [66, 165, 164, 'fist']],
    stretch: [
      [140, 181, 173, 'palm'],
      [140, 181, 173, 'palm'],
    ],
    'hands on hips': [hip, hip],
    think: [rest, [-32, -156, -172, 'fist', 69]],
    'check phone': [rest, [24, 148, 183, 'phone']],
    'phone call': [rest, [-60, -186, -181, 'phone', 60]],
    'show bag': [
      [-7, -97, -90, 'point'],
      [-7, -97, -90, 'point'],
    ],
    'hold bag': [
      [-6, -107, -92, 'hold'],
      [-6, -107, -92, 'hold'],
    ],
    'hand on heart': [[-11, -124, -115, 'relax'], rest],
    facepalm: [[-53, -153, -178, 'relax', 67], rest],
    oops: [raised, raised],
    'fist pump': [hip, [57, 161, 166, 'fist']],
    'look around': [rest, rest],
    nod: [rest, rest],
    'shake head': [rest, rest],
    lean: [hip, rest],
    laugh: [[-2, -90, -94, 'relax'], rest],
    bow: [rest, rest],
    walk: [rest, rest],
    run: [rest, rest],
    jump: [raised, raised],
    crouch: [offer, offer],
    dance: [raised, raised],
    'double take': [rest, rest],
    listen: [rest, [-41, -176, -168, 'palm', 47]],
    clap: [
      [-25, -126, -140, 'palm'],
      [-25, -126, -140, 'palm'],
    ],
  };
  function motion(name, t) {
    let [a, b] = (moves[name] || moves.idle).map((arr) => arr.slice()),
      phase = 2 * PI * t,
      breath = sin(phase / 3);
    for (let arm of [a, b]) arm[4] ??= 112;
    let q = sin(phase),
      r = cos(phase),
      h = 0,
      tilt = 0,
      nod = 0,
      yaw = 0,
      shift = 0,
      lean = 0,
      look = 0,
      feet = [
        [-62, 798],
        [62, 798],
      ],
      walk = 0;
    switch (name) {
      case 'wave':
      case 'hello': {
        let w = name === 'wave' ? b : a;
        w[1] += 9 * sin(phase * 1.5);
        w[2] += 25 * sin(phase * 1.5 + 0.36);
        tilt = 5;
        break;
      }
      case 'talk':
      case 'explain':
        b[1] += 12 * sin(phase);
        b[2] += 16 * sin(phase - 0.4);
        a[1] += 6 * r;
        nod = 3 * q;
        break;
      case 'shrug':
        h = -6 * (1 - r);
        a[1] += 10 * (1 - r);
        b[1] += 10 * (1 - r);
        tilt = 7 * q;
        break;
      case 'point':
      case 'point left':
      case 'present':
      case 'point up':
      case 'point down':
        yaw = (name === 'point left' ? -1 : 1) * 0.72;
        look = yaw * 0.49;
        lean = yaw * 3;
        b[0] += 3 * q;
        break;
      case 'celebrate':
      case 'cheer':
      case 'fist pump':
      case 'stretch':
        b[0] += 11 * q;
        b[1] += 9 * r;
        if (name === 'celebrate') a[0] += 11 * q;
        h = 6 * r;
        tilt = 3 * q;
        break;
      case 'nod':
        nod = 9 * sin(phase * 1.5);
        break;
      case 'shake head':
        yaw = sin(phase * 1.5);
        shift = yaw * 4;
        tilt = 4 * yaw;
        break;
      case 'look around':
        yaw = sin(phase / 3);
        look = 0.83 * sin(phase / 3 + 0.38);
        break;
      case 'think':
        tilt = -7;
        look = -0.57;
        nod = 3;
        break;
      case 'check phone':
        tilt = 9;
        nod = 13;
        look = 0.86;
        break;
      case 'phone call':
        tilt = 6;
        break;
      case 'facepalm':
        nod = 12;
        tilt = -5;
        break;
      case 'lean':
        lean = -8;
        shift = -12;
        tilt = -4;
        break;
      case 'bow':
        nod = 15 * (1 - r);
        lean = 5 * (1 - r);
        h = 14 * (1 - r);
        break;
      case 'laugh':
        nod = 5 * sin(phase * 3) - 4;
        h = 3 * sin(phase * 3);
        lean = -3;
        break;
      case 'double take':
        yaw = 0.97 * sin(phase) * pulse((t % 2) - 0.4, 0.44);
        tilt = 10 * yaw;
        shift = 10 * yaw;
        break;
      case 'clap':
        a[0] = b[0] = 10 + 12 * cos(phase * 2);
        a[1] = b[1] = -115;
        a[2] = b[2] = -172;
        break;
      case 'dance':
        lean = 7 * q;
        shift = 22 * q;
        h = 11 * r + 6;
        tilt = -10 * r;
        a[1] += 22 * q;
        b[1] -= 22 * q;
        break;
      case 'crouch':
        h = 89 * (1 - r) * 0.5;
        lean = 3 * q;
        break;
      case 'jump': {
        let u = t % 2;
        h = 50 * pulse(u - 0.39, 0.13) + 40 * pulse(u - 1.13, 0.12);
        let air = max(0, 1 - ((u - 0.76) / 0.31) ** 2);
        h -= 98 * air;
        feet[0][1] -= air * 130;
        feet[1][1] -= air * 105;
        a[0] = b[0] = 12 + 110 * air;
        a[1] = b[1] = 25 + 147 * air;
        a[2] = b[2] = a[1];
        break;
      }
      case 'walk':
      case 'run': {
        let fast = name === 'run',
          z = phase * (fast ? 1.5 : 1),
          stride = fast ? 88 : 61;
        walk = 1;
        lean = fast ? 6 : 2;
        h = (fast ? 18 : 8) + abs(sin(z)) * (fast ? 10 : 6);
        for (let i = 0; i < 2; i++) {
          let s = i ? 1 : -1,
            foot = cos(z) * s;
          feet[i] = [s * 20 + foot * stride, 798 - max(0, -sin(z) * s) * (fast ? 106 : 38)];
          let arm = i ? b : a;
          arm[0] = -(fast ? 47 : 31) * cos(z);
          arm[1] = arm[0] + s * (fast ? 76 : 20);
          arm[2] = arm[1];
          arm[3] = fast ? 'fist' : 'relax';
        }
        break;
      }
    }
    return {
      a,
      b,
      lean,
      shift,
      h,
      feet,
      walk,
      tilt: tilt + 1.05 * breath,
      nod: nod + 1.3 * breath,
      yaw,
      look,
      breath,
    };
  }
  function blend(a, b, t) {
    if (typeof a === 'number') return mix(a, b, t);
    if (typeof a === 'string') return t < 0.5 ? a : b;
    if (Array.isArray(a)) return a.map((v, i) => blend(v, b[i], t));
    return Object.fromEntries(Object.keys(a).map((k) => [k, blend(a[k], b[k], t)]));
  }
  // Fine, stationary pencil grain. Anchored to local drawing space, seeded once.
  let tooth;
  function grain() {
    if (!tooth) {
      let tile =
        typeof document === 'undefined'
          ? require('@napi-rs/canvas').createCanvas(256, 256)
          : document.createElement('canvas');
      tile.width = tile.height = 256;
      const g = tile.getContext('2d'),
        img = g.createImageData(256, 256);
      let seed = 7783;
      for (let i = 0; i < img.data.length; i += 4) {
        seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
        img.data[i] = img.data[i + 1] = img.data[i + 2] = seed > 2147483648 ? 254 : 23;
        img.data[i + 3] = seed % 36;
      }
      g.putImageData(img, 0, 0);
      tooth = tile;
    }
    c.save();
    c.globalCompositeOperation = 'source-atop';
    c.scale(0.52, 0.52);
    c.fillStyle = c.createPattern(tooth, 'repeat');
    c.fillRect(-910, -330, 1820, 2100);
    c.restore();
  }
  function render(ctx, opt = {}) {
    c = ctx;
    let {
      time: t = 0,
      move = 'idle',
      emotion = 'neutral',
      carry = 'crossbody',
      frame = 'full',
      intensity = 1,
    } = opt;
    const width = c.canvas.width,
      height = c.canvas.height;
    c.save();
    c.lineJoin = c.lineCap = 'round';
    c.clearRect(0, 0, width, height);

    let transition = smooth(opt.blend ?? 1);
    let state = blend(motion(opt.fromMove || move, t), motion(move, t), transition);
    let { a, b, lean, shift, h, feet, walk, tilt, nod, yaw, look, breath } = state;
    if (opt.lockHead) {
      tilt = nod = yaw = breath = lean = shift = h = 0;
    } else {
      tilt *= intensity;
      nod *= intensity;
      breath *= intensity;
    }
    let e = blend(
      emotions[opt.fromEmotion] || emotions[emotion] || emotions.neutral,
      emotions[emotion] || emotions.neutral,
      transition,
    );
    let m = opt.mouth || speech(opt.cues, opt.clock ?? t) || [e[1], 1, 0, 0.85, 0, 0];
    if (opt.energy != null) {
      let power = opt.energy;
      m = m.slice();
      m[0] = m[0] * (0.36 + 0.75 * power) + 0.16 * power * (1 - m[4]) * (m[0] > 0.05);
      if (power < 0.05) m[0] = 0;
    }
    let blink = opt.blink ?? max(pulse((t % 6) - 1.73, 0.071), pulse((t % 6) - 4.41, 0.064));
    let z =
      frame === 'face'
        ? min(width / 295, height / 318)
        : frame === 'bust'
          ? min(width / 388, height / 484)
          : min(width / 862, height / 990);
    z *= opt.zoom || 1;
    c.translate(
      width * 0.5 + (opt.x || 0),
      height * 0.5 - z * (frame === 'face' ? 139 : frame === 'bust' ? 225 : 379) + (opt.y || 0),
    );
    c.scale(z, z);
    if (opt.entrance != null && opt.entrance < 1) {
      let b = new Path2D();
      for (let i = -380; i < 385; i += 4) {
        let h = opt.entrance * 1070 - 100 + 23 * sin(i * 0.2) + 13 * sin(i * 0.55);
        b.rect(i, -120, 4, h + 120);
      }
      c.clip(b);
    }
    if (frame === 'full' && opt.shadow) ell(0, 842, 162, 10, '#22180e28');
    if (frame === 'full')
      for (let i of [1, 0]) {
        let s = i ? 1 : -1;
        leg(s, shift + s * 54, 520 + h, ...feet[i], walk > 0.5 ? 1 : 0);
      }
    local(shift, 520 + h, lean, 1, 1, () => {
      c.translate(0, -520 + breath * 2);
      body(carry === 'waist');
      for (let i = 0; i < 2; i++) {
        let pose = i ? b : a;
        if (pose[1] >= -40 && pose[1] <= 190) limb(i ? 1 : -1, pose);
      }
      local(yaw * 9, 216 + nod, tilt, 1, 1, () => {
        c.translate(0, -216);
        head(
          e,
          m,
          blink,
          look + (opt.gazeX || 0),
          move === 'check phone' ? 0.66 : opt.gazeY || 0,
          yaw,
          emotion === 'crying' ? transition : 0,
          emotion === 'wink' ? transition : 0,
        );
      });
      for (let i = 0; i < 2; i++) {
        let pose = i ? b : a;
        if (pose[1] < -40 || pose[1] > 190) limb(i ? 1 : -1, pose);
      }
    });
    if (opt.texture !== false) grain();
    c.restore();
    if (opt.background) {
      c.save();
      c.globalCompositeOperation = 'destination-over';
      c.fillStyle = opt.background;
      c.fillRect(0, 0, width, height);
      c.restore();
    }
  }
  return { render, moves: Object.keys(moves), emotions: Object.keys(emotions), mouths, speech, motion };
})();
if (typeof module !== 'undefined') module.exports = Stevan;
