"""Draft one key-moment CG per main-story chapter with an LLM (via OpenRouter): which lines it covers,
who is in it, and an English scene description for Seedream. Output is reviewed by hand before use.

usage: python3 scripts/content/plan_cgs.py OUT.json [ep_003 ep_004 ...]
"""
import concurrent.futures as cf
import json
import os
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
STORY = json.loads((ROOT / 'content/stories/stories.json').read_text())
REFS = {  # character id → reference sprite (outfit chosen from the lines' own sprites when present)
    'protagonist': 'characters/protagonist.png', 'su_qingwan': 'characters/su_qingwan.png', 'lin_wanxing': 'characters/lin_wanxing.png',
    'shen_liuli': 'characters/shen_liuli.png', 'lu_zhiwei': 'characters/lu_zhiwei.png', 'chen_mo': 'characters/chen_mo.png',
    'zhao_tianyu': 'characters/zhao_tianyu.png', 'bai_mengyao': 'characters/bai_mengyao.png', 'wang_qiang': 'characters/wang_qiang.png',
    'zhou': 'npc/zhou.webp', 'qian': 'npc/qian.webp', 'lin_jie': 'npc/lin_jie.webp', 'akun': 'npc/akun.webp',
}

PROMPT = """You are the art director of a Chinese urban-fantasy otome / tycoon visual novel. Below is one chapter, one line per node:
index | type | speaker | sprites on stage | text (truncated).

Pick the single most visually striking KEY MOMENT of this chapter for a full-screen CG illustration (vertical 2:3).
Rules:
- It must be a moment that reads clearly as one image (an action, a reveal, an embrace, a confrontation, a stunning place), ideally involving the chapter's heroine or main rival.
- Choose 2 to 4 CONSECUTIVE node indices to show the CG on. They must be narration/thought/dialogue nodes (never system_choice/system_alert/minigame), all in the same place and moment.
- characters: ids present in the image, at most 3, chosen ONLY from: {refs}. Use the outfit implied by the sprites on stage (e.g. su_qingwan_gala.png means her gala gown).
- scene: 60-110 English words for the illustrator: setting, time of day, lighting, what each character is doing and their expression, composition/camera. No text, no logos, no brand names.
Return ONLY JSON: {{"start": int, "end": int, "characters": [..], "outfits": {{"id": "sprite file name if not the base"}}, "scene": "..."}}

CHAPTER {ep} 《{title}》 — {summary}
{outline}"""


def outline(ep):
    rows = []
    for i, n in enumerate(ep['nodes']):
        spr = ','.join(sorted({str(n.get(k, '')).split('/')[-1] for k in ('sprite', 'leftSprite', 'rightSprite') if n.get(k)}))
        rows.append(f"{i} | {n.get('type')} | {n.get('speaker') or '-'} | {spr or '-'} | {(n.get('text') or n.get('title') or '')[:70]}")
    return '\n'.join(rows)


def ask(ep):
    body = {
        'model': 'anthropic/claude-sonnet-5.5',
        'max_tokens': 700,
        'messages': [{'role': 'user', 'content': PROMPT.format(refs=', '.join(REFS), ep=ep['episodeId'], title=ep['title'], summary=ep.get('summary', '')[:200], outline=outline(ep))}],
    }
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('OPENROUTER_API_KEY', 'sk-or-dummy')})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                txt = json.load(r)['choices'][0]['message']['content']
            plan = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
            nodes = ep['nodes']
            assert 0 <= plan['start'] <= plan['end'] < len(nodes) and plan['end'] - plan['start'] <= 3
            assert all(nodes[i]['type'] in ('narration', 'thought', 'dialogue') for i in range(plan['start'], plan['end'] + 1))
            plan['characters'] = [c for c in plan.get('characters', []) if c in REFS][:3]
            plan['episode'] = ep['episodeId']
            plan['anchors'] = [(nodes[i].get('text') or '')[:14] for i in range(plan['start'], plan['end'] + 1)]
            return plan
        except Exception as e:  # noqa: BLE001
            err = e
    return {'episode': ep['episodeId'], 'error': str(err)}


if __name__ == '__main__':
    out = sys.argv[1]
    want = set(sys.argv[2:])
    eps = [e for v in STORY['volumes'] for e in v['episodes'] if (not want or e['episodeId'] in want)]
    with cf.ThreadPoolExecutor(6) as ex:
        plans = list(ex.map(ask, eps))
    pathlib.Path(out).write_text(json.dumps(plans, ensure_ascii=False, indent=2))
    print(sum('error' not in p for p in plans), 'planned,', sum('error' in p for p in plans), 'failed')
