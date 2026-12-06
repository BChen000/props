// The Block Buster: Bricksplained's buff Sussy Steve. Built block by block on buff Steve's anatomy (measured from GJ's front-view
// reference: 8-voxel head, 22-wide upper chest sloping up to the neck, shoulder blocks, a waist that tapers to 10.4, hips, thighs, knees, shins),
// wearing Sussy Steve's head and maid outfit, carrying a sticky piston with an end rod.
// makeBlockBuster(THREE, IMG) returns a rig with the parts makePlayer has (root, body, head, armR, armL, legR, legL, hand, kind 'player'),
// so pose() from the three.js Shorts drives it, plus foreR/foreL (elbows), handR/handL (wrists), shinR/shinL (knees), grip, weapon and setArmed().
// IMG: sussy (Sussy Steve's 64x64 skin, for the head) and piston_side, piston_top_sticky, piston_bottom (from the client jar).
// Units: 1 voxel = 1/16 block, the same as one skin pixel. He stands 64 voxels tall (Sussy Steve: 32).
export const SETTINGS = {
  SKIN: [138, 91, 69], SKIN_D: [118, 78, 58], SKIN_L: [157, 104, 80],
  DRESS: [36, 36, 36], DRESS_D: [22, 22, 24], APRON: [240, 238, 238], APRON_D: [222, 218, 218], FRILL: [253, 248, 247],
  BOW: [232, 72, 150], BOW_L: [255, 150, 200], BOW_D: [176, 36, 108], BUTTON: [22, 22, 33],
  STOCK: [250, 246, 244], STOCK_D: [224, 208, 209], SHOE: [30, 30, 32], SOLE: [60, 60, 64],
  HEAD: 1,               // head scale (1 = Sussy Steve's own head size)
  PISTON: 10, ROD: 14,   // sticky piston cube and end rod length, in voxels
  SEED: 34,
};
export const P = n => n / 16;

export function makeBlockBuster(THREE, IMG = {}, S = SETTINGS) {
  let seed = S.SEED; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const jit = (c, a = 7) => { const v = Math.round((rnd() * 2 - 1) * a); return `rgb(${c.map(x => Math.max(0, Math.min(255, x + v))).join(',')})`; };
  const tex = cv => { const t = new THREE.CanvasTexture(cv); t.magFilter = t.minFilter = THREE.NearestFilter; t.colorSpace = THREE.SRGBColorSpace; return t; };
  // one face: a canvas of round(w) x round(h) pixels; fn(i, j, W, H) returns a colour, or null for the base colour
  const face = (w, h, base, fn) => {
    const W = Math.max(1, Math.round(w)), H = Math.max(1, Math.round(h)), cv = document.createElement('canvas'); cv.width = W; cv.height = H; const x = cv.getContext('2d');
    for (let i = 0; i < W; i++) for (let j = 0; j < H; j++) { x.fillStyle = jit((fn && fn(i, j, W, H)) || base); x.fillRect(i, j, 1, 1); }
    return new THREE.MeshLambertMaterial({ map: tex(cv) }); };
  // box(w, h, d): painters front, back, left (+x, his left), right, side (both sides), top, bottom, all (front, back and sides)
  const box = (w, h, d, base, p = {}) => {
    const sd = p.side || p.all, mats = [face(d, h, base, p.left || sd), face(d, h, base, p.right || sd), face(w, d, base, p.top), face(w, d, base, p.bottom),
      face(w, h, base, p.front || p.all), face(w, h, base, p.back || sd)];
    return new THREE.Mesh(new THREE.BoxGeometry(P(w), P(h), P(d)), mats); };
  const at = (parent, m, x, y, z = 0) => { m.position.set(P(x), P(y), P(z)); parent.add(m); return m; };
  const g = (parent, x, y, z = 0) => at(parent, new THREE.Group(), x, y, z);
  const span = (parent, w, y0, y1, d, base, p, x = 0, z = 0) => at(parent, box(w, y1 - y0, d, base, p), x, (y0 + y1) / 2, z);   // a box from height y0 to y1
  // a box whose bottom (w0 x d0) and top (w1 x d1) differ: its sides are smooth ramps, not steps
  const ramp = (parent, w0, w1, y0, y1, d0, d1, base, p, x = 0, z = 0) => {
    const m = box(Math.max(w0, w1), y1 - y0, Math.max(d0, d1), base, p), pos = m.geometry.attributes.position, W = P(Math.max(w0, w1)) / 2, D = P(Math.max(d0, d1)) / 2;
    for (let k = 0; k < pos.count; k++) { const top = pos.getY(k) > 0; pos.setX(k, Math.sign(pos.getX(k)) * P(top ? w1 : w0) / 2); pos.setZ(k, Math.sign(pos.getZ(k)) * P(top ? d1 : d0) / 2); }
    pos.needsUpdate = true; m.geometry.computeVertexNormals(); return at(parent, m, x, (y0 + y1) / 2, z); };
  // a box from y0 up to yIn whose top slopes down from the neck (|x| <= inHalf) to yOut at its sides: the clavicles tilting up
  const gable = (parent, w, y0, yOut, yIn, inHalf, d, base, p, x = 0, z = 0) => {
    const h = yIn - y0, m = box(w, h, d, base, p), seg = Math.round(w / 0.8);
    m.geometry.dispose(); m.geometry = new THREE.BoxGeometry(P(w), P(h), P(d), seg, 1, 1);
    const pos = m.geometry.attributes.position;
    for (let k = 0; k < pos.count; k++) { if (pos.getY(k) <= 0) continue; const ax = Math.abs(pos.getX(k)) * 16;
      if (ax > inHalf + 1e-6) pos.setY(k, P(h / 2 - (ax - inHalf) / (w / 2 - inHalf) * (yIn - yOut))); }
    pos.needsUpdate = true; m.geometry.computeVertexNormals(); return at(parent, m, x, (y0 + yIn) / 2, z); };
  const cx = (i, W) => i + 0.5 - W / 2;                                    // pixel column -> voxels from the face's centre line
  const apron = half => (i, j, W) => { const x = Math.abs(cx(i, W)); return x < half ? (x > half - 1 ? S.FRILL : S.APRON) : null; };

  const c = { kind: 'player', root: new THREE.Group(), body: new THREE.Group(), head: new THREE.Group() };
  c.root.add(c.body);
  c.torso = g(c.body, 0, 25.5); const TB = g(c.torso, 0, -25.5);          // the torso bends at the hips; its parts keep standing heights

  // ================= torso =================
  const NECK = 56.3;                                                       // top of the chest under the head
  // upper chest: 22.4 wide, its top rising from the shoulders (55) to the neck: bow tie at the collar, bib apron with buttons
  const bowRows = [[S.BOW, S.BOW_L, 0, 0, 0, 0, S.BOW_L, S.BOW], [S.BOW, S.BOW, S.BOW_D, S.BOW_D, S.BOW_D, S.BOW_D, S.BOW, S.BOW], [S.BOW, S.BOW_D, 0, 0, 0, 0, S.BOW_D, S.BOW]];
  gable(TB, 22.4, 46.5, 55, NECK, 4, 11, S.DRESS, {
    front: (i, j, W, H) => { const x = cx(i, W), ax = Math.abs(x);
      if (j <= 2 && ax < 4) return bowRows[j][Math.floor(x + 4)] || (j === 0 ? S.SKIN : S.APRON);
      if (ax < 4.5) return ax > 3.5 ? S.FRILL : (ax < 0.6 && (j === 5 || j === 8) ? S.BUTTON : S.APRON);
      return j === H - 1 ? S.DRESS_D : null; },                           // the pec line along the bottom
    back: (i, j, W) => { const ax = Math.abs(cx(i, W)); return Math.abs(ax - 4) < 0.6 ? S.APRON : (ax < 0.6 && j > 1 ? S.DRESS_D : null); },
    top: (i, j, W) => Math.abs(Math.abs(cx(i, W)) - 4) < 0.6 ? S.APRON : null });
  // lower chest: 20.4 wide down to the ribs, bib continuing
  span(TB, 20.4, 43, 46.5, 10.6, S.DRESS, { front: (i, j, W) => { const ax = Math.abs(cx(i, W)); return ax < 4.5 ? (ax > 3.5 ? S.FRILL : (ax < 0.6 && j === 1 ? S.BUTTON : S.APRON)) : (ax > 8.6 ? S.DRESS_D : null); },
    back: (i, j, W) => { const ax = Math.abs(cx(i, W)); return Math.abs(ax - 4) < 0.6 ? S.APRON : (ax < 0.6 ? S.DRESS_D : null); }, bottom: () => S.DRESS_D });
  // ribs to waist: one smooth taper from 14 to 10.4 (the apron stays 7.6 wide all the way down)
  const RW0 = 10.4, RW1 = 14;
  const rampApron = half => (i, j, W, H) => { const t = 1 - (j + 0.5) / H, x = Math.abs(cx(i, W)) / W * (RW0 + (RW1 - RW0) * t); return x < half ? (x > half - 1 ? S.FRILL : S.APRON) : null; };
  ramp(TB, RW0, RW1, 36.4, 43, 8.6, 8.6, S.DRESS, { front: rampApron(3.8), back: (i, j, W) => Math.abs(cx(i, W)) < 0.6 ? S.DRESS_D : null });
  // waist, with the apron strings round it
  span(TB, RW0, 31.3, 36.4, 8.6, S.DRESS, { front: apron(3.8),
    side: (i, j, W, H) => j === H - 1 ? S.APRON : null, back: (i, j, W, H) => j === H - 1 ? S.APRON : (Math.abs(cx(i, W)) < 0.6 ? S.DRESS_D : null) });
  // obliques: a small flare each side near the bottom of the waist, ramped in and out
  ramp(TB, RW0, 12.2, 32.4, 34.5, 6, 6, S.DRESS, { side: (i, j, W, H) => j === 0 ? S.DRESS_D : null });
  ramp(TB, 12.2, RW0, 34.5, 35.7, 6, 6, S.DRESS, {});
  // six-pack: 2 x 4 blocks standing out of the apron
  for (const s of [-1, 1]) for (const y of [41.3, 39.1, 36.9, 34.7])
    span(TB, 3, y - 0.95, y + 0.95, 0.6, S.APRON, { front: (i, j, W, H) => j === H - 1 ? S.APRON_D : null }, s * 1.7, 4.3).userData.soft = true;   // 0.3 out, casts no shadow
  // hips: the skirt, apron down the front, apron bow at the back
  span(TB, 12.2, 25.5, 31.3, 9.2, S.DRESS, { front: (i, j, W, H) => { const r = apron(3.8)(i, j, W); return r && j === H - 1 ? S.FRILL : r; } });
  for (const s of [-1, 1]) {
    span(TB, 2.2, 30.2, 32.2, 1, S.APRON, { front: (i, j, W) => i === (s < 0 ? W - 1 : 0) ? S.APRON_D : null }, s * 1.6, -4.8);    // bow loops
    span(TB, 1, 27.4, 30.4, 0.6, S.APRON, {}, s * 0.7, -5);                                                                       // bow tails
  }
  span(TB, 1.2, 30.6, 31.8, 1.2, S.APRON_D, {}, 0, -4.9);                                                                         // bow knot

  // ================= head: Sussy Steve's own, straight on the shoulders (no neck) =================
  c.head.position.set(0, P(NECK - 0.3), P(1)); c.head.scale.setScalar(S.HEAD); TB.add(c.head);
  const skinFaces = (ox, oy, n) => ({ left: [ox + 2 * n, oy + n], right: [ox, oy + n], top: [ox + n, oy], bottom: [ox + 2 * n, oy], front: [ox + n, oy + n], back: [ox + 3 * n, oy + n] });
  const skinBox = (ox, oy, size, clear) => { const f = skinFaces(ox, oy, 8);
    const mats = ['left', 'right', 'top', 'bottom', 'front', 'back'].map(k => { const cv = document.createElement('canvas'); cv.width = cv.height = 8; const x = cv.getContext('2d');
      if (IMG.sussy) { if (k === 'bottom') { x.translate(0, 8); x.scale(1, -1); } x.drawImage(IMG.sussy, f[k][0], f[k][1], 8, 8, 0, 0, 8, 8); } else if (!clear) { x.fillStyle = '#8a5b45'; x.fillRect(0, 0, 8, 8); }
      return new THREE.MeshLambertMaterial({ map: tex(cv), transparent: clear, alphaTest: clear ? 0.5 : 0, side: clear ? THREE.DoubleSide : THREE.FrontSide }); });
    return new THREE.Mesh(new THREE.BoxGeometry(P(size), P(size), P(size)), mats); };
  at(c.head, skinBox(0, 0, 8, false), 0, 4);
  at(c.head, skinBox(32, 0, 9, true), 0, 4);

  // ================= legs: thigh (skirt over the top), knee with a kneecap, thin shin, small Mary Jane =================
  const leg = s => {
    const L = g(c.body, s * 4, 25.5);
    span(L, 7.8, -11.5, 0, 7.8, S.STOCK, { all: (i, j, W) => j < 3 ? S.DRESS : (j === 3 ? (i % 2 ? S.FRILL : S.STOCK_D) : (i === (s < 0 ? W - 1 : 0) ? S.STOCK_D : null)), top: () => S.DRESS });   // thigh
    const K = g(L, 0, -11.5);                                                                                // knee joint (height 14)
    span(K, 5.2, -5.5, 0, 5.4, S.STOCK, { all: (i, j, W) => j === 0 ? S.STOCK_D : (i === (s < 0 ? W - 1 : 0) ? S.STOCK_D : null) });                          // knee
    span(K, 3.4, -4.6, -1.4, 0.9, S.STOCK, { front: (i, j, W, H) => j === H - 1 ? S.STOCK_D : null, bottom: () => S.STOCK_D }, 0, 3.1);                        // kneecap
    span(K, 3.2, -11.5, -5.5, 3.2, S.STOCK, { all: (i, j, W) => i === (s < 0 ? W - 1 : 0) ? S.STOCK_D : null }, s * -0.1);                                    // shin
    span(K, 4, -14, -11.5, 6, S.SHOE, { all: (i, j, W, H) => j === H - 1 ? S.SOLE : null, top: (i, j) => j === 2 ? S.DRESS_D : null, bottom: () => S.SOLE }, s * -0.2, 1);   // Mary Jane
    c[s < 0 ? 'shinR' : 'shinL'] = K; return L; };
  c.legR = leg(-1); c.legL = leg(1);

  // ================= arms: shoulder, upper arm and forearm the same size, a gap at the elbow, narrow hands =================
  const FZ = [-2.25, -0.75, 0.75, 2.25];
  const sk = (w, y0, y1, d, x, z, G, fn) => span(G, w, y0, y1, d, S.SKIN, fn || { all: (i, j) => j === 0 ? S.SKIN_D : null, bottom: () => S.SKIN_D }, x, z);
  // a free hand, palm to the body, fingers curled in like a hook; hand space: wrist at the origin, fingers down -y, the body on the -s side
  const PT = 3.6, pf = PT / 2 - 0.5;                                                                         // palm thickness, its inner face (towards the body)
  // fingers are jointed (knuckle, middle, tip) and curl towards the palm; finger order: index, middle, ring, little
  const freeHand = (H, s) => { const G = g(H, 0, 0), inw = -s, hand = { G, s, f: [], th: null };
    sk(4.6, -1.5, 0, 5.4, 0, 0, G);                                                                          // wrist
    sk(PT, -6, -1.5, 6, s * 0.5, 0, G, { side: (i, j, W, H) => j === H - 1 ? S.SKIN_D : null, front: (i, j) => j === 1 ? S.SKIN_D : null });  // palm
    for (const z of [2.25, 0.75, -0.75, -2.25]) {
      const k = g(G, s * 0.3, -6, z); sk(1.8, -3.05, 0, 1.3, 0, 0, k);                                       // knuckle + first bone
      const m = g(k, 0, -3.05); sk(1.4, -2.6, 0, 1.3, 0, 0, m, { all: () => null });                         // middle bone
      const t = g(m, 0, -2.6); sk(1.2, -0.85, 0.65, 1.3, 0, 0, t, { all: (i, j, W, H) => j === H - 1 ? S.SKIN_D : null });   // fingertip
      hand.f.push({ k, m, t }); }
    const tb = g(G, inw * (pf - 0.2), -2, 3.7); sk(1.5, -3, 0, 1.5, 0, 0, tb);                              // thumb
    const tt = g(tb, 0, -3); sk(1.5, -2, 0, 1.5, -inw * 0.65, 0, tt, { all: (i, j, W, H) => j === H - 1 ? S.SKIN_D : null });
    hand.th = { b: tb, t: tt };
    return hand; };
  // curl a hand: four [knuckle, middle, tip] bends (radians, towards the palm) and the thumb [bend, swing forward, tip]
  const Q = Math.PI / 2, CLAW = [[0, Q, Q], [0, Q, Q], [0, Q, Q], [0, Q, Q]], CLAW_T = [0, 0, Q];   // the resting claw, buff Steve's
  const curl = (hand, f = CLAW, th = CLAW_T) => { const cs = -hand.s;
    hand.f.forEach((d, i) => { d.k.rotation.z = cs * f[i][0]; d.m.rotation.z = cs * f[i][1]; d.t.rotation.z = cs * f[i][2]; });
    hand.th.b.rotation.set(th[1], 0, cs * th[0]); hand.th.t.rotation.z = cs * th[2]; };
  // the right hand's grip: palm flat on the sticky piston's stone side, fingers along it and curled round its edge, thumb round the other edge
  const gripHand = (H, s) => { const G = g(H, 0, 0), inw = -s, B = S.PISTON, pc = -0.6 - B / 2;
    sk(4.6, -1.5, 0, 5.4, 0, 0, G);
    sk(PT, -6, -1.5, 6, s * 0.5, 0, G, { side: (i, j, W, H) => j === H - 1 ? S.SKIN_D : null });
    for (const z of FZ) { sk(1.4, pc - B / 2, -6, 1.3, inw * (pf - 0.7), z, G, { all: (i, j, W, H) => j === H - 1 || j === 1 ? S.SKIN_D : null });   // fingers along the side
      sk(4.8, pc - B / 2 - 1.3, pc - B / 2, 1.3, inw * (pf - 1.4 + 2.4), z, G, { all: (i, j, W, H) => i === (s < 0 ? W - 1 : 0) || j === H - 1 ? S.SKIN_D : null }); }   // and round the edge
    sk(1.3, -4, -0.6, 1.5, inw * (pf - 0.65), 3.3, G); sk(3.2, -0.6, 0.5, 1.5, inw * (pf - 1.3 + 1.6), 3.3, G);                                       // thumb round the other edge
    const w = makePistonHammer(THREE, IMG, S, tex);
    w.position.set(P(inw * (pf + B / 2)), P(pc), P(1.6)); w.rotation.x = Math.PI / 2; G.add(w);              // piston against the palm, rod along the grip's +z
    c.weapon = w; return G; };
  const AW = 7.8, FW = 7.4, BEND = -0.22;                                                                  // upper arm (and sleeve), forearm, resting elbow bend
  const arm = s => {
    const A = g(TB, s * 14.6, 52.5);
    span(A, AW + 0.2, -5.5, 2.4, AW + 0.4, S.DRESS, { all: (i, j, W, H) => j === H - 1 ? (i % 2 ? S.FRILL : S.STOCK_D) : (j === H - 2 && i % 3 === 0 ? S.DRESS_D : null),
      bottom: () => S.FRILL, top: (i, j) => (i + j) % 5 === 0 ? S.DRESS_D : null });                                                     // shoulder: a sleeve the arm's size, its inner edge under the chest
    sk(AW, -15, -5.3, AW, 0, 0, A, { front: (i, j, W, H) => (j > 1 && j < 6 && Math.abs(cx(i, W)) < 1) ? S.SKIN_D : (j === H - 1 ? S.SKIN_D : null),
      back: (i, j, W) => Math.abs(cx(i, W)) < 0.6 ? S.SKIN_D : null, side: (i, j, W, H) => j === H - 1 ? S.SKIN_D : null });         // upper arm
    const F = g(A, 0, -15.25); F.rotation.x = BEND;                                                                                     // elbow (0.5 gap), slightly bent
    sk(FW, -11.25, -0.25, FW, s * (AW - FW) / 2, 0, F, { all: (i, j, W, H) => (Math.abs(cx(i, W) + 1.5) < 0.6 && j > 1 && j < H - 3) ? S.SKIN_D : (j === H - 1 ? S.SKIN_D : null) });   // forearm
    const H = g(F, s * 0.1, -11.25);                                                                                                   // wrist
    c[s < 0 ? 'foreR' : 'foreL'] = F; c[s < 0 ? 'handR' : 'handL'] = H;
    return A; };
  c.armR = arm(-1); c.armL = arm(1);
  c.handsR = freeHand(c.handR, -1); c.handsL = freeHand(c.handL, 1); c.freeR = c.handsR.G; c.freeL = c.handsL.G;
  c.curl = (side, f, th) => curl(side === 'R' ? c.handsR : c.handsL, f, th);
  c.curl('R'); c.curl('L');
  // two-bone arm IK: put the wrist on a world-space target, the elbow bending towards a world-space pole direction
  c.armIK = (side, target, pole) => {
    const A = side === 'R' ? c.armR : c.armL, F = side === 'R' ? c.foreR : c.foreL, L1 = P(15.25), L2 = P(11.25);
    A.updateWorldMatrix(true, false); const S0 = new THREE.Vector3().setFromMatrixPosition(A.matrixWorld);
    const d = target.clone().sub(S0); const dist = Math.min(Math.max(d.length(), L1 - L2 + 1e-4), L1 + L2 - 1e-4); d.normalize();
    const a = Math.acos(Math.min(1, Math.max(-1, (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist))));
    const v = pole.clone().sub(d.clone().multiplyScalar(pole.dot(d))).normalize();
    const E = S0.clone().addScaledVector(d, L1 * Math.cos(a)).addScaledVector(v, L1 * Math.sin(a)), T = S0.clone().addScaledVector(d, dist);
    const du = E.clone().sub(S0).normalize(), df = T.clone().sub(E).normalize();
    let z = df.clone().sub(du.clone().multiplyScalar(df.dot(du))); if (z.lengthSq() < 1e-8) z = v.clone(); z.normalize();
    const y = du.clone().negate(), x = new THREE.Vector3().crossVectors(y, z);
    const qw = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)), pq = new THREE.Quaternion();
    A.parent.getWorldQuaternion(pq); A.quaternion.copy(pq.invert().multiply(qw));
    const dl = df.clone().applyQuaternion(qw.clone().invert()); F.rotation.set(Math.atan2(-dl.z, -dl.y), 0, 0); };
  // turn a hand so its fingers point along fdir and its palm faces palm (world-space directions)
  c.handAim = (side, fdir, palm) => {
    const H = side === 'R' ? c.handR : c.handL, inw = side === 'R' ? 1 : -1;
    const y = fdir.clone().normalize().negate(), x = palm.clone().sub(y.clone().multiplyScalar(palm.dot(y))).normalize().multiplyScalar(inw);
    const z = new THREE.Vector3().crossVectors(x, y), qw = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)), pq = new THREE.Quaternion();
    H.parent.getWorldQuaternion(pq); H.quaternion.copy(pq.invert().multiply(qw)); };
  c.grip = gripHand(c.handR, -1); c.hand = c.grip;
  c.setArmed = on => { c.grip.visible = on; c.freeR.visible = !on; };
  c.setArmed(true);
  c.root.traverse(o => { if (o.isMesh) { o.castShadow = !o.userData.soft; o.receiveShadow = true; } });
  return c;
}

// The weapon: a sticky piston with an end rod on its sticky face. Piston centred on the origin, rod along +y to its tip (userData.strikeY).
export function makePistonHammer(THREE, IMG = {}, S = SETTINGS, tex) {
  const T = img => { if (!img) return null; if (tex) return tex(img); const t = new THREE.Texture(img); t.needsUpdate = true; t.magFilter = t.minFilter = THREE.NearestFilter; t.colorSpace = THREE.SRGBColorSpace; return t; };
  const M = (img, col) => new THREE.MeshLambertMaterial(img ? { map: T(img) } : { color: col });
  const w = new THREE.Group(), r = P(S.ROD), b = P(S.PISTON);
  const side = M(IMG.piston_side, '#8a8a80');
  const head = new THREE.Mesh(new THREE.BoxGeometry(b, b, b), [side, side, M(IMG.piston_top_sticky || IMG.piston_top, '#7fae5a'), M(IMG.piston_bottom, '#6a6a66'), side, side]); w.add(head);
  const rodM = new THREE.MeshLambertMaterial({ color: '#f4efe4', emissive: new THREE.Color('#fffbe8'), emissiveIntensity: 0.3 });
  const plate = new THREE.Mesh(new THREE.BoxGeometry(P(4), P(1), P(4)), new THREE.MeshLambertMaterial({ color: '#d9d2c4' })); plate.position.y = b / 2 + P(0.5); w.add(plate);
  const rod = new THREE.Mesh(new THREE.BoxGeometry(P(2), r, P(2)), rodM); rod.position.y = b / 2 + P(1) + r / 2; w.add(rod);
  w.userData = { rod, head, strikeY: b / 2 + P(1) + r };
  w.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  return w;
}
