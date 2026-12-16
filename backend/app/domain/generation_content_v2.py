"""Strict model content2: AI names/facts and Host object descriptions.

Only a successfully validated v2 reply becomes a separate Host helper input
for the frozen v1 pure assembler. Invalid v2 never reaches a v1 fallback.
"""
from __future__ import annotations

import copy
from dataclasses import replace

from . import blueprints as v1
from . import structure_variants
from .generated import strict_json
from .narrative_policy import POLICY_REVISION, unsupported_narrative_operations
from .puzzle_purpose import puzzle_effects, name_requirements, validate_puzzle_names, describe_effect
from .generation_observability import NAME_REASONS

CONTENT_VERSION = '2.0.0'
NARRATIVE_GUARD_REVISION = POLICY_REVISION
Blueprint = v1.Blueprint
FAMILIES = v1.FAMILIES

def _guard_narrative(blueprint: Blueprint, content: dict) -> None:
    """Apply the shared operation policy to story/atmosphere; names are literals."""
    names = [content['objects'][obj.object_id]['name'] for obj in blueprint.objects
             if obj.kind in ('item', 'clue')]
    fields = [content['story']] + [content['rooms'][rid]['description'] for rid in blueprint.room_ids]
    if any(unsupported_narrative_operations(text, names) for text in fields):
        raise ValueError('UNSUPPORTED_NARRATIVE_OPERATION')


def _require_v2(blueprint: Blueprint) -> None:
    if not isinstance(blueprint, Blueprint) or blueprint.content_version != CONTENT_VERSION:
        raise ValueError('BLUEPRINT_CONTENT_VERSION')


def select_blueprint(room_count, difficulty, *, seed=None) -> Blueprint:
    """Select one versioned structure; change only the content-contract tag."""
    return replace(structure_variants.select_blueprint(room_count, difficulty, seed=seed),
                   content_version=CONTENT_VERSION)


def content_schema(blueprint: Blueprint) -> dict:
    """Fresh exact v2 schema; room and typed parameter constraints stay intact."""
    _require_v2(blueprint)
    schema = v1.content_schema(blueprint)
    schema['properties']['content_version'] = {'const': CONTENT_VERSION}
    schema['$defs']['object_name'] = {
        'type': 'object', 'properties': {'name': {'type': 'string', 'minLength': 1, 'maxLength': 40}},
        'required': ['name'], 'additionalProperties': False,
    }
    schema['properties']['objects']['properties'] = {
        obj.object_id: {'$ref': '#/$defs/object_name'} for obj in blueprint.objects}
    return schema


def request_manifest(blueprint: Blueprint) -> dict:
    """Retain the factual outline; request names rather than AI object prose."""
    _require_v2(blueprint)
    manifest = v1.request_manifest(blueprint)
    manifest['content_version'] = CONTENT_VERSION
    manifest['structure_catalog_version'] = structure_variants.CATALOG_VERSION
    effects = puzzle_effects(blueprint)
    puzzle_objects = {obj.reference_id: obj.object_id for obj in blueprint.objects if obj.kind == 'puzzle'}
    for row, puzzle in zip(manifest['puzzles'], blueprint.puzzles):
        row['prerequisite_object_slots'] = [puzzle_objects[pid] for pid in puzzle.prerequisite_ids]
        row['effect'] = effects[row['object_slot']]
        row['name_requirements'] = name_requirements(row['effect'])
    manifest['text_rule'] = ('物件槽位只填写name，物件说明由程序按真实角色和规则产生；'
                             'rooms的description只写氛围，不编造操作、完整答案或另一套规则。')
    return manifest


def _describe(blueprint: Blueprint, obj: v1.ObjectSlot, names: dict[str, str]) -> str:
    """Base facts only: no parameters, answers, witness or solver input."""
    if obj.kind == 'item':
        return '可拿入背包并用于对应装置；使用后仍保留在背包中。'
    if obj.kind == 'clue':
        if obj.role == 'code_source':
            return ('这份资料记录用于数字映射的符号源序。按资料展示的先后读取。'
                    if blueprint.family == 'mapping_v1' else
                    '这份资料记录数字源序。按资料展示的先后读取。')
        if obj.role == 'device_source':
            return ('这份资料记录用于设备映射的符号源序。按资料展示的先后读取。'
                    if blueprint.family == 'mapping_v1' else
                    '这份资料记录设备源序。按资料展示的先后读取。')
        descriptions = {
            'reading_positions': '这份资料记录从一开始计数的读取位置。',
            'symbol_mapping': '这份资料记录符号的对应关系。',
            'extra_code_a': '这是一份数字源序资料片段。组合次序在资料齐备后由装置说明。',
            'extra_code_b': '这是一份数字源序资料片段。组合次序在资料齐备后由装置说明。',
            'extra_devices_a': '这是一份设备源序资料片段。组合次序在资料齐备后由装置说明。',
            'extra_devices_b': '这是一份设备源序资料片段。组合次序在资料齐备后由装置说明。',
        }
        if obj.role not in descriptions:
            raise ValueError('BLUEPRINT_DESCRIPTION_ROLE')
        return descriptions[obj.role]
    if obj.kind == 'puzzle':
        selected = [p for p in blueprint.puzzles if p.puzzle_id == obj.reference_id]
        if len(selected) != 1:
            raise ValueError('BLUEPRINT_DESCRIPTION_REFERENCE')
        puzzle = selected[0]
        if puzzle.mechanism == 'item':
            items = [item for item in blueprint.objects
                     if item.kind == 'item' and item.reference_id == puzzle.required_item_id]
            if len(items) != 1:
                raise ValueError('BLUEPRINT_DESCRIPTION_REFERENCE')
            return '这是与背包中的「' + names[items[0].object_id] + '」配合使用的装置。'
        descriptions = {
            'code': '这是根据资料推理结果填写数字的装置。',
            'sequence': '这是填写四个设备操作顺序的装置。',
            'circuit': '这是需要接通入口与出口的线路装置。',
        }
        if puzzle.mechanism not in descriptions:
            raise ValueError('BLUEPRINT_DESCRIPTION_ROLE')
        return descriptions[puzzle.mechanism]
    raise ValueError('BLUEPRINT_DESCRIPTION_ROLE')


def assemble_draft(blueprint: Blueprint, raw_model_content) -> dict:
    """Strict v2 validation precedes declared construction of the original Draft.

    The helper is a new Host representation, not repaired model output. Raw
    reply and accepted values remain untouched; original compile/proof belongs
    to the caller and is never invoked here.
    """
    stage = 'assembly'
    try:
        _require_v2(blueprint)
        stage = 'parse'
        try:
            content = strict_json(raw_model_content)
        except (TypeError, RecursionError) as error:
            raise ValueError('GENERATION_CONTENT_INVALID') from error
        stage = 'schema'
        if not v1._IntegerValidator(content_schema(blueprint)).is_valid(content):
            raise ValueError('GENERATION_CONTENT_INVALID')
        stage = 'narrative'
        _guard_narrative(blueprint, content)
        stage = 'assembly'
        names = {oid: value['name'] for oid, value in content['objects'].items()}
        effects = puzzle_effects(blueprint)
        validate_puzzle_names(blueprint, names, effects)
        stage = 'assembly'
        room_names = {rid: value['name'] for rid, value in content['rooms'].items()}
        helper = copy.deepcopy(content)
        helper['content_version'] = v1.CONTENT_VERSION
        helper['objects'] = {obj.object_id: {'name': names[obj.object_id],
                                           'description': _describe(blueprint, obj, names) + (
                                               describe_effect(effects[obj.object_id], room_names)
                                               if obj.kind == 'puzzle' else '')}
                             for obj in blueprint.objects}
        return v1.assemble_draft(blueprint, helper)
    except (ValueError, TypeError, RecursionError) as error:
        name_reason = getattr(error, 'generation_name_reason', None)
        error.generation_diagnostic = name_reason if isinstance(name_reason, str) and name_reason in NAME_REASONS else stage
        raise
