"""Insert callback lines into later chapters: a line that only shows if the player picked a given option
earlier (node field "ifChosen"). The main plot is untouched; each callback is one extra beat.

Run after editing the script: python3 scripts/content/story_callbacks.py   (idempotent: ids "cb_*")
Each entry: target episode, the speaker whose FIRST line is the anchor (callbacks go right after it),
then one variant per earlier option: (option id, node type, speaker or None, text).
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = ROOT / 'content/stories/stories.json'
PROTAGONIST = '/assets/characters/protagonist.png'

CALLBACKS = [
    ('ep_004', 'bai_mengyao', [
        ('opt_ep001_1a', 'thought', None, '三天前高架下，我当着她的面把三年旧账一笔勾销。如今再看这张笑脸，心里竟连一丝波澜都没有。'),
        ('opt_ep001_1b', 'thought', None, '车牌、十点半、定金与尾款——那晚在泥水边记下的每一个数字，此刻都整整齐齐摆在眼前。'),
    ]),
    ('ep_008', 'lin_wanxing', [
        ('opt_ep007_2a', 'thought', None, '三天前那五十万定金锁下的铺面，就在她每天小跑着赶地铁的那条街口。她还不知道。'),
        ('opt_ep007_2b', 'thought', None, '意向函签了，价还在谈。约她三天后在路演厅清账，她果然连五分钟都觉得是失礼。'),
    ]),
    ('ep_010', 'su_qingwan', [
        ('opt_ep006_1a', 'dialogue', 'su_qingwan', '……上回那杯姜茶，我后来让助理去问了配方。别多想，只是胃药吃腻了。'),
        ('opt_ep006_1b', 'dialogue', 'su_qingwan', '你上次在面摊替我拆的那几处破绽，二叔这周补上了两处。剩下那一处，我一直留着。'),
    ]),
    ('ep_012', 'su_qingwan', [
        ('opt_ep010_2a', 'thought', None, '我说过分得清谁在托底、谁在挖坑。这一回，该让她亲眼看清挖坑的人坐在哪里。'),
        ('opt_ep010_2b', 'thought', None, '背靠背锁死盛世底档的约定才过去两天，苏文渊就迫不及待地亮出了刀。'),
    ]),
    ('ep_017', 'shen_liuli', [
        ('opt_ep015_2a', 'dialogue', 'shen_liuli', '那晚你说一号榜席归你，我还当是老板们的场面话。没想到你真的守到了最后一秒。'),
        ('opt_ep015_2b', 'dialogue', 'shen_liuli', '那份霸王合约烧成灰的时候，我在后台笑得像个傻子……所以今晚，我想让你见见他。'),
    ]),
    ('ep_022', 'su_qingwan', [
        ('opt_ep020_2a', 'narration', None, '桌角压着那张泛黄的合照——那天他收下结算函，却把它留在了她桌上。她看了它一眼，笔尖迟迟没有落下。'),
        ('opt_ep020_2b', 'narration', None, '抽屉最上层，是那份他签得干脆利落的解约书。她曾以为那一笔划清了所有关系，此刻却越看越像一句没说出口的「等我」。'),
    ]),
    ('ep_025', 'lin_wanxing', [
        ('opt_ep008_2a', 'thought', None, '她说过要在音乐会上完整弹一首夜曲给我听。头排那个位置——谁也别想拆掉这个舞台。'),
        ('opt_ep008_2b', 'thought', None, '练完琴一起去吃热汤面的约定，她多半忘了。这几天，她恐怕连饭都顾不上吃。'),
    ]),
    ('ep_029', 'lu_zhiwei', [
        ('opt_ep018_2a', 'dialogue', 'lu_zhiwei', '……那天你说父辈并肩铸枢，今夜换我们联手。我当时嫌你肉麻，回去却偷偷把这句话存进了备忘录。'),
        ('opt_ep018_2b', 'dialogue', 'lu_zhiwei', '说好的双倍经费和冰美式，你还欠我十七杯。今晚要是开出什么吓人的东西，你得先还清再说。'),
    ]),
    ('ep_033', 'lin_wanxing', [
        ('opt_ep026_1a', 'dialogue', 'lin_wanxing', '……上次在后台，你也是这样，一句话不多说，只递给我一方丝帕。'),
        ('opt_ep026_1b', 'dialogue', 'lin_wanxing', '你每次出现都像那晚在后台一样，三分钟就把乱成一团的事全理顺……可这一次，是我家里的事。'),
    ]),
    ('ep_036', 'shen_liuli', [
        ('opt_ep030_2a', 'dialogue', 'shen_liuli', '那张大股东黑卡我一次都没刷过。等你从京城回来，我要拿它请你喝庆功酒。'),
        ('opt_ep030_2b', 'dialogue', 'shen_liuli', '还有，你欠我一次没有霓虹的海上日出。日子我已经记进行程表了，别想赖账。'),
    ]),
]


def main():
    d = json.loads(P.read_text())
    eps = {e['episodeId']: e for v in d['volumes'] for e in v['episodes']}
    added = 0
    for ep_id, anchor_speaker, variants in CALLBACKS:
        nodes = eps[ep_id]['nodes']
        if any(str(n.get('id', '')).startswith(f'cb_{ep_id}_') for n in nodes):
            continue
        i = next(k for k, n in enumerate(nodes) if n.get('speaker') == anchor_speaker)
        anchor = nodes[i]
        left = anchor.get('leftSprite') or PROTAGONIST
        right = anchor.get('rightSprite') or anchor.get('sprite')
        new = []
        for k, (opt, typ, speaker, text) in enumerate(variants):
            n = {'type': typ, 'id': f'cb_{ep_id}_{k}', 'ifChosen': [opt], 'text': text}
            if typ == 'narration':
                # keep the stage exactly as the anchor had it (陆沉 may not be in the room)
                for key in ('sprite', 'leftSprite', 'rightSprite'):
                    if anchor.get(key):
                        n[key] = anchor[key]
            else:
                n['leftSprite'] = left
                if right:
                    n['rightSprite'] = right
            if typ == 'dialogue':
                n.update(speaker=speaker, name=anchor.get('name'), role=anchor.get('role'), activeSide='right')
            elif typ == 'thought':
                n['activeSide'] = 'left'
            elif n.get('leftSprite') or n.get('rightSprite'):
                n['activeSide'] = 'none'
            new.append(n)
            added += 1
        nodes[i + 1:i + 1] = new
    P.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('callback nodes added:', added)


if __name__ == '__main__':
    main()
