"""Shared operation checks and circuit solving on an existing linear level."""
import itertools

import pytest

from backend.app.domain import circuit, generation_content_v2 as content
from backend.app.domain.generated import compile_level, explore_playability_paths
from backend.app.domain.narrative_policy import unsupported_narrative_operations
from tests.v5.test_blueprint_generation import synthetic_model_content


@pytest.mark.parametrize('text,expected', [
    ('归还材料', ('return_item',)), ('请丢弃钥匙。', ('drop_item',)),
    ('请合成道具。', ('combine_items',)), ('无需归还材料。', ()),
    ('器材已经归位。', ()), ('新提示“所有材料必须归还”已失效。', ()),
    ('提示“请归还钥匙”已取消，但现在必须归还资料。', ('return_item',)),
    ('提示“请归还钥匙”并未作废。', ('return_item',)),
    ('请把甲[乙]+归还。', ('return_item',)),
])
def test_shared_narrative_operation_policy(text, expected):
    assert unsupported_narrative_operations(text, ['甲[乙]+']) == expected


def test_circuit_witness_valid_and_proofs_do_not_enumerate_products(monkeypatch):
    assert circuit.connected(circuit.PROVEN_ROTATIONS)
    monkeypatch.setattr(itertools, 'product', lambda *a, **k: pytest.fail('repeated circuit enumeration'))
    bp = content.select_blueprint(2, 'normal', seed=0)
    compiled = compile_level(content.assemble_draft(bp, synthetic_model_content(bp)), 2, 'normal')
    assert explore_playability_paths(compiled, trials=2)['passed']
