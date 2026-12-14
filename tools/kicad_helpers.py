"""Small helpers for authoring this project's editable KiCad schematic."""

from pathlib import Path
import json
import math
import re
import uuid

ROOT = Path(__file__).resolve().parents[1]
LIB = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols')
NAME = 'UnibusReceiverDriver'
NAMESPACE = uuid.UUID('18be59c3-3394-4758-927e-2bda0a6c0d84')


def uid(key):
    return str(uuid.uuid5(NAMESPACE, key))


def q(value):
    return json.dumps(str(value), ensure_ascii=False)


def n(value):
    return f'{value:.4f}'.rstrip('0').rstrip('.') if value else '0'


def parse(text):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    stack = []
    root = None
    for token in tokens:
        if token == '(':
            node = []
            if stack:
                stack[-1].append(node)
            else:
                root = node
            stack.append(node)
        elif token == ')':
            stack.pop()
        else:
            stack[-1].append(token)
    assert not stack
    return root


def dump(node, level=0):
    if not isinstance(node, list):
        return node
    compact = '(' + ' '.join(dump(part, level + 1) for part in node) + ')'
    if '\n' not in compact and len(compact) < 105:
        return compact
    head = []
    body = []
    for part in node:
        if not isinstance(part, list) and not body:
            head.append(part)
        else:
            body.append('  ' * (level + 1) + dump(part, level + 1))
    return '(' + ' '.join(head) + '\n' + '\n'.join(body) + '\n' + '  ' * level + ')'


def extract(text, symbol_name):
    start = text.index('\n\t(symbol ' + q(symbol_name)) + 2
    depth = 0
    quoted = escaped = False
    for i in range(start, len(text)):
        char = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth == 0:
                return parse(text[start:i + 1])
    raise ValueError(symbol_name)


def load_symbol(library, symbol_name):
    text = (LIB / f'{library}.kicad_sym').read_text()
    node = extract(text, symbol_name)
    extends = next((child for child in node[2:] if child[0] == 'extends'), None)
    if extends:
        parent_name = json.loads(extends[1])
        parent = load_symbol(library, parent_name)
        overrides = {
            (child[0], child[1] if child[0] == 'property' else '')
            for child in node[2:] if child[0] != 'extends'
        }
        inherited = []
        for child in parent[2:]:
            if child[0] == 'symbol':
                child[1] = q(json.loads(child[1]).replace(parent_name + '_', symbol_name + '_', 1))
                inherited.append(child)
            elif (child[0], child[1] if child[0] == 'property' else '') not in overrides:
                inherited.append(child)
        node = node[:2] + inherited + [child for child in node[2:] if child[0] != 'extends']
    return node


def effects(size=1.27, justify='', hide=False, bold=False):
    return f'(effects (font (size {n(size)} {n(size)})' + (' (bold yes)' if bold else '') + ')' + (f' (justify {justify})' if justify else '') + (' (hide yes)' if hide else '') + ')'


def prop(key, value, x=0, y=0, angle=0, hide=False, justify='', size=1.27):
    return f'(property {q(key)} {q(value)} (at {n(x)} {n(y)} {angle}) {effects(size, justify, hide)})'


def poly(points, width=0.254, fill='none'):
    pts = ' '.join(f'(xy {n(x)} {n(y)})' for x, y in points)
    return f'(polyline (pts {pts}) (stroke (width {n(width)}) (type default)) (fill (type {fill})))'


def pin(number, name, x, y, angle, kind='input', length=2.54):
    return f'(pin {kind} line (at {n(x)} {n(y)} {angle}) (length {n(length)}) (name {q(name)} {effects()}) (number {q(number)} {effects()}))'
