// Story beats (剧情「亲自上场」) and story choice data: node scripts/qa/story_beats.test.mjs  (server running)
const B = process.env.API || 'http://localhost:3080/api';
let token = '';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('  FAIL:', m); } };
const api = async (p, b) => {
  const r = await fetch(B + p, { method: b ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}) }, body: b ? JSON.stringify(b) : undefined });
  const j = await r.json();
  return { ok: r.ok, ...j };
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function firstChoices(nodes, o = []) { for (const n of nodes || []) if (n.type === 'system_choice' && n.options?.length) { const x = n.options.find((y) => !(y.cost?.cash || y.cashCost)) || n.options[0]; o.push(x.id); firstChoices(x.branchNodes, o); } return o; }

const reg = await api('/auth/register', { username: 'sb' + Date.now(), password: '123456', nickname: '陆沉', adminSecret: process.env.ADMIN_SECRET || 'tianshu_gm_2026' });
token = reg.token;
const eps = reg.state.stories.volumes.flatMap((v) => v.episodes);
const cash = async () => (await api('/state')).state.player.cash;
const pts = async () => (await api('/state')).state.player.sysPoints;

console.log('== data');
const beats = eps.flatMap((e) => e.nodes.filter((n) => n.type === 'minigame').map((n) => ({ ep: e.episodeId, ...n })));
ok(beats.length >= 3 && beats.every((b) => ['race', 'live', 'stock'].includes(b.game) && b.winNodes?.length && b.loseNodes?.length), 'beats present with win/lose lines');
const opts = eps.flatMap((e) => e.nodes.filter((n) => n.type === 'system_choice').flatMap((n) => n.options));
ok(opts.every((o) => ['edge', 'wit', 'heart'].includes(o.stance)), 'every option has a stance');
const cbs = eps.flatMap((e) => e.nodes.filter((n) => n.ifChosen));
const allIds = new Set(opts.map((o) => o.id));
ok(cbs.length >= 10 && cbs.every((n) => n.ifChosen.every((id) => allIds.has(id))), `callbacks reference real options (${cbs.length})`);

console.log('== gating');
let r = await api('/mg/race/start', { story: 'beat_ep011_race' });
ok(!r.ok && /还没读到/.test(r.error), 'beat locked before its chapter: ' + r.error);
r = await api('/mg/race/start', { story: 'beat_ep016_live' });
ok(!r.ok, 'beat must match its game');
r = await api('/mg/race/start', { story: 'nope' });
ok(!r.ok, 'unknown beat rejected');

// money + read up to ep_011
await api('/admin/mail/send', { targetUserId: reg.state.user.id, title: 'QA', cash: 500000000 });
const mail = (await api('/state')).state.mails.find((m) => !m.claimed);
await api('/mail/claim', { mailId: mail.id });
for (const ep of eps.slice(0, 10)) {
  const st = (await api('/state')).state;
  if (st.player.energy < 30) await api('/system/mall/buy', { itemId: 'item_energy_drink' });
  const ids = firstChoices(ep.nodes);
  const x = await api('/story/complete', { episodeId: ep.episodeId, choiceId: ids[0] || '', choiceIds: ids });
  if (!x.ok) { console.log('  story stopped at', ep.episodeId, x.error); break; }
  if (ep.episodeId === 'ep_001') ok(Array.isArray(x.choices) && x.choices.every((c) => c.stance), 'complete returns the choice recap with stances');
}
const st = (await api('/state')).state;
ok(Array.isArray(st.stories.chosen) && st.stories.chosen.length >= 20, 'state carries chosen option ids');
ok(st.stories.stance && st.stories.stance.edge + st.stories.stance.wit + st.stories.stance.heart >= 20, 'state carries the stance tally');
ok(st.stories.lastCompletedAt > 0, 'state carries lastCompletedAt');

console.log('== race beat');
const c0 = await cash();
const e0 = (await api('/state')).state.player.energy;
r = await api('/mg/race/start', { story: 'beat_ep011_race' });
ok(r.ok && r.session.stake === 0, 'story race starts with no stake');
const e1 = (await api('/state')).state.player.energy;
ok((await cash()) === c0 && e1 === e0, 'story race costs neither cash nor energy');
const perfect = r.session.segments.map((g) => Math.max(130, Math.round((g.center / g.speed) * 1000)));
let won = false;
for (let k = 0; k < 6 && !won; k++) {
  if (k) r = await api('/mg/race/start', { story: 'beat_ep011_race' });
  await sleep(8200);
  const p0 = await pts();
  const f = await api('/mg/race/finish', { id: r.session.id, taps: r.session.segments.map((g) => Math.max(130, Math.round((g.center / g.speed) * 1000))) });
  ok(f.ok && f.result.story === true && f.result.payout === 0, 'story race pays nothing');
  if (f.result.win) {
    won = true;
    ok(f.result.firstWin && f.result.rewardPoints === 40 && (await pts()) >= p0 + 40, 'first win pays the beat bonus once');
  }
}
ok(won, 'won a story race within 6 tries (road luck)');
if (won) {
  for (let k = 0; k < 6; k++) {
    r = await api('/mg/race/start', { story: 'beat_ep011_race' });
    await sleep(8200);
    const f = await api('/mg/race/finish', { id: r.session.id, taps: r.session.segments.map((g) => Math.max(130, Math.round((g.center / g.speed) * 1000))) });
    if (f.result.win) { ok(!f.result.firstWin && f.result.rewardPoints === 0, 'second win pays nothing'); break; }
  }
}
ok((await cash()) === c0, 'cash unchanged after story races');
console.log(`\nRESULT: ${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
