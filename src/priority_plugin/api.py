"""Herdr's newline-delimited local socket API."""
import json
import socket


def call(socket_path, method, params):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(10)
        connection.connect(socket_path)
        request = {'id': 'priority', 'method': method, 'params': params}
        connection.sendall((json.dumps(request) + '\n').encode())
        with connection.makefile('rb') as stream:
            response = json.loads(stream.readline())
    if 'error' in response:
        raise RuntimeError('{}: {}'.format(method, response['error']))
    if 'result' not in response:
        raise RuntimeError('missing result')
    return response['result']
