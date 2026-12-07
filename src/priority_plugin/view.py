"""Synchronize priority tokens and configure the Agents view."""
from .priority import key, values

SOURCE = 'plugin:herdr.priority'
TOKEN = 'herdr_priority'
LABEL_TOKEN = 'herdr_priority_label'


def sync(state, agents, call):
    for agent in agents:
        priority = state['priorities'].get(key(agent), 'normal')
        rank, label = values(priority)
        tokens = agent.get('tokens') or {}
        if tokens.get(TOKEN) == rank and tokens.get(LABEL_TOKEN) == label:
            continue
        call('pane.report_metadata', {
            'pane_id': agent['pane_id'], 'source': SOURCE,
            'tokens': {TOKEN: rank, LABEL_TOKEN: label},
        })


def set_view(call):
    call('agent.view.set', {'source': SOURCE, 'label': 'Priority', 'sort': [
        {'field': {'token': TOKEN}, 'order': 'asc'},
        {'field': 'attention', 'order': 'desc'},
        {'field': 'state_change_seq', 'order': 'desc'},
        *({'field': field, 'order': 'asc'} for field in
          ('workspace_order', 'tab_order', 'pane_order')),
    ]})
