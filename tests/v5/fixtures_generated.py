"""Deterministic generated-level inputs shared by offline checks."""


def model_object_names(blueprint, labels):
    """Add the current carrier suffix and passage vocabulary to synthetic labels."""
    from backend.app.domain.puzzle_purpose import name_requirements, puzzle_effects

    names = dict(labels)
    for object_id, effect in puzzle_effects(blueprint).items():
        requirements = name_requirements(effect)
        access = requirements["allowed_access_words"][0] if requirements["require_access_word"] else ""
        names[object_id] += access + requirements["allowed_suffixes"][0]
    return names


def make_fixture(room_count=2,difficulty='normal'):
    """Private deterministic QA input. Never used as a production fallback."""
    count=min(6,room_count+{'easy':1,'normal':2,'hard':3}[difficulty]); rooms=[]; puzzles=[]; clues=[]
    for i in range(room_count): rooms.append({'room_id':f'G{i+1}','name':f'房间{i+1}','description':'一间安静的实验室。','background_id':['neutral_lab','neutral_archive','neutral_control'][i],'objects':[]})
    def add(room,obj): obj['slot']=len(rooms[room]['objects']); rooms[room]['objects'].append(obj)
    add(0,{'object_id':'obj_key','name':'钥匙','description':'一把可重复使用的钥匙。','art_id':'key','kind':'item','item_id':'shared_key'})
    # Two shared clues keep each room <=8 objects and require cross-room knowledge.
    clues=[{'clue_id':'fact_source','tokens':['1','2','3','4']},{'clue_id':'fact_order','indices':[3,1,4,2]}]
    add(0,{'object_id':'obj_source','name':'数据纸','description':'记录了批次源序。','art_id':'note','kind':'clue','clue_id':'fact_source'})
    add(0,{'object_id':'obj_order','name':'读取说明','description':'记录了读取位置。','art_id':'note','kind':'clue','clue_id':'fact_order'})
    for j in range(count):
        ri=min(room_count-1,j*room_count//count)
        # Codes exercise two-fact combinations; one item gate across rooms when possible.
        mech='code' if j<2 else ('item' if j==count-1 else ('sequence' if j%2 else 'circuit'))
        if difficulty=='easy' and count==2: mech='code' if j==0 else 'item'
        p={'puzzle_id':f'puzzle_{j}','room_id':rooms[ri]['room_id'],'mechanism':mech,'prerequisite_ids':[f'puzzle_{j-1}'] if j else []}
        if mech=='item': p['required_item_id']='shared_key'
        if mech in {'code','sequence'}: p.update(clue_ids=['fact_source','fact_order'],recipe='index')
        puzzles.append(p)
        add(ri,{'object_id':f'obj_puzzle_{j}','name':f'装置{j+1}','description':'根据资料完成操作。','art_id':'circuit' if mech=='circuit' else 'terminal','kind':'puzzle','puzzle_id':p['puzzle_id']})
    return {'title':'测试实验室','story':'这是离线验证用定义。','rooms':rooms,'clues':clues,'puzzles':puzzles}
