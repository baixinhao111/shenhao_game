"""Tag key story lines with CG illustrations and expression variants.

  cg         : full-bleed illustration shown behind the line (sprites hidden), assets/story/cg/*.jpg
  expression : speaker sprite variant, /assets/characters/<speaker>_<expression>.png
               (the client only swaps when the variant exists — see EXPRESSIONS in VisualNovelTheater.tsx)

Lines are matched by episode + the start of their text, so re-running is safe after other edits.
Run: python3 scripts/content/story_visuals.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = ROOT / 'content/stories/stories.json'

CG = {
    # ep_001: 白梦瑶 ends it through the half-lowered car window
    ('ep_001', '十八平隔断间'): '/assets/story/cg/cg_ep001.jpg',
    ('ep_001', '雨点砸在全景天窗上'): '/assets/story/cg/cg_ep001.jpg',
    ('ep_001', '存折里那十一万四'): '/assets/story/cg/cg_ep001.jpg',
    # ep_002: 陈默 arrives at dawn with the black umbrella
    ('ep_002', '暴雨终于在破晓前收尾'): '/assets/story/cg/cg_ep002.jpg',
    ('ep_002', '车门开启，一名身着炭灰'): '/assets/story/cg/cg_ep002.jpg',
    ('ep_002', '陆少爷，十年静默期满'): '/assets/story/cg/cg_ep002.jpg',
}

EXPRESSION = {
    ('ep_005', '盛世资本的账，不听供应商'): 'cold',
    ('ep_005', '我很少看走眼'): 'smile',
    ('ep_006', '请便。外头雨凉'): 'smile',
    ('ep_006', '说起来不怕你笑话'): 'smile',
    ('ep_006', '外人都说盛世总裁风光无两'): 'moved',
    ('ep_006', '扫吧，这是我自己的私人微信号'): 'smile',
    ('ep_010', '这么晚约到顶层来'): 'cold',
    ('ep_010', '……上回那杯姜茶'): 'smile',
    ('ep_010', '……你永远有你的算盘'): 'moved',
    ('ep_012', '七折贱卖盛世'): 'cold',
    ('ep_012', '划算的买卖？陆沉'): 'moved',
    ('ep_012', '把它交给你，意味着'): 'moved',
    ('ep_020', '听说昨晚城南地下鬼市'): 'cold',
    ('ep_020', '……你从哪儿拿到这份交割总表'): 'moved',
    ('ep_020', '陆沉，我们都是靠账本吃饭的人'): 'cold',
    ('ep_020', '以后你要查 2016'): 'cold',
    ('ep_020', '爸……您当年拼了命'): 'moved',
}


def planned_cgs():
    """one key-moment CG per chapter, drafted in scripts/content/cg_plans.json (anchors = line text prefixes);
    only chapters whose image exists on disk are tagged"""
    out = {}
    for p in json.loads((ROOT / 'scripts/content/cg_plans.json').read_text()):
        url = f"/assets/story/cg/cg_{p['episode'].replace('_', '')}.jpg"
        if (ROOT / 'client/public' / url.lstrip('/')).exists():
            out.update({(p['episode'], a): url for a in p['anchors']})
    return out


def main():
    CG.update(planned_cgs())
    d = json.loads(P.read_text())
    hits = {'cg': 0, 'expression': 0}
    for v in d['volumes']:
        for e in v['episodes']:
            for n in e['nodes']:
                t = n.get('text') or ''
                for (ep, prefix), url in CG.items():
                    if e['episodeId'] == ep and t.startswith(prefix):
                        n['cg'] = url
                        hits['cg'] += 1
                for (ep, prefix), expr in EXPRESSION.items():
                    if e['episodeId'] == ep and t.startswith(prefix):
                        n['expression'] = expr
                        hits['expression'] += 1
    P.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print(hits, 'expected', {'cg': len(CG), 'expression': len(EXPRESSION)})


if __name__ == '__main__':
    main()
