"""Identity and display values for agent priorities."""
import json


def key(agent):
    session = agent.get('agent_session')
    if isinstance(session, dict):
        fields = [session.get(name) for name in ('source', 'agent', 'kind', 'value')]
        if all(isinstance(value, str) and value for value in fields):
            return 'session:' + json.dumps(fields, ensure_ascii=False, separators=(',', ':'))
    terminal = agent.get('terminal_id')
    if isinstance(terminal, str) and terminal:
        return 'temporary:' + terminal
    return None


def values(priority):
    return {'high': ('00', 'HIGH'), 'low': ('20', 'LOW')}.get(priority, ('10', 'NORMAL'))
