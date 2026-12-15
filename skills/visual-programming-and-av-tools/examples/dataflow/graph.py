"""A small push-based dataflow graph in the style of eternal (github.com/kousun12/eternal, MIT):
nodes declare input / output / state ports, edges join one node's output port to another's input
port, and when an input changes the node recomputes and pushes only the outputs whose value changed.
Graphs save to and load from JSON (name, description, nodes with id/type/title/x/y/state, edges).
Our own code: the class names follow eternal's ideas (NodeBase, Graph), none of its code is used.
"""
import json

REGISTRY = {}


def register(cls):
    REGISTRY[cls.__name__] = cls
    return cls


class NodeBase:
    inputs = {}      # port -> default value
    outputs = ()     # port names
    state = {}       # saved parameters (serialised), port -> default
    sink = False     # sinks keep the last values for the caller

    def __init__(self, node_id, title=None, **state):
        unknown = set(state) - set(self.state)
        if unknown:
            raise ValueError(f'{type(self).__name__}: unknown state {sorted(unknown)}')
        self.id, self.title = node_id, title or type(self).__name__
        self.st = {**self.state, **state}
        self.props = dict(self.inputs)          # current input values
        self.cache = {}                         # last pushed output values
        self.graph = None
        self.calls = 0

    def process(self, changed):
        """Return {output_port: value} for this node, given the names of inputs that changed."""
        raise NotImplementedError

    def set_state(self, **kw):                  # a parameter edit in the UI
        self.st.update(kw)
        self.graph.push(self, set(kw), force=False)


class Graph:
    def __init__(self, name='untitled', description=''):
        self.name, self.description = name, description
        self.nodes, self.pos, self.edges = {}, {}, []

    def add(self, node, x=0, y=0):
        if node.id in self.nodes:
            raise ValueError(f'duplicate node id {node.id}')
        node.graph = self
        self.nodes[node.id], self.pos[node.id] = node, (x, y)
        return node

    def _reaches(self, a, b):                   # is there a path a -> ... -> b ?
        todo, seen = [a], set()
        while todo:
            n = todo.pop()
            if n == b:
                return True
            if n not in seen:
                seen.add(n)
                todo += [e[2] for e in self.edges if e[0] == n]
        return False

    def connect(self, src, out, dst, inp):
        s, d = self.nodes[src], self.nodes[dst]
        if out not in s.outputs:
            raise ValueError(f'{src} has no output {out!r}')
        if inp not in d.inputs:
            raise ValueError(f'{dst} has no input {inp!r}')
        if any(e[2:] == (dst, inp) for e in self.edges):
            raise ValueError(f'{dst}.{inp} already has an incoming edge')
        if self._reaches(dst, src):
            # eternal itself does not stop cycles; here we refuse them so a push always ends
            raise ValueError(f'edge {src}.{out} -> {dst}.{inp} would make a cycle')
        self.edges.append((src, out, dst, inp))
        if out in s.cache:                      # a new edge pulls the current value at once
            self.receive(d, {inp: s.cache[out]})

    def receive(self, node, change):
        changed = {k for k, v in change.items() if node.props.get(k, object()) != v}
        node.props.update(change)
        if changed:
            self.push(node, changed)

    def push(self, node, changed, force=False):
        node.calls += 1
        result = node.process(changed) or {}
        diff = {k: v for k, v in result.items() if force or node.cache.get(k, object()) != v}
        node.cache.update(result)
        for k, v in diff.items():
            for e in self.edges:
                if e[0] == node.id and e[1] == k:
                    self.receive(self.nodes[e[2]], {e[3]: v})

    def order(self):
        """Nodes in topological order (Kahn); the graph is acyclic because connect() refuses cycles."""
        indeg = {n: 0 for n in self.nodes}
        for e in self.edges:
            indeg[e[2]] += 1
        todo, out = [n for n in self.nodes if indeg[n] == 0], []
        while todo:
            n = todo.pop(0)
            out.append(n)
            for e in self.edges:
                if e[0] == n:
                    indeg[e[2]] -= 1
                    if indeg[e[2]] == 0:
                        todo.append(e[2])
        return out

    def start(self):
        """First evaluation: in topological order each node pulls its inputs from upstream caches and
        computes once, without pushing, so no node runs before its inputs hold real values."""
        for nid in self.order():
            node = self.nodes[nid]
            pulled = {e[3]: self.nodes[e[0]].cache[e[1]] for e in self.edges
                      if e[2] == nid and e[1] in self.nodes[e[0]].cache}
            changed = {k for k, v in pulled.items() if node.props.get(k, object()) != v}
            node.props.update(pulled)
            node.calls += 1
            node.cache.update(node.process(changed) or {})

    def to_json(self):
        return {'name': self.name, 'description': self.description,
                'nodes': [{'id': n.id, 'type': type(n).__name__, 'title': n.title,
                           'x': self.pos[n.id][0], 'y': self.pos[n.id][1], 'state': n.st}
                          for n in self.nodes.values()],
                'edges': [{'from': a, 'out': b, 'to': c, 'in': d} for a, b, c, d in self.edges]}

    @classmethod
    def from_json(cls, data):
        g = cls(data.get('name', 'untitled'), data.get('description', ''))
        for n in data['nodes']:
            if n['type'] not in REGISTRY:
                raise ValueError(f"unknown node type {n['type']!r}")
            g.add(REGISTRY[n['type']](n['id'], n.get('title'), **n.get('state', {})), n.get('x', 0), n.get('y', 0))
        for e in data['edges']:
            g.connect(e['from'], e['out'], e['to'], e['in'])
        return g

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls.from_json(json.load(f))
