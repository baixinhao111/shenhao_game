"""Tag dialogue lines with an expression variant using a small LLM (via OpenRouter).
Only speakers that have variants on disk, only lines showing their base sprite, only clear cases
(neutral lines stay untagged). Lines already tagged by hand are kept.

usage: python3 scripts/content/tag_expressions.py [--apply PLAN.json | --plan OUT.json ep_001 ...]
"""
import concurrent.futures as cf
import json
import os
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = ROOT / 'content/stories/stories.json'
SETS = {
    'protagonist': ['smile', 'cold', 'moved'], 'su_qingwan': ['smile', 'cold', 'moved'], 'lin_wanxing': ['smile', 'cold', 'moved'],
    'shen_liuli': ['smile', 'cold', 'moved'], 'lu_zhiwei': ['smile', 'cold', 'moved'], 'chen_mo': ['smile', 'cold', 'moved'],
    'bai_mengyao': ['smile', 'cold', 'moved'], 'zhao_tianyu': ['smug', 'angry', 'panic'],
}
# outfit sprites with their own expression set (same faces as the base sprite)
OUTFITS = {'protagonist_early', 'su_qingwan_gala', 'su_qingwan_home', 'lin_wanxing_gala', 'lin_wanxing_home',
           'shen_liuli_gala', 'shen_liuli_home', 'lu_zhiwei_gala', 'lu_zhiwei_home'}
MEANING = 'smile=warm/teasing/pleased, cold=stern/guarded/contemptuous/angry, moved=touched/sad/tearful/vulnerable; for zhao_tianyu: smug=arrogant sneer, angry=furious, panic=frightened/losing'


def speaker_sprite(n):
    side = n.get('activeSide')
    for s in ([n.get('leftSprite')] if side == 'left' else [n.get('rightSprite'), n.get('leftSprite')]) + [n.get('sprite')]:
        if s and s.split('/')[-1].startswith(n['speaker']):
            return s.split('/')[-1]
    return ''


def candidates(ep):
    out = []
    for i, n in enumerate(ep['nodes']):
        sp = n.get('speaker')
        if n.get('type') == 'dialogue' and sp in SETS and speaker_sprite(n)[:-4] in ({sp} | {o for o in OUTFITS if o.startswith(sp + '_')}) and not n.get('expression'):
            out.append((i, sp, (n.get('text') or '')[:90]))
    return out


def ask(ep):
    cands = candidates(ep)
    if not cands:
        return ep['episodeId'], {}
    lines = '\n'.join(f'{i}|{sp}|{t}' for i, sp, t in cands)
    prompt = (f'Chinese visual novel lines (index|speaker|text). Pick a facial expression ONLY where the emotion is clear; '
              f'leave neutral/plain lines out (tag at most about 40% of lines). Allowed: {MEANING}. '
              f'Return ONLY JSON object index→expression, e.g. {{"12":"smile"}}.\n{lines}')
    body = {'model': 'anthropic/claude-haiku-5.5', 'max_tokens': 400, 'messages': [{'role': 'user', 'content': prompt}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('OPENROUTER_API_KEY', 'sk-or-dummy')})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    raw = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
    allowed = {i: sp for i, sp, _ in cands}
    return ep['episodeId'], {int(k): v for k, v in raw.items() if int(k) in allowed and v in SETS[allowed[int(k)]]}


def main():
    d = json.loads(P.read_text())
    eps = {e['episodeId']: e for v in d['volumes'] for e in v['episodes']}
    if sys.argv[1] == '--apply':
        plan = json.loads(pathlib.Path(sys.argv[2]).read_text())
        n = 0
        for ep_id, tags in plan.items():
            nodes = eps[ep_id]['nodes']
            for k, expr in tags.items():
                node = nodes[int(k)]
                if node.get('type') == 'dialogue' and not node.get('expression'):
                    node['expression'] = expr
                    n += 1
        P.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
        print('tagged', n)
        return
    out, want = sys.argv[2], sys.argv[3:]
    with cf.ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(ask, [eps[w] for w in want]))
    prev = json.loads(pathlib.Path(out).read_text()) if pathlib.Path(out).exists() else {}
    prev.update({k: {str(i): e for i, e in v.items()} for k, v in res.items()})
    pathlib.Path(out).write_text(json.dumps(prev, ensure_ascii=False, indent=1))
    print({k: len(v) for k, v in res.items()})


if __name__ == '__main__':
    main()
