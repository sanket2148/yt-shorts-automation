// SAM vs JO: the reusable shot list (Tall Tale 3D) for every Money Math topic.
// script.json has exactly 10 lines (one per beat below) and a "story" block written by make_story.py:
//   story.sign / story.poster   the office set (who Sam and Jo pay: card company, bank, fund, dealer...)
//   story.prop                  what they hold: card | cash | cup | key | paper
//   story.o.<beat>              overlay cards {label, value, color: red|green|gold} (null = no card)
//   lines[i].hit                the spoken word where that line's number lands (cards slap on there)
// Cameras and card positions come from the credit-card video, which passed frame-by-frame review.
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

const LOOK = {
  sam: { body: '#4E86D6', hat: 'cap', hatCol: '#D8343F', neck: 'scarf', neckCol: '#F2C230' },
  jo: { body: '#F2C230', pattern: 'stripes', patCol: '#E58A6A', hat: 'bun', hatCol: '#3A2A22', neck: 'collar', extra: ['glasses', 'blush'] },
  banker: { body: '#4A4560', hat: 'tophat', hatCol: '#2A2638', neck: 'bowtie', neckCol: '#D8343F', dots: 1, pattern: 'vest', patCol: '#2A2638', extra: ['monocle', 'mustache'] },
};
const person = (k, opts) => new Toon({ ...LOOK[k], extra: [...(LOOK[k].extra || [])] }, opts);

// ── 2D overlays (kept above the caption zone, y < 1150) ────────────────────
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
/** a bill slapped onto the screen: label + big amount (both shrink to fit the card) */
function receipt(cx, cy, o, p, rot = -0.05, sc0 = 1) {
  if (!o || p <= 0) return;
  const col = COL[o.color] || COL.gold;
  ctx.save(); ctx.translate(cx, cy); const s = lerp(1.7, 1, eo(p)) * sc0; ctx.scale(s, s); ctx.globalAlpha = Math.min(1, p * 2);
  paper(-290, -170, 580, 340, rot);
  txt(o.label, 0, -88, 50, INK, 900, 500); ctx.fillStyle = col; ctx.fillRect(-170, -48, 340, 9);
  txt(o.value, 0, 52, 132, col, 900, 500);
  ctx.restore();
}

export function buildShots(E, script) {
  const S = [], CUES = [], add = (o) => (S.push(o), o), cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const story = script.story || {}, O = story.o || {};
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.06);
  // when line i's number is said (falls back to 40% into the line if the word isn't found)
  const hit = (i) => { const w = script.lines[i] && script.lines[i].hit; if (w) { try { return Wd(w, i); } catch (e) { /* fall through */ } } return lerp(L(i), Le(i), 0.4); };
  const held = { card: PROPS.card, cash: PROPS.cash(3), cup: PROPS.cup, key: PROPS.key, paper: PROPS.paper(story.paperText || 'PLAN') }[story.prop || 'cash'] || PROPS.cash(3);
  const cam = camera(36);
  const LOOKS = { room: { bloom: 0.3, aperture: 0.001, maxblur: 0.008 }, field: { bloom: 0.25, aperture: 0.001, maxblur: 0.007 } };
  const shoot = (scene, people, from, to, at, at2, k, look, focus) => {
    if (cam.fov !== (look.fov || 36)) { cam.fov = look.fov || 36; cam.updateProjectionMatrix(); }
    cam.position.copy(mix(from, to, k)); cam.lookAt(at2 ? mix(at, at2, k) : at);
    people.forEach((p) => p.face(cam));
    E.render(scene, cam, { ...look, focus: focus ?? cam.position.distanceTo(at2 ? mix(at, at2, k) : at) });
  };

  // ── sets ─────────────────────────────────────────────────────────────
  // the office Sam and Jo pay: counter, the banker behind it
  const IN = WD.interior(E, { wall: story.wall || '#2E4E8A', motif: '#3A5E9C', ceiling: '#2A2638', floor: '#7A3E24', signText: story.counter || 'PAYMENTS', picture: false, litter: false });
  { const sb = WD.signBoard(story.sign || 'BIG MONEY CO.', { w: 3.0, h: 0.5, bg: '#2A2638', fg: COL.gold }); sb.position.set(0, 3.55, -6.86); IN.scene.add(sb);
    const po = PR.poster(story.poster || ['!MONEY', 'MATH'], { w: 1.2, h: 1.6 }); po.position.set(-2.6, 2.1, -6.85); IN.scene.add(po); }
  const inBank = person('banker'), inSam = person('sam'), inJo = person('jo');
  inBank.at(3.55, 0, -2.5); [inBank, inSam, inJo].forEach((p) => IN.scene.add(p.group));
  const inPeople = [inBank, inSam, inJo];
  const atCounter = (who) => { inSam.group.visible = who === 'sam'; inJo.group.visible = who === 'jo'; inSam.at(1.65, 0, -2.6); inJo.at(1.65, 0, -2.6); };

  // the neighbourhood: Sam's house (left), Jo's house (right)
  const MD = WD.meadow(E, { fenceOn: false }); MD.sun.key.position.set(9, 14, 8); MD.sun.key.target.position.set(5, 0, -4);
  Object.assign(MD.sun.key.shadow.camera, { left: -22, right: 22, top: 22, bottom: -22 }); MD.sun.key.shadow.camera.updateProjectionMatrix();
  const samH = PR.house({ wall: '#CFE0F2', roof: '#5A6B7F', door: '#D8343F' }); samH.position.set(0, 0, -6); MD.scene.add(samH);
  const joH = PR.house({ wall: '#F7E3A6', roof: '#2F8F5B', door: '#3C6FB6', trim: '#FFFFFF' }); joH.position.set(12, 0, -9); joH.rotation.y = -0.35; MD.scene.add(joH);
  { const f = WD.fence(10); f.position.set(-12, 0, -1); MD.scene.add(f); const f2 = WD.fence(5); f2.position.set(6, 0, -3.2); MD.scene.add(f2); }
  const mdSam = person('sam'), mdJo = person('jo'); [mdSam, mdJo].forEach((p) => MD.scene.add(p.group));
  const mdPeople = [mdSam, mdJo];
  const joFront = (dx, dz) => joH.localToWorld(V3(dx, 0, dz));
  const only = (...who) => mdPeople.forEach((p) => (p.group.visible = who.includes(p)));
  const fence = () => { only(mdSam, mdJo); mdSam.at(4.3, 0, -1.6); mdJo.at(6.6, 0, -1.9); };

  // ── 0 · intro: hook card slams on at t=0.05 so scrollers stop immediately ──
  { const st = cut(0);
    add({ id: 'B0', at: st, note: 'fence two-shot with instant hook card: ' + (O.hook ? O.hook.label : 'none'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); fence();
      mdSam.set({ mood: O.hook ? 'worried' : 'happy', sweat: O.hook ? 1 : 0, armR: [O.hook ? 40 : 140 + Math.sin(t * 9) * 12, -20], blink: blink(t) });
      mdJo.set({ mood: 'happy', armL: [140 + Math.sin(t * 9 + 1) * 12, -20], blink: blink(t, 1) });
      shoot(MD.scene, mdPeople, V3(4.9, 1.7, 6.2), V3(6.0, 1.65, 5.6), V3(5.45, 1.45, -1.7), null, k, { ...LOOKS.field, fov: 46 });
      blit();
      if (O.hook) receipt(540, 420, O.hook, clamp((t - 0.05) / 0.18), -0.03, 1.0);
    } });
    cue(st + 0.05, O.hook ? 'stamp' : 'whoosh', { gain: O.hook ? 0.85 : 0.6 }); cue(st + 0.5, 'pop', { gain: 0.6 }); cue(st + 0.9, 'pop', { gain: 0.6 }); }

  // ── 1 · Sam's choice: Sam at the counter, handing over his money ──
  { const st = cut(1), h = hit(1);
    add({ id: 'B1', at: st, note: "office: Sam slides his money across the counter; the banker grins", draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('sam'); const give = eo(seg(t, h - 0.4, h));
      inSam.set({ mood: 'proud', armR: [lerp(30, 85, give), lerp(-40, 0, give)], holdR: held, v: 'h1', blink: blink(t) });
      inBank.set({ mood: t > h ? 'happy' : 'neutral', armL: [lerp(20, 70, give), -60], armR: [20, 10], look: [-0.6, 0.2] });
      shoot(IN.scene, inPeople, V3(-1.6, 1.8, -0.5), V3(-1.0, 1.75, -1.1), V3(2.6, 1.35, -2.6), null, k, LOOKS.room);
      blit();
    } });
    cue(st, 'whoosh'); cue(h, 'ding', { gain: 0.6 }); }

  // ── 2 · Sam's number: banker close-up, sly; the first card slaps on ──
  { const st = cut(2), h = hit(2);
    add({ id: 'B2', at: st, note: 'banker close-up, sly grin; card: ' + (O.sam_number ? O.sam_number.label : 'none'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('sam'); const up = eob(clamp((t - h + 0.1) / 0.3));
      inBank.set({ mood: 'sly', armR: [lerp(20, 70, up), -40], armL: [20, 10], look: [0, -0.2], blink: blink(t) });
      inSam.set({ mood: 'neutral' });
      shoot(IN.scene, inPeople, V3(1.6, 1.9, -0.2), V3(2.0, 1.85, -0.8), V3(3.45, 1.45, -2.5), null, k, LOOKS.room);
      blit();
      receipt(540, 470, O.sam_number, clamp((t - h) / 0.2), -0.04);
    } });
    cue(st, 'whoosh'); if (O.sam_number) cue(h, 'boing', { gain: 0.6 }); }

  // ── 3 · Sam's result: Sam at home, shocked; then the banker laughs (card stays up) ──
  { const st = cut(3), h = hit(3), sub = Math.min(h + 1.3, Le(3) - 0.4), split = sub > h + 0.6;
    add({ id: 'B3', at: st, note: 'Sam close-up at his house, shocked; card: ' + (O.sam_result ? O.sam_result.label : 'none'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); only(mdSam); mdSam.at(0.2, 0, -1.0);
      const up = eob(seg(t, h + 0.2, h + 0.5));
      mdSam.set({ mood: t > h + 0.3 ? 'shock' : 'worried', sweat: 1, armL: [lerp(20, 140, up), 30], armR: [lerp(20, 140, up), 30], blink: blink(t) });
      shoot(MD.scene, mdPeople, V3(0.0, 1.6, 2.6), V3(0.15, 1.55, 1.7), V3(0.2, 1.25, -1.0), null, k, LOOKS.field);
      blit();
      receipt(540, 290, O.sam_result, clamp((t - h - 0.1) / 0.2), -0.05, 0.82);
    } });
    cue(st, 'whoosh'); if (O.sam_result) { cue(h + 0.1, 'stamp', { gain: 1 }); cue(h + 0.12, 'slam', { gain: 0.6 }); }
    if (split) {
      add({ id: 'B3b', at: sub, note: "the banker laughs, fanning cash; Sam's card stays on screen", draw(lt, d, t, blit) {
        const k = eio(clamp(lt / d)); atCounter('none');
        inBank.set({ mood: 'laugh', armR: [lerp(60, 120, (Math.sin(t * 8) + 1) / 2), -30], holdR: PROPS.cash(4), armL: [40, -60], holdL: PROPS.stack, v: 'rich', blink: blink(t) });
        shoot(IN.scene, inPeople, V3(1.8, 1.8, -0.4), V3(2.1, 1.75, -0.9), V3(3.55, 1.35, -2.5), null, k, LOOKS.room);
        blit();
        receipt(540, 290, O.sam_result, 1, -0.05, 0.82);
      } });
      cue(sub, 'whoosh', { gain: 0.5 }); cue(sub + 0.2, 'zip', { gain: 0.5 });
    } }

  // ── 4 · Jo's choice: pan from Sam's house to Jo's; Jo waves her prop ──
  { const st = cut(4), h = hit(4);
    add({ id: 'B4', at: st, note: "pan from Sam's house to Jo's; Jo waves on her path", draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); only(mdSam, mdJo); mdSam.at(0.2, 0, -1.0); mdJo.group.position.copy(joFront(0.6, 3.6));
      mdSam.set({ mood: 'tired', look: [0.8, 0] });
      mdJo.set({ mood: 'happy', armR: [lerp(40, 150, eo(seg(t, h - 0.5, h))) + Math.sin(t * 9) * 8, -10], holdR: held, v: 'h4', armL: [20, 10], blink: blink(t, 1) });
      const a = joFront(0.6, 3.6);
      shoot(MD.scene, mdPeople, V3(2.0, 2.4, 6.5), V3(7.5, 1.8, 6.0), V3(0.5, 1.3, -1), a.clone().setY(1.4), k, { ...LOOKS.field, fov: 44 });
      blit();
    } });
    cue(st, 'whoosh'); cue(h, 'pop', { gain: 0.7 }); }

  // ── 5 · Jo's number: Jo at the counter with a thick stack, banker sweats; green card ──
  { const st = cut(5), h = hit(5);
    add({ id: 'B5', at: st, note: 'office: Jo plonks a stack on the counter, the banker sweats; card: ' + (O.jo_number ? O.jo_number.label : 'none'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); atCounter('jo'); const give = eo(seg(t, h - 0.3, h + 0.1));
      inJo.set({ mood: 'smug', armR: [lerp(30, 85, give), lerp(-40, 0, give)], holdR: PROPS.stack, v: 'stk', blink: blink(t) });
      inBank.set({ mood: t > h + 0.2 ? 'worried' : 'neutral', sweat: t > h + 0.2 ? 1 : 0, look: [-0.6, 0.3], armL: [20, 10], armR: [20, 10] });
      shoot(IN.scene, inPeople, V3(-1.6, 1.8, -0.5), V3(-1.0, 1.75, -1.1), V3(2.6, 1.35, -2.6), null, k, LOOKS.room);
      blit();
      receipt(540, 290, O.jo_number, clamp((t - h) / 0.2), 0.04, 0.82);
    } });
    cue(st, 'whoosh'); cue(h, 'plop'); cue(h + 0.12, 'plop'); }

  // ── 6 · Jo's result: Jo jumps for joy at her house; then the banker sulks (card stays up) ──
  { const st = cut(6), h = hit(6), sub = Math.min(h + 1.3, Le(6) - 0.4), split = sub > h + 0.6;
    add({ id: 'B6', at: st, note: 'Jo at her house, jumping; card: ' + (O.jo_result ? O.jo_result.label : 'none'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); only(mdJo); mdJo.group.position.copy(joFront(0.6, 3.6));
      const yay = t > h + 0.2;
      mdJo.set({ mood: yay ? 'laugh' : 'smug', armL: [yay ? 150 : 60, 20], armR: [yay ? 150 : 20, 20], legs: yay && Math.sin(t * 9) > 0 ? 'jump' : 'stand', blink: blink(t, 0.4) });
      const a = joFront(0.6, 3.6);
      shoot(MD.scene, mdPeople, joFront(0.9, 7.0).setY(1.6), joFront(0.8, 6.1).setY(1.55), a.clone().setY(1.25), null, k, LOOKS.field);
      blit();
      receipt(540, 290, O.jo_result, clamp((t - h - 0.1) / 0.2), 0.04, 0.82);
    } });
    cue(st, 'whoosh'); if (O.jo_result) cue(h + 0.1, 'stamp', { gain: 0.8 }); cue(h + 0.3, 'sparkle', { gain: 0.6 });
    if (split) {
      add({ id: 'B6b', at: sub, note: "the banker sulks over one small bill; Jo's card stays on screen", draw(lt, d, t, blit) {
        const k = eio(clamp(lt / d)); atCounter('none');
        inBank.set({ mood: 'sad', armR: [50, -70], holdR: PROPS.bill, armL: [20, 10], v: 'poor', look: [0, 0.6], blink: blink(t) });
        shoot(IN.scene, inPeople, V3(2.1, 1.75, -0.6), V3(2.3, 1.7, -1.0), V3(3.55, 1.38, -2.5), null, k, LOOKS.room);
        blit();
        receipt(540, 290, O.jo_result, 1, 0.04, 0.82);
      } });
      cue(sub, 'whoosh', { gain: 0.5 }); cue(sub + 0.3, 'thud', { gain: 0.4 });
    } }

  // ── 7 · the gap: both at the fence, Jo laughs, Sam gapes; big gold card ──
  { const st = cut(7), h = hit(7);
    add({ id: 'B7', at: st, note: 'both at the fence: Jo laughs, Sam gapes; gold card: ' + (O.gap ? O.gap.label : 'none'), draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); fence();
      mdJo.set({ mood: 'laugh', armL: [150, 20], armR: [150, 20], blink: blink(t) });
      mdSam.set({ mood: 'shock', sweat: 1, look: [0.8, 0], armL: [20, 10], armR: [20, 10] });
      shoot(MD.scene, mdPeople, V3(5.4, 1.7, 5.8), V3(5.5, 1.6, 4.8), V3(5.45, 1.25, -1.7), null, k, { ...LOOKS.field, fov: 46 });
      blit();
      receipt(540, 470, O.gap, clamp((t - h - 0.1) / 0.2), -0.03, 1.08);
    } });
    cue(st, 'whoosh'); cue(h + 0.1, 'ding', { gain: 0.9 }); cue(h + 0.3, 'sparkle', { gain: 0.7 }); }

  // ── 8 · the lesson: Jo fans out her cash, camera pushes in ──
  { const st = cut(8);
    add({ id: 'B8', at: st, note: 'Jo fans out cash at her house, the camera pushes in', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / d)); only(mdJo); mdJo.group.position.copy(joFront(0.6, 3.6));
      mdJo.set({ mood: 'proud', armR: [lerp(40, 110, eo(clamp(lt / 0.6))), -20], holdR: PROPS.cash(3), v: 'cash', armL: [20, 10], blink: blink(t) });
      const a = joFront(0.6, 3.6);
      shoot(MD.scene, mdPeople, joFront(-1.0, 7.6).setY(1.8), joFront(0.3, 6.2).setY(1.6), a.clone().setY(1.35), null, k, LOOKS.field);
      blit();
    } });
    cue(st, 'whoosh'); cue(st + 0.4, 'zip', { gain: 0.5 }); }

  // ── 9 · the question: pull back from both; Sam's card vs Jo's card side by side ──
  { const st = cut(9);
    add({ id: 'B9', at: st, note: 'pull back from both; Sam (left) vs Jo (right) cards', draw(lt, d, t, blit) {
      const k = eio(clamp(lt / Math.min(d, 2.4))); fence();
      mdSam.set({ mood: 'sad', tears: lt > 0.8 ? 1 : 0, armL: [20, 10], armR: [20, 10] });
      mdJo.set({ mood: 'happy', armR: [150 + Math.sin(t * 9) * 15, 10], blink: blink(t) });
      shoot(MD.scene, mdPeople, V3(5.45, 1.8, 5.6), V3(5.45, 2.2, 7.0), V3(5.45, 1.4, -1.7), V3(5.45, 1.2, -1.7), k, { ...LOOKS.field, fov: 46 });
      blit();
      receipt(300, 520, O.cta_sam, clamp((lt - 0.15) / 0.2), -0.06, 0.78);
      receipt(780, 620, O.cta_jo, clamp((lt - 0.55) / 0.2), 0.05, 0.78);
    } });
    cue(st, 'whoosh'); if (O.cta_sam) cue(st + 0.15, 'stamp', { gain: 0.8 }); if (O.cta_jo) cue(st + 0.55, 'stamp', { gain: 0.9 }); }

  return { shots: S, cues: CUES };
}
