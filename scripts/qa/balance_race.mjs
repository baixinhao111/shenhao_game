// Expected return of 街头竞速 by player accuracy (mirrors raceScore/settleRace in server/src/minigames.ts).
// usage: node scripts/qa/balance_race.mjs   (RACE="win,perfect,luckW,perfW" to try other values)
const W = [1, 1.3, 1.3, 1.5];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const rand = (a, b) => a + Math.random() * (b - a);
const [WIN, PERFECT, LUCK, PERF_W] = (process.env.RACE || "1.65,1.85,0.5,0.38").split(",").map(Number);
function score(accs, power, luck) {
  const perf = accs.reduce((a, x, i) => a + W[i] * x, 0) / W.reduce((a, b) => a + b, 0);
  return perf * PERF_W + (clamp(power, 0, 120) / 100) * (1 - PERF_W - LUCK) + luck * LUCK;
}
function race(mean, spread, power, level) {
  const accs = W.map(() => clamp(mean + rand(-spread, spread), 0, 1));
  const oppPower = clamp(Math.round(power + rand(-15, 20) + level * 8), 20, 110);
  const oppMean = clamp(rand(0.55, 0.85) + level * 0.03, 0, 0.95);
  const opp = W.map(() => clamp(oppMean + rand(-0.15, 0.15), 0.2, 1));
  const win = score(accs, power, Math.random()) > score(opp, oppPower, Math.random());
  const perfect = win && accs.every((a) => a >= 0.9);
  return win ? (perfect ? PERFECT : WIN) : 0;
}
for (const power of [22, 55, 78]) {
  console.log(`car power ${power}`);
  for (const [label, m, sp] of [['sloppy  ', 0.45, 0.35], ['average ', 0.72, 0.2], ['good    ', 0.85, 0.12], ['expert  ', 0.94, 0.06], ['perfect ', 1, 0]]) {
    const row = [0, 1, 2].map((lv) => { let s = 0; const N = 40000; for (let i = 0; i < N; i++) s += race(m, sp, power, lv); return (s / N).toFixed(2); });
    console.log(`  ${label} EV by stake tier: ${row.join(' / ')}`);
  }
}
