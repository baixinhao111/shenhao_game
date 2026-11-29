"""Tag every main-story option with a stance (锋 edge / 谋 wit / 情 heart) and tilt the rewards of
choice pairs that used to pay exactly the same, so a choice is felt.

  锋 edge  : bold, confrontational  → more cash
  谋 wit   : careful, investigative → more 天枢积分
  情 heart : protective, intimate   → affection with the chapter's heroine (only one already met)

Run after editing the script: python3 scripts/content/story_stances.py
Idempotent: tilted options carry "stanceTilt": true and are skipped next time.
"""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = ROOT / 'content/stories/stories.json'

S = {  # option id → stance, read off the option wording
    'opt_ep001_1a': 'edge', 'opt_ep001_1b': 'wit', 'opt_ep001_2a': 'wit', 'opt_ep001_2b': 'edge',
    'opt_ep002_1a': 'edge', 'opt_ep002_1b': 'wit', 'opt_ep002_2a': 'heart', 'opt_ep002_2b': 'wit',
    'opt_ep003_1a': 'heart', 'opt_ep003_1b': 'wit', 'opt_ep003_2a': 'heart', 'opt_ep003_2b': 'wit',
    'opt_ep004_1a': 'wit', 'opt_ep004_1b': 'edge', 'opt_ep004_2a': 'edge', 'opt_ep004_2b': 'wit',
    'opt_ep005_1a': 'wit', 'opt_ep005_1b': 'edge', 'opt_ep005_2a': 'wit', 'opt_ep005_2b': 'edge',
    'opt_ep006_1a': 'heart', 'opt_ep006_1b': 'wit', 'opt_ep006_2a': 'heart', 'opt_ep006_2b': 'edge',
    'opt_ep007_1a': 'edge', 'opt_ep007_1b': 'wit', 'opt_ep007_2a': 'edge', 'opt_ep007_2b': 'wit',
    'opt_ep008_1a': 'wit', 'opt_ep008_1b': 'edge', 'opt_ep008_2a': 'heart', 'opt_ep008_2b': 'heart',
    'opt_ep009_1a': 'edge', 'opt_ep009_1b': 'wit', 'opt_ep009_2a': 'edge', 'opt_ep009_2b': 'wit',
    'opt_ep010_1a': 'heart', 'opt_ep010_1b': 'edge', 'opt_ep010_2a': 'heart', 'opt_ep010_2b': 'wit',
    'opt_ep011_1a': 'wit', 'opt_ep011_1b': 'edge', 'opt_ep011_2a': 'edge', 'opt_ep011_2b': 'wit',
    'opt_ep012_1a': 'heart', 'opt_ep012_1b': 'edge', 'opt_ep012_2a': 'edge', 'opt_ep012_2b': 'wit',
    'opt_ep013_1a': 'heart', 'opt_ep013_1b': 'wit', 'opt_ep013_2a': 'edge', 'opt_ep013_2b': 'wit',
    'opt_ep014_1a': 'edge', 'opt_ep014_1b': 'wit', 'opt_ep014_2a': 'heart', 'opt_ep014_2b': 'edge',
    'opt_ep015_1a': 'edge', 'opt_ep015_1b': 'wit', 'opt_ep015_2a': 'edge', 'opt_ep015_2b': 'heart',
    'opt_ep016_1a': 'edge', 'opt_ep016_1b': 'wit', 'opt_ep016_2a': 'edge', 'opt_ep016_2b': 'wit',
    'opt_ep017_1a': 'wit', 'opt_ep017_1b': 'heart', 'opt_ep017_2a': 'edge', 'opt_ep017_2b': 'wit',
    'opt_ep018_1a': 'heart', 'opt_ep018_1b': 'edge', 'opt_ep018_2a': 'heart', 'opt_ep018_2b': 'edge',
    'opt_ep019_1a': 'wit', 'opt_ep019_1b': 'edge', 'opt_ep019_2a': 'edge', 'opt_ep019_2b': 'wit',
    'opt_ep020_1a': 'edge', 'opt_ep020_1b': 'heart', 'opt_ep020_2a': 'heart', 'opt_ep020_2b': 'edge',
    'opt_ep021_1a': 'wit', 'opt_ep021_1b': 'heart', 'opt_ep021_2a': 'wit', 'opt_ep021_2b': 'edge',
    'opt_ep022_1a': 'heart', 'opt_ep022_1b': 'edge', 'opt_ep022_2a': 'heart', 'opt_ep022_2b': 'wit',
    'opt_ep023_1a': 'wit', 'opt_ep023_1b': 'edge', 'opt_ep023_2a': 'edge', 'opt_ep023_2b': 'wit',
    'opt_ep024_1a': 'heart', 'opt_ep024_1b': 'wit', 'opt_ep024_2a': 'wit', 'opt_ep024_2b': 'heart',
    'opt_ep025_1a': 'heart', 'opt_ep025_1b': 'wit', 'opt_ep025_2a': 'heart', 'opt_ep025_2b': 'wit',
    'opt_ep026_1a': 'heart', 'opt_ep026_1b': 'edge', 'opt_ep026_2a': 'edge', 'opt_ep026_2b': 'wit',
    'opt_ep027_1a': 'wit', 'opt_ep027_1b': 'heart',
    'opt_ep028_1a': 'edge', 'opt_ep028_1b': 'wit', 'opt_ep028_2a': 'wit', 'opt_ep028_2b': 'edge',
    'opt_ep029_1a': 'heart', 'opt_ep029_1b': 'wit', 'opt_ep029_2a': 'edge', 'opt_ep029_2b': 'heart',
    'opt_ep030_1a': 'wit', 'opt_ep030_1b': 'heart', 'opt_ep030_2a': 'wit', 'opt_ep030_2b': 'heart',
    'opt_ep031_1a': 'edge', 'opt_ep031_1b': 'heart', 'opt_ep031_2a': 'edge', 'opt_ep031_2b': 'heart',
    'opt_ep032_1a': 'wit', 'opt_ep032_1b': 'edge', 'opt_ep032_2a': 'edge', 'opt_ep032_2b': 'wit',
    'opt_ep033_1a': 'heart', 'opt_ep033_1b': 'edge', 'opt_ep033_2a': 'heart', 'opt_ep033_2b': 'edge',
    'opt_ep034_1a': 'wit', 'opt_ep034_1b': 'edge', 'opt_ep034_2a': 'edge', 'opt_ep034_2b': 'wit',
    'opt_ep035_1a': 'heart', 'opt_ep035_1b': 'edge', 'opt_ep035_2a': 'heart', 'opt_ep035_2b': 'wit',
    'opt_ep036_1a': 'edge', 'opt_ep036_1b': 'heart',
}
# the episode where each heroine is met; affection on an unmet heroine would unlock her early on the server
MET_AT = {'su_qingwan': 6, 'lin_wanxing': 8, 'shen_liuli': 16, 'lu_zhiwei': 19}


def main():
    d = json.loads(P.read_text())
    stats = collections.Counter()
    for v in d['volumes']:
        for e in v['episodes']:
            epn = int(e['episodeId'].split('_')[1])
            talk = collections.Counter(n.get('speaker') for n in e['nodes'] if n.get('speaker') in MET_AT)
            focus = next((h for h, c in talk.most_common() if c >= 2 and epn > MET_AT[h]), None)

            def walk(nodes):
                for n in nodes or []:
                    if n.get('type') == 'system_choice':
                        opts = n.get('options', [])
                        same = len({json.dumps(o.get('reward'), sort_keys=True) + json.dumps(o.get('cost'), sort_keys=True) for o in opts}) == 1
                        for o in opts:
                            st = S.get(o['id'], 'heart' if len(opts) > 2 else None)
                            if not st:
                                continue
                            o['stance'] = st
                            stats[st] += 1
                            if not same or o.get('stanceTilt') or len(opts) > 2:
                                continue
                            r = dict(o.get('reward') or {})
                            pts = int(r.get('sysPoints', 0))
                            if st == 'edge':
                                if r.get('cash') and not r.get('critMultiplier'):
                                    r['cash'] = int(round(r['cash'] * 1.25, -4))
                                else:
                                    r['cash'] = int(r.get('cash', 0)) + max(30000, pts * 10000)
                            elif st == 'wit':
                                r['sysPoints'] = int(round(pts * 1.4 / 5) * 5) or 10
                            else:
                                h = r.get('affectionHeroine') or focus
                                if h:
                                    r['affectionHeroine'] = h
                                    r['affectionGain'] = int(r.get('affectionGain', 0)) + 8
                                else:
                                    r['sysPoints'] = int(round(pts * 1.2 / 5) * 5) or 10
                            o['reward'] = r
                            o['stanceTilt'] = True
                            stats['tilted'] += 1
                    for o in n.get('options', []) or []:
                        walk(o.get('branchNodes'))

            walk(e['nodes'])
    P.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print(dict(stats))


if __name__ == '__main__':
    main()
