// TRUE MONEY STORIES ("tales"): one hero, one other person and the banker, told in 10 lines.
// script.story.kind === 'tale'; story.lines[i] = { shot, who, mood, prop, card, cards } (see talltale/TALES.md).
// Every shot re-uses a camera, a position and a card slot from the Sam vs Jo template (shots.js), which passed
// frame-by-frame review; only the people in them and their moods change.
import * as THREE from 'three';
import { ctx, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Le, Wd } from './core/timing.js';
import { camera } from './core/engine.js';
import * as WD from './core/world.js';
import * as PR from './core/props.js';
import { Toon, PROPS } from './core/toon.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const mix = (a, b, k) => a.clone().lerp(b, k);
const blink = (t, off = 0) => (((t + off) % 3.3) < 0.12 ? 1 : 0);

export const LOOKS = {
  man: { body: '#5B8C5A', hat: 'beanie', hatCol: '#C8283A', neck: 'tie', neckCol: '#F2C230' },
  woman: { body: '#C8507A', hat: 'flower', hatCol: '#F2C230', neck: 'collar', extra: ['blush'] },
  oldman: { body: '#8A6A4A', pattern: 'vest', patCol: '#5A4632', hat: 'bowler', hatCol: '#2A2638', neck: 'bowtie', neckCol: '#2F8F5B', extra: ['glasses', 'mustache'] },
  oldwoman: { body: '#7A6AB0', hat: 'bun', hatCol: '#C9C9C9', neck: 'scarf', neckCol: '#E58A6A', extra: ['glasses'] },
  geek: { body: '#E8734A', hat: 'cap', hatCol: '#2E4E8A', extra: ['glasses', 'freckles'] },
  banker: { body: '#4A4560', hat: 'tophat', hatCol: '#2A2638', neck: 'bowtie', neckCol: '#D8343F', dots: 1, pattern: 'vest', patCol: '#2A2638', extra: ['monocle', 'mustache'] },
};
const person = (k) => { const l = LOOKS[k] || LOOKS.man; return new Toon({ ...l, extra: [...(l.extra || [])] }); };

const INK = '#1F1C33', PAPER = '#F4EBD6';
const COL = { red: '#C8283A', green: '#2F8F5B', gold: '#E2B33C' };
function paper(x, y, w, h, rot) {
  ctx.rotate(rot);
  ctx.fillStyle = 'rgba(0,0,0,0.3)'; ctx.fillRect(x + 12, y + 16, w, h);
  ctx.fillStyle = PAPER; ctx.fillRect(x, y, w, h); ctx.strokeStyle = INK; ctx.lineWidth = 8; ctx.strokeRect(x + 14, y + 14, w - 28, h - 28);
}
function txt(s, x, y, size, col = INK, weight = 900, maxW = 1e9) {
  ctx.font = `${weight} ${size}px Inter`;
  const w = ctx.measureText(s).width; if (w > maxW) ctx.font = `${weight} ${Math.floor(size * maxW / w)}px Inter`;
  ctx.fillStyle = col; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(s, x, y);
}
function receipt(cx, cy, o, p, rot = -0.05, sc0 = 1) {
  if (!o || p <= 0) return;
  const col = COL[o.color] || COL.gold;
  ctx.save(); ctx.translate(cx, cy); const s = lerp(1.7, 1, eo(p)) * sc0; ctx.scale(s, s); ctx.globalAlpha = Math.min(1, p * 2);
  paper(-290, -170, 580, 340, rot);
  txt(o.label, 0, -88, 50, INK, 900, 500); ctx.fillStyle = col; ctx.fillRect(-170, -48, 340, 9);
  txt(o.value, 0, 52, 132, col, 900, 500);
  ctx.restore();
}
function propOf(name) {
  const [k, arg] = String(name || 'cash').split(':');
  const f = { card: PROPS.card, cash: PROPS.cash(3), stack: PROPS.stack, cup: PROPS.cup, key: PROPS.key, ticket: PROPS.ticket,
    letters: PROPS.letters, purse: PROPS.purse, parcels: PROPS.parcels, stamp: PROPS.stamp, bill: PROPS.bill,
    paper: PROPS.paper((arg || 'NEWS').slice(0, 6)), book: PROPS.book((arg || 'RULES').slice(0, 6)), sign: PROPS.sign((arg || 'SALE').slice(0, 6)) }[k];
  return f || PROPS.cash(3);
}
// mood -> face + arms (joy = jumping with both arms up, shock = arms up and sweat)
function pose(m, t, h, off = 0) {
  const after = t > h + 0.2;
  if (m === 'joy') return { mood: after ? 'laugh' : 'happy', armL: [after ? 150 : 60, 20], armR: [after ? 150 : 20, 20], legs: after && Math.sin(t * 9) > 0 ? 'jump' : 'stand', blink: blink(t, off) };
  if (m === 'shock') { const up = eob(seg(t, h + 0.2, h + 0.5)); return { mood: t > h + 0.3 ? 'shock' : 'worried', sweat: 1, armL: [lerp(20, 140, up), 30], armR: [lerp(20, 140, up), 30], blink: blink(t, off) }; }
  if (m === 'sad') return { mood: 'sad', tears: after ? 1 : 0, armL: [20, 10], armR: [20, 10], blink: blink(t, off) };
  if (m === 'laugh') return { mood: 'laugh', armL: [150, 20], armR: [150, 20], blink: blink(t, off) };
  return { mood: m || 'neutral', armL: [20, 10], armR: [20, 10], blink: blink(t, off) };
}

export function buildTale(E, script) {
  const S = [], CUES = [], add = (o) => (S.push(o), o), cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const story = script.story || {}, B = story.lines || [], set = story.set || {};
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.06);
  const hit = (i) => { const w = script.lines[i] && script.lines[i].hit; if (w) { try { return Wd(w, i); } catch (e) { /* fall through */ } } return lerp(L(i), Le(i), 0.4); };
  const cam = camera(36);
  // story format 2 (long six-beat tales): every line longer than ~2.4 s gets a hard punch-in half way through,
  // so the picture changes about every 2 s. ZOOM is read by shoot(); cards are 2D and stay put.
  const V2 = story.format === 2;
  let ZOOM = 1;
  const LK = { room: { bloom: 0.3, aperture: 0.001, maxblur: 0.008 }, field: { bloom: 0.25, aperture: 0.001, maxblur: 0.007 } };
  const shoot = (scene, people, from, to, at, at2, k, look, focus) => {
    const fov = (look.fov || 36) * ZOOM;
    if (cam.fov !== fov) { cam.fov = fov; cam.updateProjectionMatrix(); }
    cam.position.copy(mix(from, to, k)); cam.lookAt(at2 ? mix(at, at2, k) : at);
    people.forEach((p) => p.face(cam));
    E.render(scene, cam, { ...look, focus: focus ?? cam.position.distanceTo(at2 ? mix(at, at2, k) : at) });
  };

  // ── the office (counter + banker) ──
  const IN = WD.interior(E, { wall: set.wall || '#2E4E8A', motif: '#3A5E9C', ceiling: '#2A2638', floor: '#7A3E24', signText: set.counter || 'PAYMENTS', picture: false, litter: false });
  { const sb = WD.signBoard(set.sign || 'BIG MONEY CO.', { w: 3.0, h: 0.5, bg: '#2A2638', fg: COL.gold }); sb.position.set(0, 3.55, -6.86); IN.scene.add(sb);
    const po = PR.poster(set.poster || ['!MONEY', 'MATH'], { w: 1.2, h: 1.6 }); po.position.set(-2.6, 2.1, -6.85); IN.scene.add(po); }
  const inBank = person('banker'), inHero = person(story.hero), inOther = person(story.other);
  inBank.at(3.55, 0, -2.5); [inBank, inHero, inOther].forEach((p) => IN.scene.add(p.group));
  const inPeople = [inBank, inHero, inOther];
  const atCounter = (who) => { inHero.group.visible = who === 'hero'; inOther.group.visible = who === 'other'; inHero.at(1.65, 0, -2.6); inOther.at(1.65, 0, -2.6); };

  // ── the town: blue house (left), yellow house (right), fence ──
  const MD = WD.meadow(E, { fenceOn: false }); MD.sun.key.position.set(9, 14, 8); MD.sun.key.target.position.set(5, 0, -4);
  Object.assign(MD.sun.key.shadow.camera, { left: -22, right: 22, top: 22, bottom: -22 }); MD.sun.key.shadow.camera.updateProjectionMatrix();
  const hA = PR.house({ wall: '#CFE0F2', roof: '#5A6B7F', door: '#D8343F' }); hA.position.set(0, 0, -6); MD.scene.add(hA);
  const hB = PR.house({ wall: '#F7E3A6', roof: '#2F8F5B', door: '#3C6FB6', trim: '#FFFFFF' }); hB.position.set(12, 0, -9); hB.rotation.y = -0.35; MD.scene.add(hB);
  { const f = WD.fence(10); f.position.set(-12, 0, -1); MD.scene.add(f); const f2 = WD.fence(5); f2.position.set(6, 0, -3.2); MD.scene.add(f2); }
  const mdHero = person(story.hero), mdOther = person(story.other); [mdHero, mdOther].forEach((p) => MD.scene.add(p.group));
  const mdPeople = [mdHero, mdOther];
  const bFront = (dx, dz) => hB.localToWorld(V3(dx, 0, dz));
  const only = (...who) => mdPeople.forEach((p) => (p.group.visible = who.includes(p)));
  const fence = () => { only(mdHero, mdOther); mdHero.at(4.3, 0, -1.6); mdOther.at(6.6, 0, -1.9); };
  const md = (who) => (who === 'other' ? mdOther : mdHero), mdElse = (who) => (who === 'other' ? mdHero : mdOther);
  const inP = (who) => (who === 'other' ? inOther : inHero);

  const SHOT = {
    // B0: two-shot at the fence, camera arcs; big card on top
    fence: (i, b, st, h) => ({ note: 'fence two-shot, both wave', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); fence();
      mdHero.set({ mood: 'happy', armR: [140 + Math.sin(t * 9) * 12, -20], blink: blink(t) });
      mdOther.set({ mood: 'happy', armL: [140 + Math.sin(t * 9 + 1) * 12, -20], blink: blink(t, 1) });
      shoot(MD.scene, mdPeople, V3(4.7, 1.7, 6.6), V3(6.2, 1.7, 6.6), V3(5.45, 1.45, -1.7), null, k, { ...LK.field, fov: 46 });
      blit(); receipt(540, 470, b.card, clamp((t - h) / 0.2), -0.03, 1.0);
    }, sfx() { cue(st + 0.05, 'whoosh', { gain: 0.6 }); cue(st + 0.5, 'pop', { gain: 0.6 }); if (b.card) cue(h, 'ding', { gain: 0.8 }); } }),
    // B1: hero hands the prop over the counter
    counter: (i, b, st, h) => { const held = propOf(b.prop); return { note: 'office: hero hands over ' + (b.prop || 'cash'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('hero'); const give = eo(seg(t, h - 0.4, h));
      inHero.set({ mood: b.mood || 'proud', armR: [lerp(30, 85, give), lerp(-40, 0, give)], holdR: held, v: 'c' + i, blink: blink(t) });
      inBank.set({ mood: t > h ? 'happy' : 'neutral', armL: [lerp(20, 70, give), -60], armR: [20, 10], look: [-0.6, 0.2] });
      shoot(IN.scene, inPeople, V3(-1.6, 1.8, -0.5), V3(-1.0, 1.75, -1.1), V3(2.6, 1.35, -2.6), null, k, LK.room);
      blit();
    }, sfx() { cue(st, 'whoosh'); cue(h, 'ding', { gain: 0.6 }); } }; },
    // B2: banker close-up
    banker: (i, b, st, h) => ({ note: 'banker close-up (' + (b.mood || 'sly') + ')', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('none'); const up = eob(clamp((t - h + 0.1) / 0.3));
      const m = b.mood || 'sly';
      inBank.set({ mood: m === 'joy' ? 'happy' : m, sweat: m === 'worried' || m === 'shock' ? 1 : 0, armR: [lerp(20, 70, up), -40], armL: [20, 10], look: [0, -0.2], blink: blink(t) });
      shoot(IN.scene, inPeople, V3(1.6, 1.9, -0.2), V3(2.0, 1.85, -0.8), V3(3.45, 1.45, -2.5), null, k, LK.room);
      blit(); receipt(540, 470, b.card, clamp((t - h) / 0.2), -0.04);
    }, sfx() { cue(st, 'whoosh'); if (b.card) cue(h, 'boing', { gain: 0.6 }); } }),
    // B3: close-up in front of the blue house
    home: (i, b, st, h) => ({ note: (b.who || 'hero') + ' at the blue house (' + (b.mood || 'neutral') + ')', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); const p = md(b.who); only(p); p.at(0.2, 0, -1.0);
      p.set(pose(b.mood, t, h));
      shoot(MD.scene, mdPeople, V3(0.0, 1.6, 2.6), V3(0.15, 1.55, 1.7), V3(0.2, 1.25, -1.0), null, k, LK.field);
      blit(); receipt(540, 290, b.card, clamp((t - h - 0.1) / 0.2), -0.05, 0.82);
    }, sfx() { cue(st, 'whoosh'); if (b.card) { cue(h + 0.1, 'stamp', { gain: 0.9 }); if (b.mood === 'shock') cue(h + 0.12, 'slam', { gain: 0.6 }); } if (b.mood === 'joy') cue(h + 0.3, 'sparkle', { gain: 0.6 }); } }),
    // B6: close-up in front of the yellow house
    home2: (i, b, st, h) => ({ note: (b.who || 'hero') + ' at the yellow house (' + (b.mood || 'neutral') + ')', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); const p = md(b.who); only(p); p.group.position.copy(bFront(0.6, 3.6));
      p.set(pose(b.mood, t, h, 0.4));
      const a = bFront(0.6, 3.6);
      shoot(MD.scene, mdPeople, bFront(0.9, 7.0).setY(1.6), bFront(0.8, 6.1).setY(1.55), a.clone().setY(1.25), null, k, LK.field);
      blit(); receipt(540, 290, b.card, clamp((t - h - 0.1) / 0.2), 0.04, 0.82);
    }, sfx() { cue(st, 'whoosh'); if (b.card) cue(h + 0.1, 'stamp', { gain: 0.8 }); if (b.mood === 'joy') cue(h + 0.3, 'sparkle', { gain: 0.6 }); } }),
    // B3b: banker laughs fanning cash
    banker_laugh: (i, b, st, h) => ({ note: 'banker laughs, fanning cash', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('none');
      inBank.set({ mood: 'laugh', armR: [lerp(60, 120, (Math.sin(t * 8) + 1) / 2), -30], holdR: PROPS.cash(4), armL: [40, -60], holdL: PROPS.stack, v: 'rich', blink: blink(t) });
      shoot(IN.scene, inPeople, V3(1.8, 1.8, -0.4), V3(2.1, 1.75, -0.9), V3(3.55, 1.35, -2.5), null, k, LK.room);
      blit(); receipt(540, 290, b.card, clamp((t - h) / 0.2), -0.05, 0.82);
    }, sfx() { cue(st, 'whoosh', { gain: 0.5 }); cue(st + 0.2, 'zip', { gain: 0.5 }); if (b.card) cue(h, 'stamp', { gain: 0.8 }); } }),
    // B6b: banker sulks
    banker_sad: (i, b, st, h) => ({ note: 'banker sulks over one bill', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('none');
      inBank.set({ mood: 'sad', armR: [50, -70], holdR: PROPS.bill, armL: [20, 10], v: 'poor', look: [0, 0.6], blink: blink(t) });
      shoot(IN.scene, inPeople, V3(2.1, 1.75, -0.6), V3(2.3, 1.7, -1.0), V3(3.55, 1.38, -2.5), null, k, LK.room);
      blit(); receipt(540, 290, b.card, clamp((t - h) / 0.2), 0.04, 0.82);
    }, sfx() { cue(st, 'whoosh', { gain: 0.5 }); cue(st + 0.3, 'thud', { gain: 0.4 }); if (b.card) cue(h, 'stamp', { gain: 0.8 }); } }),
    // B4: pan from the blue house to the other person at the yellow house
    pan: (i, b, st, h) => { const held = propOf(b.prop); return { note: 'pan to the other person waving ' + (b.prop || 'cash'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); only(mdHero, mdOther); mdHero.at(0.2, 0, -1.0); mdOther.group.position.copy(bFront(0.6, 3.6));
      mdHero.set({ mood: 'neutral', look: [0.8, 0] });
      mdOther.set({ mood: b.mood || 'happy', armR: [lerp(40, 150, eo(seg(t, h - 0.5, h))) + Math.sin(t * 9) * 8, -10], holdR: held, v: 'p' + i, armL: [20, 10], blink: blink(t, 1) });
      const a = bFront(0.6, 3.6);
      shoot(MD.scene, mdPeople, V3(2.0, 2.4, 6.5), V3(7.5, 1.8, 6.0), V3(0.5, 1.3, -1), a.clone().setY(1.4), k, { ...LK.field, fov: 44 });
      blit();
    }, sfx() { cue(st, 'whoosh'); cue(h, 'pop', { gain: 0.7 }); } }; },
    // B5: someone slams a stack on the counter, banker sweats
    counter_stack: (i, b, st, h) => ({ note: (b.who || 'hero') + ' slams a stack on the counter', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter(b.who || 'hero'); const give = eo(seg(t, h - 0.3, h + 0.1));
      inP(b.who).set({ mood: b.mood || 'smug', armR: [lerp(30, 85, give), lerp(-40, 0, give)], holdR: PROPS.stack, v: 'stk', blink: blink(t) });
      inBank.set({ mood: t > h + 0.2 ? 'worried' : 'neutral', sweat: t > h + 0.2 ? 1 : 0, look: [-0.6, 0.3], armL: [20, 10], armR: [20, 10] });
      shoot(IN.scene, inPeople, V3(-1.6, 1.8, -0.5), V3(-1.0, 1.75, -1.1), V3(2.6, 1.35, -2.6), null, k, LK.room);
      blit(); receipt(540, 290, b.card, clamp((t - h) / 0.2), 0.04, 0.82);
    }, sfx() { cue(st, 'whoosh'); cue(h, 'plop'); cue(h + 0.12, 'plop'); } }),
    // B7: both at the fence, one laughs, the other gapes; big card
    fence_react: (i, b, st, h) => ({ note: 'fence: ' + (b.who || 'hero') + ' laughs, the other gapes', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); fence();
      md(b.who).set({ mood: 'laugh', armL: [150, 20], armR: [150, 20], blink: blink(t) });
      mdElse(b.who).set({ mood: 'shock', sweat: 1, look: [b.who === 'other' ? 0.8 : -0.8, 0], armL: [20, 10], armR: [20, 10] });
      shoot(MD.scene, mdPeople, V3(5.4, 1.7, 5.8), V3(5.5, 1.6, 4.8), V3(5.45, 1.25, -1.7), null, k, { ...LK.field, fov: 46 });
      blit(); receipt(540, 470, b.card, clamp((t - h - 0.1) / 0.2), -0.03, 1.08);
    }, sfx() { cue(st, 'whoosh'); if (b.card) cue(h + 0.1, 'ding', { gain: 0.9 }); cue(h + 0.3, 'sparkle', { gain: 0.7 }); } }),
    // B8: fans out cash at the yellow house
    cash: (i, b, st, h) => ({ note: (b.who || 'hero') + ' fans out cash', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); const p = md(b.who); only(p); p.group.position.copy(bFront(0.6, 3.6));
      p.set({ mood: b.mood || 'proud', armR: [lerp(40, 110, eo(clamp(lt / 0.6))), -20], holdR: PROPS.cash(3), v: 'cash', armL: [20, 10], blink: blink(t) });
      const a = bFront(0.6, 3.6);
      shoot(MD.scene, mdPeople, bFront(-1.0, 7.6).setY(1.8), bFront(0.3, 6.2).setY(1.6), a.clone().setY(1.35), null, k, LK.field);
      blit();
    }, sfx() { cue(st, 'whoosh'); cue(st + 0.4, 'zip', { gain: 0.5 }); } }),
    // B9: pull back from both; two cards
    end: (i, b, st, h) => { const [cl, cr] = b.cards || []; return { note: 'pull back from both; two cards', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / Math.min(d, 2.4))); fence();
      mdHero.set({ mood: b.mood || 'happy', armL: [20, 10], armR: [20, 10], blink: blink(t) });
      mdOther.set({ mood: 'happy', armR: [150 + Math.sin(t * 9) * 15, 10], blink: blink(t, 1) });
      shoot(MD.scene, mdPeople, V3(5.45, 1.8, 5.6), V3(5.45, 2.2, 7.0), V3(5.45, 1.4, -1.7), V3(5.45, 1.2, -1.7), k, { ...LK.field, fov: 46 });
      blit();
      receipt(300, 520, cl, clamp((lt - 0.15) / 0.2), -0.06, 0.78);
      receipt(780, 620, cr, clamp((lt - 0.55) / 0.2), 0.05, 0.78);
    }, sfx() { cue(st, 'whoosh'); if (cl) cue(st + 0.15, 'stamp', { gain: 0.8 }); if (cr) cue(st + 0.55, 'stamp', { gain: 0.9 }); } }; },
  };

  B.forEach((b, i) => {
    const make = SHOT[b.shot]; if (!make) throw new Error(`tale line ${i}: unknown shot "${b.shot}"`);
    const st = cut(i), h = hit(i), s = make(i, b, st, h);
    // punch-in only where one face fills the frame (review of the first pilot: two-shots and the pan lost people
    // at the frame edge, and a tight banker zoom pushed his head under the card)
    const PUNCH = { home: 0.82, home2: 0.82, cash: 0.85, banker: 0.9, banker_laugh: 0.88, banker_sad: 0.88, counter: 0.9, counter_stack: 0.9 };
    // lines with a card zoom less, so the card doesn't sit on the person's head (Pepsi pilot review)
    const len = Le(i) - L(i), zf = PUNCH[b.shot] && (b.card ? Math.max(PUNCH[b.shot], 0.92) : PUNCH[b.shot]), punch = V2 && zf && len > 2.4 ? L(i) + len * 0.5 : null;
    const draw = punch == null ? s.draw : (lt, d, t, blit) => { ZOOM = t >= punch ? zf : 1; s.draw(lt, d, t, blit); ZOOM = 1; };
    add({ id: 'T' + i, at: st, note: s.note + (b.card ? ' · card: ' + b.card.label : '') + (punch == null ? '' : ' · punch-in'), draw });
    s.sfx();
    if (punch != null) cue(punch, 'whoosh', { gain: 0.35 });
  });
  return { shots: S, cues: CUES };
}
