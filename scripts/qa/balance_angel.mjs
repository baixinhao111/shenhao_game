// Expected return of 天使投资 under different strategies (exact enumeration, mirrors server/src/minigames.ts).
// usage: node scripts/qa/balance_angel.mjs [gemChance gemAvg solidAvg hypeAvg questions hintNamesGem]
const [GEM_P, GEM, SOLID, HYPE, Q, HINT_GEM] = (process.argv.slice(2).length ? process.argv.slice(2) : ['0.3', '2.1', '0.95', '0.2', '1', '0']).map(Number);
// layouts: one slot is gem (GEM_P) or solid, one solid, one hype; positions shuffled → enumerate all 3! orders
const perms = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
const worlds = [];
for (const [first, p] of [['gem', GEM_P], ['solid', 1 - GEM_P]])
  for (const pm of perms) {
    const base = [first, 'solid', 'hype'];
    worlds.push({ p: p / 6, types: pm.map((i) => base[i]) });
  }
const val = { gem: GEM, solid: SOLID, hype: HYPE };
const best = (ws) => {
  // choose the index with best posterior mean given the consistent worlds
  const tot = ws.reduce((a, w) => a + w.p, 0);
  let b = 0;
  for (let i = 0; i < 3; i++) b = Math.max(b, ws.reduce((a, w) => a + w.p * val[w.types[i]], 0) / tot);
  return b;
};
function evStrategy(asks, useHint) {
  // asks: how many questions; the player asks greedily index 0, then 1 (symmetry makes the choice irrelevant)
  let ev = 0;
  for (const w of worlds) {
    // information: types of asked indices, plus the hint (names the hype; or the gem if HINT_GEM and one exists)
    const consistent = worlds.filter((x) => {
      for (let i = 0; i < asks; i++) if (x.types[i] !== w.types[i]) return false;
      if (useHint) {
        const hintIdx = HINT_GEM && w.types.includes('gem') ? w.types.indexOf('gem') : w.types.indexOf('hype');
        const xIdx = HINT_GEM && x.types.includes('gem') ? x.types.indexOf('gem') : x.types.indexOf('hype');
        if (hintIdx !== xIdx || (HINT_GEM && w.types.includes('gem') !== x.types.includes('gem'))) return false;
      }
      return true;
    });
    // value realised = posterior-best choice evaluated in the true world
    const tot = consistent.reduce((a, x) => a + x.p, 0);
    let bi = 0, bv = -1;
    for (let i = 0; i < 3; i++) {
      const m = consistent.reduce((a, x) => a + x.p * val[x.types[i]], 0) / tot;
      if (m > bv) { bv = m; bi = i; }
    }
    ev += w.p * val[w.types[bi]];
  }
  return ev;
}
const blind = worlds.reduce((a, w) => a + w.p * (val[w.types[0]] + val[w.types[1]] + val[w.types[2]]) / 3, 0);
console.log(`gem ${GEM_P} ×${GEM} · solid ×${SOLID} · hype ×${HYPE} · questions ${Q} · hint names ${HINT_GEM ? 'gem/hype' : 'hype'}`);
console.log('  blind pick         ', blind.toFixed(3));
for (let a = 0; a <= Q; a++) console.log(`  ask ${a}${' '.repeat(14)}`, evStrategy(a, false).toFixed(3), '  + hint', evStrategy(a, true).toFixed(3));
