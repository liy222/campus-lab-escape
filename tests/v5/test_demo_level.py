"""Offline demo API regressions; synthetic accounts and temporary databases only."""
from .conftest import Actor, BASE, CANARY, assert_error, replay, rid


def demo(actor):
    response = actor.post('/levels/demo', {})
    assert response.status_code == 200, response.text
    level = response.json()['data']['level']
    assert level['is_demo'] is True
    assert (level['theme'], level['room_count'], level['difficulty']) == ('雨夜天文社', 3, 'normal')
    return level


def compiled_demo(app, lid):
    # Read only the isolated fixture database, never an existing player store.
    db = app.state.v5_database
    with db.transaction() as connection:
        row = connection.execute('SELECT * FROM generated_levels WHERE level_id=?', (lid,)).fetchone()
    assert row is not None
    return db.load_compiled(row)


def test_demo_requires_login_origin_csrf_and_current_identity(system, actor):
    app, generator = system
    anonymous = Actor(app)
    try:
        assert_error(anonymous.post('/levels/demo'), 401, 'AUTH_REQUIRED')
    finally:
        anonymous.client.close()
    for headers, code in [
        ({'Origin': 'https://evil.invalid'}, 'INVALID_ORIGIN'),
        ({'X-CSRF-Token': ''}, 'CSRF_FAILED'),
        ({'X-CSRF-Token': 'wrong'}, 'CSRF_FAILED'),
        ({'X-Auth-Context': ''}, 'CSRF_FAILED'),
        ({'X-Auth-Context': 'stale-identity'}, 'CSRF_FAILED'),
    ]:
        assert_error(actor.post('/levels/demo', headers=headers), 403, code)
    assert actor.get('/levels').json()['data']['levels'] == []
    assert actor.get('/level-generations').json()['data']['jobs'] == []
    assert generator.calls == []


def test_demo_accepts_only_empty_object_and_rejects_ai_key(system, actor):
    _, generator = system
    headers = {**actor.headers, 'Content-Type': 'application/json'}
    for body in ['null', '[]', '""', '0', '', '{', '{"theme":"雨夜天文社"}',
                 '{"request_id":"synthetic"}', '{"api_key":"synthetic"}',
                 '{"x":1,"x":2}']:
        response = actor.client.post(BASE + '/api/v2/levels/demo', headers=headers, content=body)
        assert_error(response, 422, 'BAD_ARGUMENT')
    for key in [CANARY, '']:
        assert_error(actor.post('/levels/demo', headers={'X-AI-Api-Key': key}), 422)
    assert actor.get('/levels').json()['data']['levels'] == []
    assert actor.get('/level-generations').json()['data']['jobs'] == []
    assert generator.calls == []


def test_simultaneous_first_demo_requests_save_one_level(system, actor, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from backend.app.domain import demo_level

    app, generator = system
    barrier = Barrier(2, timeout=10)
    original = demo_level.compile_demo
    def synchronized_compile():
        compiled = original()
        barrier.wait()  # Both initial lookups missed before either can insert.
        return compiled
    monkeypatch.setattr(demo_level, 'compile_demo', synchronized_compile)
    second_tab = Actor(app)
    second_tab.client.cookies.update(actor.client.cookies)
    second_tab.headers.update(actor.headers)
    second_tab.auth = actor.auth
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            levels = list(pool.map(demo, [actor, second_tab]))
        assert levels[0] == levels[1]
        assert len(actor.get('/levels').json()['data']['levels']) == 1
        assert actor.get('/level-generations').json()['data']['jobs'] == []
        assert generator.calls == []
    finally:
        second_tab.client.close()


def test_demo_is_saved_once_private_and_preserves_progress_after_reopen(system, actor, monkeypatch):
    from backend.app.main import create_v5_app

    app, generator = system
    def forbidden_dispatch(*args, **kwargs):
        raise AssertionError('Demo must not submit generation work')
    monkeypatch.setattr(app.state.generation_worker, 'submit', forbidden_dispatch)
    first = demo(actor)
    lid = first['level_id']
    assert first['sharing']['published'] is False
    assert first == actor.get(f'/levels/{lid}').json()['data']['level']
    state = actor.session('generated', lid)
    state = replay(actor, state, compiled_demo(app, lid), compiled_demo(app, lid).witness[:1])
    save = actor.post(f"/sessions/{state['session_id']}/saves", actor.versioned(state, name='Demo checkpoint'))
    assert save.status_code == 201, save.text
    state = save.json()['data']['visible_state']
    assert demo(actor) == first
    assert actor.session('generated', lid) == state
    assert len(actor.get('/levels').json()['data']['levels']) == 1
    other = Actor(app).authenticate('demo_beta')
    try:
        assert other.get('/levels').json()['data']['levels'] == []
        assert_error(other.get(f'/levels/{lid}'), 404, 'NOT_FOUND')
        assert_error(other.post('/sessions', {'request_id': rid(), 'mode': 'generated', 'level_id': lid}), 404)
        second = demo(other)
        assert second['level_id'] != lid
        assert second['definition_hash'] == first['definition_hash']
        assert other.session('generated', second['level_id'])['clues'] == []
        assert actor.state(state['session_id']) == state
    finally:
        other.client.close()
    reopened = create_v5_app(app.state.v5_database.path, generation_service=generator)
    owner = Actor(reopened)
    try:
        owner.authenticate('qa_alpha', register=False)
        assert demo(owner) == first
        assert owner.session('generated', lid) == state
        slots = owner.get(f"/sessions/{state['session_id']}/saves").json()['data']['slots']
        assert len(slots) == 1 and slots[0]['save_id'] == save.json()['data']['slot']['save_id']
        assert owner.get('/level-generations').json()['data']['jobs'] == []
    finally:
        owner.client.close()
        reopened.state.generation_worker.close()
    assert generator.calls == []


def test_demo_can_be_published_and_completed_without_key_but_generation_still_needs_one(system, actor):
    app, generator = system
    level = demo(actor)
    lid = level['level_id']
    sharing = actor.post(f'/levels/{lid}/sharing', {'published': True, 'revision': 0})
    assert sharing.status_code == 200, sharing.text
    share_id = sharing.json()['data']['sharing']['share_id']
    assert demo(actor)['sharing']['share_id'] == share_id
    challenger = Actor(app).authenticate('demo_challenger')
    try:
        detail = challenger.get(f'/shared-levels/{share_id}')
        assert detail.status_code == 200, detail.text
        assert detail.json()['data']['shared_level']['definition_hash'] == level['definition_hash']
        joined = challenger.post(f'/shared-levels/{share_id}/sessions', {'request_id': rid()})
        assert joined.status_code == 201, joined.text
        won = replay(challenger, joined.json()['data']['visible_state'], compiled_demo(app, lid))
        assert won['status'] == 'won' and won['challenge']['status'] == 'finished'
        board = challenger.get(f'/shared-levels/{share_id}/leaderboard').json()['data']
        assert board['total_players'] == 1 and board['own_entry'] is not None
    finally:
        challenger.client.close()
    assert_error(actor.post('/level-generations', {
        'request_id': rid(), 'theme': '雨夜天文社', 'room_count': 3, 'difficulty': 'normal',
    }), 422, 'AI_KEY_REQUIRED')
    assert actor.get('/level-generations').json()['data']['jobs'] == []
    assert generator.calls == []
