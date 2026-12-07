"""Action and lifecycle-hook entrypoint."""
import argparse
from functools import partial
import json
import os
import sys

from .api import call
from .priority import key
from .state import locked_state, save
from .view import SOURCE, set_view, sync


def run(command, state_dir, api, context=None, event_name=None, event=None):
    with locked_state(state_dir) as (path, state):
        if command == 'clear':
            api('agent.view.clear', {'source': SOURCE})
            state['enabled'] = False
            save(path, state)
            return
        if command == 'startup':
            state['priorities'] = {k: v for k, v in state['priorities'].items()
                                   if not k.startswith('temporary:')}
            save(path, state)
        agents = api('agent.list', {})['agents']
        if command == 'event' and event_name == 'pane.agent_detected':
            pane = event.get('pane_id') or (event.get('data') or {}).get('pane_id')
            agent = next((a for a in agents if a.get('pane_id') == pane), None)
            if agent and isinstance(agent.get('terminal_id'), str):
                state['priorities'].pop('temporary:' + agent['terminal_id'], None)
                save(path, state)
        if command in ('high', 'normal', 'low', 'cycle'):
            pane = (context or {}).get('focused_pane_id')
            if not isinstance(pane, str):
                raise ValueError('No focused pane in invocation context')
            agent = next((a for a in agents if a.get('pane_id') == pane
                          and isinstance(a.get('agent'), str)), None)
            if agent is None:
                raise ValueError('Focused pane is not an agent')
            identity = key(agent)
            if identity is None:
                raise ValueError('Agent has neither a conversation nor terminal identity')
            previous = state['priorities'].get(identity, 'normal')
            value = {'normal': 'high', 'high': 'low'}.get(previous, 'normal') if command == 'cycle' else command
            if value == 'normal':
                state['priorities'].pop(identity, None)
            else:
                state['priorities'][identity] = value
            save(path, state)
            sync(state, agents, api)
            print('{}: {}'.format(pane, value))
        elif command in ('startup', 'event', 'apply'):
            sync(state, agents, api)
            if command == 'apply':
                set_view(api)
                state['enabled'] = True
                save(path, state)
            elif command == 'startup' and state['enabled'] is True:
                set_view(api)
        else:
            raise ValueError('unknown command: ' + command)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Manage Herdr agent priorities')
    parser.add_argument('command', choices=('high', 'normal', 'low', 'cycle', 'apply', 'clear', 'startup', 'event'))
    args = parser.parse_args(argv)
    try:
        state_dir = os.environ['HERDR_PLUGIN_STATE_DIR']
        api = partial(call, os.environ['HERDR_SOCKET_PATH'])
        context = None
        event_name = None
        event = None
        if args.command in ('high', 'normal', 'low', 'cycle'):
            context = json.loads(os.environ['HERDR_PLUGIN_CONTEXT_JSON'])
        elif args.command == 'event':
            event_name = os.environ.get('HERDR_PLUGIN_EVENT')
            if event_name == 'pane.agent_detected':
                event = json.loads(os.environ['HERDR_PLUGIN_EVENT_JSON'])
        run(args.command, state_dir, api, context, event_name, event)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print('Priority: {}'.format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
