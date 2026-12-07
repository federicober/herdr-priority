import json
from pathlib import Path

from priority_plugin.priority import key, values
from priority_plugin.state import locked_state, save
from priority_plugin.view import sync


def test_identity_matches_existing_state_format():
    agent = {'agent_session': {'source': 's', 'agent': 'codex', 'kind': 'id', 'value': 'café'}}
    assert key(agent) == 'session:["s","codex","id","café"]'
    assert key({'terminal_id': 't'}) == 'temporary:t'
    assert key({'agent_session': {'source': 's'}}) is None


def test_ranks_and_labels():
    assert [values(p) for p in ('high', 'normal', 'low')] == [
        ('00', 'HIGH'), ('10', 'NORMAL'), ('20', 'LOW')]


def test_repairs_missing_label_even_if_rank_matches():
    calls = []
    sync({'priorities': {}}, [{'pane_id': 'p', 'tokens': {'herdr_priority': '10'}}],
         lambda method, params: calls.append((method, params)))
    assert calls[0][1]['tokens'] == {'herdr_priority': '10', 'herdr_priority_label': 'NORMAL'}


def test_state_round_trip(tmp_path):
    with locked_state(tmp_path) as (path, state):
        state['priorities']['session:abc'] = 'high'
        save(path, state)
    with locked_state(tmp_path) as (_, state):
        assert state['priorities'] == {'session:abc': 'high'}
    assert json.loads((Path(tmp_path) / 'priority.json').read_text())['enabled'] is False


def test_entrypoint_parses_environment(monkeypatch, tmp_path):
    from priority_plugin import main

    received = []
    monkeypatch.setenv('HERDR_PLUGIN_STATE_DIR', str(tmp_path))
    monkeypatch.setenv('HERDR_SOCKET_PATH', '/tmp/herdr.sock')
    monkeypatch.setenv('HERDR_PLUGIN_CONTEXT_JSON', '{"focused_pane_id":"w1:p1"}')
    monkeypatch.setattr(main, 'run', lambda *args: received.append(args))
    assert main.main(['high']) == 0
    command, directory, api, context, event_name, event = received[0]
    assert (command, directory, context, event_name, event) == (
        'high', str(tmp_path), {'focused_pane_id': 'w1:p1'}, None, None)
    assert api.args == ('/tmp/herdr.sock',)
