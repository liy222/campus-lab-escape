"""Private route planner consumed in memory by the QA browser harness only."""
import json
from backend.app.domain.generated import compile_level
from tests.v5.fixtures_generated import make_fixture
draft=make_fixture(3,'hard')
compiled=compile_level(draft,3,'hard')
print(json.dumps({'draft':draft,'witness':compiled.witness},ensure_ascii=False))
