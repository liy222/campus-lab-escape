"""Offline checks of worker lifecycle, storage isolation and safe diagnostics."""
import asyncio
import logging
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import pytest

from .conftest import Actor, CANARY, rid


def test_post_returns_before_generation_and_replay_does_not_dispatch(system):
    app, generator = system
    started, release = threading.Event(), threading.Event()

    class Waiting:
        async def generate(self, **kwargs):
            generator.calls.append(kwargs)
            started.set()
            await asyncio.to_thread(release.wait, 5)
            return {'invalid': True}

    app.state.generation_service = Waiting()
    actor = Actor(app, wait_generations=False).authenticate('async_user')
    body = {'request_id': rid(), 'theme': 'offline', 'room_count': 1, 'difficulty': 'easy'}
    try:
        response = actor.post('/level-generations', body, headers={'X-AI-Api-Key': CANARY})
        assert response.status_code == 202
        assert started.wait(2)
        job_id = response.json()['data']['job']['job_id']
        assert actor.get('/level-generations/'+job_id).json()['data']['job']['status'] == 'generating'
        assert actor.get('/auth/me').status_code == 200
        assert actor.post('/level-generations', body, headers={'X-AI-Api-Key': CANARY}).status_code == 200
        assert len(generator.calls) == 1
    finally:
        release.set()


def test_close_marks_unknown_and_late_completion_cannot_revive_job(system):
    app, _ = system
    started = threading.Event()

    class Cancelled:
        async def generate(self, **kwargs):
            started.set()
            try:
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                # Even a misbehaving adapter that swallows cancellation cannot
                # change a durable terminal status or publish a late level.
                return {'invalid': True}

    app.state.generation_service = Cancelled()
    actor = Actor(app, wait_generations=False).authenticate('stop_user')
    response = actor.post('/level-generations', {'request_id': rid(), 'theme': 'offline', 'room_count': 1, 'difficulty': 'easy'}, headers={'X-AI-Api-Key': CANARY})
    assert started.wait(2)
    job_id = response.json()['data']['job']['job_id']
    before = time.monotonic()
    app.state.generation_worker.close()
    assert time.monotonic() - before < 3
    job = actor.get('/level-generations/'+job_id).json()['data']['job']
    assert job['status'] == 'unknown' and job['error_code'] == 'MODEL_OUTCOME_UNKNOWN'
    assert actor.get('/levels').json()['data']['levels'] == []
    with app.state.v5_database.transaction() as connection:
        assert CANARY not in '\n'.join(connection.iterdump())


def test_internal_traceback_keeps_locations_without_exception_content(actor, system, caplog):
    def explode(*args):
        raise RuntimeError('private-password '+CANARY)
    system[0].state.v5_database.authenticate = explode
    with caplog.at_level(logging.ERROR, logger='backend.app.api.v5'):
        response = actor.get('/auth/me')
    assert response.status_code == 500
    assert 'explode' in caplog.text and 'test_service_boundaries.py' in caplog.text
    assert CANARY not in caplog.text + response.text
    assert 'private-password' not in caplog.text + response.text


def test_v5_startup_does_not_import_classic_rules(tmp_path):
    code = '''
import sys
from backend.app.main import app
assert not any('backend.app.domain.'+name in sys.modules for name in
    ('rules', 'upgrade_rules', 'puzzle_rules', 'mini_rules', 'graybox_rules'))
assert not hasattr(app.state.v5_database.base, 'rules')
'''
    child = subprocess.run([sys.executable, '-B', '-c', code], env={**os.environ,
        'GAMEPLAY_VERSION': 'v5', 'SQLITE_PATH': str(tmp_path/'game-v5.sqlite')},
        capture_output=True, text=True, timeout=15)
    assert child.returncode == 0, child.stderr


def test_launcher_lock_rejects_second_service_without_locking_database(tmp_path):
    from scripts.run_v5 import LaunchLock
    path = tmp_path/'game-v5.sqlite'
    first = LaunchLock(path)
    try:
        with pytest.raises(RuntimeError, match='another V5 launcher'):
            LaunchLock(path)
        assert not path.exists()
    finally:
        first.close()
    # An empty leftover lock file is not a stale PID/lease and needs no cleanup.
    second = LaunchLock(path)
    second.close()


LAUNCHER = Path(__file__).resolve().parents[2] / '启动新版.cmd'


def test_launcher_keeps_windows_line_endings():
    raw = LAUNCHER.read_bytes()
    assert raw.startswith(b'@echo off\r\n')
    assert b'\n' not in raw.replace(b'\r\n', b'')


@pytest.mark.skipif(os.name != 'nt', reason='Windows command interpreter')
@pytest.mark.parametrize('override', [False, True])
def test_windows_launcher_selects_python_in_clean_shell(tmp_path, override):
    root = tmp_path / '本地 试玩!'
    (root / 'scripts').mkdir(parents=True)
    (root / 'scripts/__init__.py').touch()
    (root / 'scripts/run_v5.py').write_text(
        'import sys\nassert sys.argv[1:] == ["--open-browser"]\nprint("launcher reached")\n',
        encoding='utf8')
    (root / 'frontend/dist-v5').mkdir(parents=True)
    (root / 'frontend/dist-v5/index.html').touch()
    (root / LAUNCHER.name).write_bytes(LAUNCHER.read_bytes())
    env = {k: v for k, v in os.environ.items() if k.upper() not in
           {'CAMPUS_PYTHON', 'CONDA_PREFIX', 'VIRTUAL_ENV', 'PYTHONPATH'}}
    if override:
        env['CAMPUS_PYTHON'] = sys.executable
    (root / '.campus-python.local').write_text(
        'missing.exe' if override else sys.executable, encoding='utf8')
    child = subprocess.run(['cmd.exe', '/d', '/c', LAUNCHER.name], cwd=root,
                           input=b'\n', capture_output=True, timeout=20, env=env,
                           creationflags=subprocess.CREATE_NO_WINDOW)
    assert child.returncode == 0 and b'launcher reached' in child.stdout
    assert not child.stderr
