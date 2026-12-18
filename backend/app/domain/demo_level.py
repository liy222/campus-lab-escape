"""A fixed, authored level for a first visit, independent of model generation."""
from .generated import compile_level
from .generation_content_v2 import CONTENT_VERSION, assemble_draft, select_blueprint

THEME = '雨夜天文社'
ROOM_COUNT = 3
DIFFICULTY = 'normal'
SOURCE = 'demo:astronomy:v1'


def compile_demo():
    """Use the same names, access rules, admission checks and replay as a new level."""
    blueprint = select_blueprint(ROOM_COUNT, DIFFICULTY, seed=2)
    names = {
        'obj_key': '黄铜门钥匙',
        'obj_device_source': '望远镜机组清单',
        'obj_relation': '观测顺位卡',
        'obj_puzzle_5': '前厅门锁控制器',
        'obj_extra_code_a': '底片编号上联',
        'obj_extra_code_b': '底片编号下联',
        'obj_puzzle_4': '底片核验终端',
        'obj_puzzle_3': '观测室门禁供电箱',
        'obj_code_source': '星轨曝光记录',
        'obj_puzzle_2': '望远镜机组控制台',
        'obj_puzzle_1': '天台出口门禁终端',
    }
    draft = assemble_draft(blueprint, {
        'content_version': CONTENT_VERSION,
        'blueprint_id': blueprint.blueprint_id,
        'title': '雨夜天文社 · 最后一张底片',
        'story': '天文社搬走的前夜，一张无人认领的底片留在窗台。照片里的星轨断了一截，尽头正对着旧楼天台。',
        'rooms': {
            'G1': {'name': '天文社前厅', 'description': '雨点敲着旧窗。星图边缘卷起，露出一圈褪色的铅笔印。'},
            'G2': {'name': '底片整理室', 'description': '晾片绳还在轻轻摇晃。暗红色的灯光里，两联薄纸泛着银光。'},
            'G3': {'name': '天台观测室', 'description': '雨声渐歇，穹顶的缝隙里透出一抹星光。'},
        },
        'objects': {slot: {'name': name} for slot, name in names.items()},
        'parameters': {
            'digits': list('6185'), 'positions': [3, 1, 4, 2],
            'devices': ['device_b', 'device_a', 'device_d', 'device_c'],
            'extra_digits': list('2749'),
        },
    })
    return compile_level(draft, ROOM_COUNT, DIFFICULTY)
