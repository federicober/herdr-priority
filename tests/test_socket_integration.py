"""Exercise the plugin against a disposable, in-process Herdr API double."""
import json
import os
import pathlib
import socket
import subprocess
import tempfile
import threading
import sys

def test_socket_integration():
    command = [sys.executable, str(pathlib.Path('src/priority.py').resolve())]
    with tempfile.TemporaryDirectory() as tmp:
        sockpath = os.path.join(tmp, 's')
        server = socket.socket(socket.AF_UNIX)
        server.bind(sockpath)
        server.listen()
        agents = [
            {'pane_id': 'w1:p1', 'terminal_id': 't1', 'agent': 'codex', 'agent_session': {'source': 's', 'agent': 'codex', 'kind': 'id', 'value': 'one'}, 'tokens': {}},
            {'pane_id': 'w1:p2', 'terminal_id': 't2', 'agent': 'codex', 'tokens': {}},
            {'pane_id': 'w1:p3', 'terminal_id': 't3', 'agent': 'codex', 'tokens': {}},
        ]
        requests = []
        def serve():
            while True:
                try:
                    connection, _ = server.accept()
                except OSError:
                    return
                with connection:
                    request = json.loads(connection.makefile('rb').readline())
                    requests.append(request)
                    method, params = request['method'], request['params']
                    result = {'type': 'ok'}
                    if method == 'agent.list': result = {'type': 'agent_list', 'agents': agents}
                    if method == 'pane.report_metadata':
                        next(a for a in agents if a['pane_id'] == params['pane_id'])['tokens'].update(params['tokens'])
                    connection.sendall((json.dumps({'id': request['id'], 'result': result}) + '\n').encode())
        threading.Thread(target=serve, daemon=True).start()
        env = dict(os.environ, HERDR_SOCKET_PATH=sockpath, HERDR_PLUGIN_STATE_DIR=tmp, HERDR_PLUGIN_CONTEXT_JSON=json.dumps({'focused_pane_id': 'w1:p1'}))
        def run(action, **extra):
            return subprocess.run(command + [action], env=dict(env, **extra), capture_output=True, text=True, check=True)
        run('apply')
        assert [a['tokens']['herdr_priority'] for a in agents] == ['10', '10', '10']
        assert [a['tokens']['herdr_priority_label'] for a in agents] == ['NORMAL', 'NORMAL', 'NORMAL']
        agents[2]['tokens'].pop('herdr_priority_label')
        run('event')
        assert agents[2]['tokens'] == {'herdr_priority': '10', 'herdr_priority_label': 'NORMAL'}
        view = next(r for r in requests if r['method'] == 'agent.view.set')
        assert view['params']['sort'] == [
            {'field': {'token': 'herdr_priority'}, 'order': 'asc'},
            {'field': 'attention', 'order': 'desc'},
            {'field': 'state_change_seq', 'order': 'desc'},
            {'field': 'workspace_order', 'order': 'asc'},
            {'field': 'tab_order', 'order': 'asc'},
            {'field': 'pane_order', 'order': 'asc'},
        ]
        run('high')
        run('low', HERDR_PLUGIN_CONTEXT_JSON=json.dumps({'focused_pane_id': 'w1:p2'}))
        assert [a['tokens']['herdr_priority'] for a in agents] == ['00', '20', '10']
        assert [a['tokens']['herdr_priority_label'] for a in agents] == ['HIGH', 'LOW', 'NORMAL']
        run('normal')
        assert agents[0]['tokens'] == {'herdr_priority': '10', 'herdr_priority_label': 'NORMAL'}
        run('high')
        run('event', HERDR_PLUGIN_EVENT='pane.agent_detected', HERDR_PLUGIN_EVENT_JSON=json.dumps({'pane_id':'w1:p2'}))
        assert agents[1]['tokens'] == {'herdr_priority': '10', 'herdr_priority_label': 'NORMAL'}
        agents[0]['tokens'] = {}
        run('startup')
        assert agents[0]['tokens'] == {'herdr_priority': '00', 'herdr_priority_label': 'HIGH'}
        # Concurrent actions must not lose updates to distinct conversations.
        agents[1]['agent_session'] = {'source': 's', 'agent': 'codex', 'kind': 'id', 'value': 'two'}
        agents[2]['agent_session'] = {'source': 's', 'agent': 'codex', 'kind': 'id', 'value': 'three'}
        processes = []
        for pane, action in [('w1:p2', 'high'), ('w1:p3', 'low')]:
            child_env = dict(env, HERDR_PLUGIN_CONTEXT_JSON=json.dumps({'focused_pane_id': pane}))
            processes.append(subprocess.Popen(command + [action], env=child_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        for process in processes:
            out, err = process.communicate(timeout=10)
            assert process.returncode == 0, (out, err)
        with open(os.path.join(tmp, 'priority.json')) as stream:
            saved = json.load(stream)['priorities']
        assert saved['session:["s","codex","id","two"]'] == 'high'
        assert saved['session:["s","codex","id","three"]'] == 'low'
        assert [a['tokens']['herdr_priority_label'] for a in agents] == ['HIGH', 'HIGH', 'LOW']
        run('clear')
        assert requests[-1]['method'] == 'agent.view.clear' and requests[-1]['params']['source'] == 'plugin:herdr.priority'
        failed = subprocess.run(command + ['high'], env=dict(env, HERDR_PLUGIN_CONTEXT_JSON='{}'), capture_output=True)
        assert failed.returncode != 0
        server.close()
    print('socket integration passed')
