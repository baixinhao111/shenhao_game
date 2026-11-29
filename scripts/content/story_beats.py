"""Insert 「亲自上场」 beats into the main story: a node { type: 'minigame', game } that lets the player play the
scene for real (story mode: no stake). Win and loss both rejoin the plot; a first win pays rewardPoints once.

Run after editing the script: python3 scripts/content/story_beats.py   (idempotent by beat id)
Each beat goes right before the chapter's n-th system_choice.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = ROOT / 'content/stories/stories.json'

BEATS = [
    {
        'episode': 'ep_011', 'before_choice': 2,
        'node': {
            'type': 'minigame', 'id': 'beat_ep011_race', 'game': 'race', 'rewardPoints': 40,
            'title': '三号发夹弯 · 亲自握紧方向盘',
            'text': '亲自上场：跟着天枢的暗金轨迹，四段换挡切进外侧干地',
            'winNodes': [{'type': 'narration', 'effect': 'impact', 'text': '换挡、松油、再补满——四段节奏一次也没踩错。暗红超跑的尾灯在后视镜里越缩越小，你亲手把车头送出了三号弯。'}],
            'loseNodes': [{'type': 'thought', 'text': '手心全是汗，第三段换挡慢了半拍。好在天枢的轨迹线始终贴在前挡上，替我把最后几十米稳稳兜了回来。'}],
        },
    },
    {
        'episode': 'ep_016', 'before_choice': 2,
        'node': {
            'type': 'minigame', 'id': 'beat_ep016_live', 'game': 'live', 'rewardPoints': 45, 'affectionHeroine': 'shen_liuli',
            'title': '最后九十秒 · 亲手打榜',
            'text': '亲自上场：卡住双倍窗口、留好绝杀，把假榜压回去',
            'winNodes': [{'type': 'narration', 'effect': 'flash', 'text': '最后十秒，你按下绝杀的那一刻，大屏上的票数柱像被人从中间劈开。沈琉璃在台上回头，目光穿过整座演播厅，直直落在一号包厢。'}],
            'loseNodes': [{'type': 'thought', 'text': '赵天宇的补刀脚本比我预想的还快……不过天枢早就算好了这一手，真正的底牌还没亮出来。'}],
        },
    },
    {
        'episode': 'ep_023', 'before_choice': 2,
        'node': {
            'type': 'minigame', 'id': 'beat_ep023_stock', 'game': 'stock', 'rewardPoints': 50, 'affectionHeroine': 'su_qingwan',
            'title': '10:15 总攻 · 亲手下单',
            'text': '亲自上场：在盘口上开一单，平仓时浮盈就算拿下',
            'winNodes': [{'type': 'narration', 'effect': 'impact', 'text': '成交回报一行接一行刷满屏幕。你亲手挂下的那一单，正是捅穿 20.60 元的第一刀。'}],
            'loseNodes': [{'type': 'thought', 'text': '盘口的反抽比预想的更凶。好在钱总的主力已经顶上来了——这一刀，交给天枢替我补完。'}],
        },
    },
]


def main():
    d = json.loads(P.read_text())
    eps = {e['episodeId']: e for v in d['volumes'] for e in v['episodes']}
    added = 0
    for b in BEATS:
        nodes = eps[b['episode']]['nodes']
        if any(n.get('id') == b['node']['id'] for n in nodes):
            continue
        choices = [i for i, n in enumerate(nodes) if n.get('type') == 'system_choice']
        at = choices[b['before_choice'] - 1]
        nodes.insert(at, b['node'])
        added += 1
    P.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('beats added:', added)


if __name__ == '__main__':
    main()
