"""Finite shared narrative operation policy for generation and calibration."""
from __future__ import annotations
import re
import unicodedata

POLICY_REVISION = '2'
MATERIAL_TERMS = ('材料', '物品', '道具', '钥匙', '资料', '记录卡', '器材', '标本', '样本', '文件', '卡片')
OPERATION_VERBS = {
    'return_item': re.compile(r'归位|归还|交回|交还|放回|挂回|返还'),
    'drop_item': re.compile(r'丢弃|扔掉|销毁'),
    'combine_items': re.compile(r'合成|合并道具|组装道具'),
}
_DIRECTIVE = re.compile(r'必须|务必|请|须|需|要求|一律|都要|(?:你|玩家)要')
_NEGATION_TAIL = re.compile(
    r'(?:无需|无须|不必|不用|不需要|不要求|不要|禁止|不得)'
    r'(?:再|先|立即|把|将|让|使|所有|全部|这些|其他|任何|的|你|玩家|都|也){0,8}$')
_NEGATION_BRIDGE = re.compile(r'(?:都|也|再|先|立即|重新|必须|要|须|被|的){0,6}')
def _mask_invalidated_quotes(text: str) -> str:
    # Quotation scope and explicit cancellation are structural, independent of
    # a particular old notice, year, object name, or quoted wording.
    quotes = re.compile(r'“[^“”]*”|「[^「」]*」|『[^『』]*』|"[^"\n]*"')
    def mask(match):
        suffix = text[match.end():]
        boundary = re.search(r'[。！？!?;；]', suffix)
        tail = suffix[:boundary.start()] if boundary else suffix
        cancellation = re.search(r'作废|失效|取消|不再适用', tail)
        if cancellation and not re.search(r'但|不过|然而|必须|务必|未|不|没有', tail[:cancellation.start()]):
            return ' ' * len(match.group())
        return match.group()
    return quotes.sub(mask, text)


def _has_instruction(text: str, material_pattern: re.Pattern, actions: re.Pattern) -> bool:
    """Recognize a finite short-clause subset, not general narrative semantics."""
    compared = re.sub(r'\s+', '', unicodedata.normalize('NFKC', text))
    # Mask only explicitly cancelled quotations, never later demands.
    compared = _mask_invalidated_quotes(compared)
    for clause in re.split(r'[。！？!?;；\r\n,，]|但是|但|不过|然而', compared):
        materials = list(material_pattern.finditer(clause))
        previous_action_end = 0
        for action in actions.finditer(clause):
            if any(material.start() <= action.start() and action.end() <= material.end()
                   for material in materials):
                continue
            local_start = previous_action_end
            previous_action_end = action.end()
            prefix = clause[local_start:action.start()]
            directive = _DIRECTIVE.search(prefix)
            history = re.search(r'去年|往年|以前|当年|过去|曾经', prefix)
            current = re.search(r'现在|如今|目前', prefix)
            if (history and (not directive or history.start() < directive.start())
                    and not (current and current.start() > history.start())):
                continue
            for material in materials:
                if material.start() < local_start or material.start() <= action.start() < material.end():
                    continue
                start = min(material.start(), action.start())
                end = max(material.end(), action.end())
                if end - start > 80:
                    continue
                if _NEGATION_TAIL.search(prefix):
                    continue
                if (material.end() <= action.start()
                        and _NEGATION_TAIL.search(clause[local_start:material.start()])
                        and _NEGATION_BRIDGE.fullmatch(clause[material.end():action.start()])):
                    continue
                before = clause[max(local_start, start - 24):action.start()]
                after = clause[action.end():action.end() + 24]
                if (not prefix or _DIRECTIVE.search(before)
                        or re.search(r'(?:离开|离楼|出门|出去)前', before)
                        or re.search(r'后?才能(?:离开|离楼|出门|出去)', after)):
                    return True
    return False


def unsupported_narrative_operations(text: str, material_names=()) -> tuple[str, ...]:
    """Return finite unsupported imperative operation IDs, without rewriting prose.

    Shared by new-generation admission and semantic audit. This is a bounded
    lexical policy, not a language model or a claim of full semantic parsing.
    Literal object names, negation, historical context and cancelled quotations
    are handled once for all consumers; authoritative gameplay stays in Host.
    """
    targets = set(MATERIAL_TERMS) | {'档案袋'}
    generic = re.compile('|'.join(re.escape(name) for name in targets))
    for name in material_names:
        literal = re.sub(r'\s+', '', unicodedata.normalize('NFKC', name))
        if literal and not any(_has_instruction(literal, generic, verbs) for verbs in OPERATION_VERBS.values()):
            targets.add(literal)
    materials = re.compile('|'.join(re.escape(name) for name in sorted(targets, key=lambda x: (-len(x), x))))
    return tuple(operation for operation, verbs in OPERATION_VERBS.items()
                 if _has_instruction(text, materials, verbs))
