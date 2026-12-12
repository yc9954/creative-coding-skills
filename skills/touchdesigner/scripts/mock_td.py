"""Offline smoke test for the TouchDesigner example builders.

TouchDesigner cannot run here, so this is NOT a TD emulator. It is a strict mock that:
  * provides op(), parent(), absTime, app, project, debug, ParMode and the OP-type tokens;
  * only allows parameter names listed in PARAMS below (each list was copied from the
    operator's page on docs.derivative.ca, see references/sources.md) -> a typo or an
    invented parameter name raises AttributeError;
  * only allows menu values listed in MENUS for the menu parameters the examples set;
  * checks that every expression string set via par.<x>.expr compiles as Python;
  * records creation, wiring and parameter values and prints a summary.
It cannot tell whether the network *looks* right or whether TD accepts a value at runtime.

Usage: python3 mock_td.py <builder.py> [...]
Exit code 1 if any builder raises.
"""
import os
import runpy
import sys
import tempfile
import traceback

# ---- doc-verified parameter names (subset each example needs) -------------------
_T = ['tx', 'ty', 'tz']
PARAMS = {
    'baseCOMP': ['externaltox', 'enableexternaltox', 'enableexternaltoxpulse', 'reloadcustom',
                 'reloadbuiltin', 'savebackup', 'clone', 'enablecloning', 'ext0object', 'ext0name',
                 'ext0promote'],
    'noiseTOP': ['type', 'seed', 'period', 'harmon', 'amp', 'offset', 'mono', 't', *_T,
                 'outputresolution', 'resolutionw', 'resolutionh', 'resmenu'],
    'feedbackTOP': ['top', 'reset', 'resetpulse'],
    'levelTOP': ['brightness1', 'brightness2', 'gamma1', 'gamma2', 'contrast', 'opacity',
                 'invert', 'blacklevel'],
    'transformTOP': ['t', 'tx', 'ty', 'tunit', 'rotate', 's', 'sx', 'sy', 'extend', 'compover'],
    'compositeTOP': ['top', 'operand', 'swaporder', 'outputresolution', 'resolutionw',
                     'resolutionh'],
    'blurTOP': ['size', 'type', 'extend'],
    'nullTOP': [], 'outTOP': [],
    'selectTOP': ['top'],
    'glslTOP': ['glslversion', 'mode', 'pixeldat', 'vertexdat', 'computedat', 'outputresolution',
                'resolutionw', 'resolutionh', 'format', 'numcolorbufs', 'tops',
                'vec0name', 'vec0value', 'vec0valuex', 'vec0valuey', 'vec0valuez', 'vec0valuew'],
    'cornerpinTOP': [f'{pg}p{i}{s}' for pg in ('extract', 'pin') for i in range(1, 5)
                     for s in ('', '1', '2', 'unit')],
    'renderTOP': ['camera', 'geometry', 'lights', 'resolutionw', 'resolutionh', 'outputresolution',
                  'antialias', 'bgcolorr', 'bgcolorg', 'bgcolorb', 'bgcolora'],
    'textDAT': ['file', 'syncfile', 'loadonstart', 'loadonstartpulse', 'write', 'writepulse',
                'language', 'extension', 'edit'],
    'infoDAT': ['op'],
    'executeDAT': ['active', 'executeloc', 'fromop', 'start', 'create', 'exit', 'framestart',
                   'frameend', 'playstatechange', 'devicechange', 'edit'],
    'chopexecuteDAT': ['active', 'executeloc', 'fromop', 'chop', 'channel', 'offtoon', 'whileon',
                       'ontooff', 'whileoff', 'valuechange', 'freq', 'edit'],
    'audiodeviceinCHOP': ['active', 'driver', 'device', 'rate', 'bufferlength', 'inputs'],
    'audiospectrumCHOP': ['mode', 'fftsize', 'frequencylog', 'highfreqboost', 'outputmenu',
                          'outlength', 'timeslice'],
    'analyzeCHOP': ['function', 'allowstart', 'allowend', 'nopeakvalue', 'valleys', 'timeslice'],
    'mathCHOP': ['chanop', 'chopop', 'preoff', 'gain', 'postoff', 'fromrange1', 'fromrange2',
                 'torange1', 'torange2'],
    'lagCHOP': ['lag1', 'lag2', 'overshoot1', 'overshoot2', 'lagunit', 'overshootunit'],
    'renameCHOP': ['renamefrom', 'renameto'],
    'selectCHOP': ['chop', 'channames', 'renamefrom', 'renameto'],
    'patternCHOP': ['wavetype', 'length', 'numcycles', 'fromrange1', 'fromrange2', 'torange1',
                    'torange2', 'amp', 'offset', 'phase', 'channelname'],
    'scriptCHOP': ['callbacks', 'setuppars', 'modoutsidecook', 'timeslice'],
    'nullCHOP': [], 'performCHOP': [],
    'oscinCHOP': ['port', 'netaddress', 'protocol', 'localaddress', 'oscaddressscope', 'queued'],
    'geometryCOMP': ['instancing', 'instancecountmode', 'numinstances', 'instanceop',
                     'instancefirstrow', 'instxord', 'instrord', 'instancetop', 'instanceactive',
                     'instancetx', 'instancety', 'instancetz', 'instancerop', 'instancerx',
                     'instancery', 'instancerz', 'instancesop', 'instancesx', 'instancesy',
                     'instancesz', 'instancepop', 'instancepx', 'instancepy', 'instancepz',
                     'instancecolorop', 'instancer', 'instanceg', 'instanceb', 'instancea',
                     'instancetexs', 'material', *_T],
    'cameraCOMP': [*_T, 'rx', 'ry', 'rz', 'fov', 'projection', 'orthowidth', 'lookat'],
    'lightCOMP': [*_T, 'rx', 'ry', 'rz'],
    'windowCOMP': ['winop', 'title', 'justifyoffsetto', 'ignoretaskbar', 'display', 'justifyh',
                   'justifyv', 'winoffsetx', 'winoffsety', 'single', 'dpiscaling', 'size', 'winw',
                   'winh', 'update', 'borders', 'bordersinsize', 'alwaysontop', 'cursorvisible',
                   'constraincursor', 'interact', 'allowminimize', 'vsyncmode', 'drawwindow',
                   'performance', 'winopen', 'winclose', 'setperform', 'opendialog'],
    'phongMAT': ['diffr', 'diffg', 'diffb', 'emitr', 'emitg', 'emitb', 'ambr', 'ambg', 'ambb',
                 'ambdiff', 'applypointcolor', 'instancetexture'],
    'boxSOP': ['sizex', 'sizey', 'sizez', 't', *_T, 's'],
}
MENUS = {
    ('noiseTOP', 'type'): ['perlin2d', 'perlin3d', 'perlin4d', 'simplex2d', 'simplex3d',
                           'simplex4d', 'randomgpu', 'sparse', 'hermite', 'harmonic', 'random',
                           'alligator'],
    ('*', 'outputresolution'): ['useinput', 'eighth', 'quarter', 'half', '2x', '4x', '8x', 'fit',
                                'limit', 'custom'],
    ('compositeTOP', 'operand'): ['add', 'atop', 'average', 'maximum', 'minimum', 'multiply',
                                  'over', 'screen', 'subtract', 'difference', 'under'],
    ('mathCHOP', 'chanop'): ['off', 'add', 'sub', 'mul', 'div', 'avg', 'min', 'max', 'len'],
    ('mathCHOP', 'chopop'): ['off', 'add', 'sub', 'mul', 'div', 'avg', 'min', 'max', 'len'],
    ('audiospectrumCHOP', 'mode'): ['visual', 'timetoraw', 'rawtotime'],
    ('audiospectrumCHOP', 'outputmenu'): ['matchtofrequency', 'setmanually'],
    ('analyzeCHOP', 'function'): ['average', 'maximum', 'minimum', 'maximumindex',
                                  'minimumindex', 'sum', 'rmspower'],
    ('patternCHOP', 'wavetype'): ['const', 'sin', 'cos', 'tri', 'ramp', 'rampsamples', 'square',
                                  'pulse', 'random', 'randomcycle', 'step', 'rampcyclic'],
    ('glslTOP', 'mode'): ['vertexpixel', 'compute'],
    ('windowCOMP', 'size'): ['automatic', 'fill', 'custom', 'exclusive'],
    ('windowCOMP', 'justifyoffsetto'): ['primarydisplay', 'specifydisplay', 'alldisplays'],
    ('windowCOMP', 'justifyh'): ['left', 'center', 'right', 'mouse'],
    ('windowCOMP', 'justifyv'): ['top', 'center', 'bottom', 'mouse'],
    ('windowCOMP', 'cursorvisible'): ['nocursor', 'cursoronmove', 'alwaysvisible'],
    ('windowCOMP', 'vsyncmode'): ['disabled', 'enabled', 'halfmonitorrate', 'halfdisplayrate'],
    ('cameraCOMP', 'projection'): ['perspective', 'ortho'],
}
FAMILY_IO = {'TOP': (1, 1), 'CHOP': (1, 1), 'SOP': (1, 1), 'DAT': (1, 1), 'MAT': (0, 0),
             'COMP': (1, 1)}
MULTI_INPUT = {'compositeTOP', 'mergeCHOP', 'renderTOP'}

LOG = []


class OpType:
    def __init__(self, name):
        self.name = name
        self.family = next(f for f in ('COMP', 'CHOP', 'TOP', 'SOP', 'DAT', 'MAT') if name.endswith(f))

    def __repr__(self):
        return self.name


class ParMode:
    CONSTANT, EXPRESSION, EXPORT, BIND = 'CONSTANT', 'EXPRESSION', 'EXPORT', 'BIND'


class Par:
    def __init__(self, owner, name):
        self.owner, self.name = owner, name
        self.val, self._expr, self.mode, self.bindExpr = None, None, ParMode.CONSTANT, None

    @property
    def expr(self):
        return self._expr

    @expr.setter
    def expr(self, text):
        compile(text, f'<expr {self.owner.path}:{self.name}>', 'eval')   # must be valid Python
        self._expr, self.mode = text, ParMode.EXPRESSION
        LOG.append(f'  expr  {self.owner.path}.{self.name} = {text!r}')

    def eval(self):
        return self.val

    def pulse(self, *a):
        LOG.append(f'  pulse {self.owner.path}.{self.name}')


class ParCollection:
    def __init__(self, owner):
        object.__setattr__(self, '_owner', owner)
        object.__setattr__(self, '_pars', {})

    def _get(self, name):
        owner = self._owner
        allowed = PARAMS.get(owner.OPType)
        if allowed is None:
            raise AttributeError(f'{owner.OPType}: no verified parameter list in mock_td.PARAMS')
        if name not in allowed and not (owner.OPType.endswith('COMP') and name in ('tx', 'ty', 'tz')):
            raise AttributeError(f'{owner.OPType} has no (doc-verified) parameter {name!r}')
        if name not in self._pars:
            self._pars[name] = Par(owner, name)
        return self._pars[name]

    def __getattr__(self, name):
        return self._get(name)

    def __setattr__(self, name, value):
        p = self._get(name)
        menu = MENUS.get((self._owner.OPType, name)) or MENUS.get(('*', name))
        if menu is not None and value not in menu:
            raise ValueError(f'{self._owner.OPType}.{name}: {value!r} not in verified menu {menu}')
        p.val, p.mode = value, ParMode.CONSTANT
        LOG.append(f'  set   {self._owner.path}.{name} = {value!r}')


class Connector:
    def __init__(self, owner, index, is_input):
        self.owner, self.index, self.isInput, self.isOutput = owner, index, is_input, not is_input
        self.connections = []

    def connect(self, target):
        tgt = target.owner if isinstance(target, Connector) else target
        if self.isInput:
            if tgt.family != self.owner.family and self.owner.family != 'COMP':
                raise TypeError(f'cannot wire {tgt.family} {tgt.path} into {self.owner.family} {self.owner.path}')
            self.connections = [tgt]
            LOG.append(f'  wire  {tgt.path} -> {self.owner.path}[{self.index}]')
        else:
            self.connections.append(tgt)
            LOG.append(f'  wire  {self.owner.path} -> {tgt.path}')

    def disconnect(self):
        self.connections = []


class OP:
    def __init__(self, optype, name, parent_op):
        self.OPType, self.family, self.name = optype.name, optype.family, name
        self._parent = parent_op
        self.path = (parent_op.path.rstrip('/') + '/' + name) if parent_op else '/'
        self.par = ParCollection(self)
        self.nodeX = self.nodeY = 0
        self.viewer = self.display = self.render = False
        self.color, self.comment, self.text = (0.5, 0.5, 0.5), '', ''
        self._children = {}
        n_in, n_out = FAMILY_IO[self.family]
        self.inputConnectors = [Connector(self, i, True) for i in range(n_in + (3 if optype.name in MULTI_INPUT else 0))]
        self.outputConnectors = [Connector(self, i, False) for i in range(n_out)]
        self.isCOMP = self.family == 'COMP'
        self._destroyed = False

    # navigation
    def op(self, path):
        node = self
        for part in [p for p in path.split('/') if p]:
            node = node._children.get(part) if node else None
        return node

    @property
    def children(self):
        return list(self._children.values())

    @property
    def inputs(self):
        return [c.connections[0] for c in self.inputConnectors if c.connections]

    # editing
    def create(self, optype, name=None, initialize=True):
        if not self.isCOMP:
            raise TypeError(f'create() is a COMP method; {self.path} is a {self.family}')
        if not isinstance(optype, OpType):
            raise TypeError(f'create() expects an OP type token like noiseTOP, got {optype!r}')
        name = name or f'{optype.name[:-len(optype.family)]}1'
        if name in self._children:
            raise ValueError(f'{self.path}/{name} already exists')
        o = OP(optype, name, self)
        self._children[name] = o
        LOG.append(f'create {o.path} ({optype.name})')
        return o

    def loadTox(self, filepath, unwired=False, pattern=None, password=None):
        return self.create(OpType('baseCOMP'), os.path.splitext(os.path.basename(filepath))[0])

    def destroy(self):
        if self._parent:
            self._parent._children.pop(self.name, None)
        self._destroyed = True
        LOG.append(f'destroy {self.path}')

    def setInputs(self, ops):
        for i, o in enumerate(ops):
            if o is not None:
                self.inputConnectors[i].connect(o)

    def errors(self, recurse=False):
        return ''

    def warnings(self, recurse=False):
        return ''


class AbsTime:
    frame, seconds = 1, 0.0


class App:
    paletteFolder = tempfile.mkdtemp(prefix='td_palette_')
    build, version, osName = 'mock', 'mock', 'mock'


class Project:
    folder = tempfile.mkdtemp(prefix='td_project_')
    name = 'mock.toe'


_ROOT = []


class _FakeChan:
    def __init__(self, name):
        self.name, self.vals = name, []


class _FakeInputCHOP:
    """Stands in for an Audio Spectrum CHOP: 1 channel, 256 samples of decaying noise."""
    def __init__(self):
        import numpy as np
        rng = np.random.default_rng(1)
        self._a = (rng.random((1, 256)) * np.exp(-np.linspace(0, 4, 256))).astype('float32') * 0.1
        self.numChans, self.numSamples = 1, 256

    def numpyArray(self):
        return self._a


class _FakeScriptOp:
    def __init__(self, inputs):
        self.inputs, self.numSamples, self.chans = inputs, 0, []

    def clear(self):
        self.chans = []

    def appendChan(self, name=None):
        c = _FakeChan(name or f'chan{len(self.chans) + 1}')
        self.chans.append(c)
        return c


def exec_cook_callbacks():
    """Run onCook(scriptOp) of every Text DAT that defines one, with a fake input CHOP."""
    results = []
    stack = list(_ROOT[0].children) if _ROOT else []
    while stack:
        o = stack.pop()
        stack.extend(o.children)
        if o.OPType == 'textDAT' and 'def onCook(' in o.text:
            ns = {}
            exec(compile(o.text, o.path, 'exec'), ns)
            for inputs in ([_FakeInputCHOP()], []):
                sop = _FakeScriptOp(inputs)
                ns['onCook'](sop)
                bad = [c.name for c in sop.chans if len(c.vals) != sop.numSamples]
                if bad:
                    raise AssertionError(f'{o.path}: channels {bad} length != numSamples')
            results.append(f'{o.path}: onCook ok -> {[c.name for c in sop.chans]} x {sop.numSamples}')
    return results


def build_globals():
    root = OP(OpType('baseCOMP'), '', None)
    _ROOT[:] = [root]
    root.path = '/'
    project1 = OP(OpType('containerCOMP'), 'project1', root)
    PARAMS.setdefault('containerCOMP', [])
    root._children['project1'] = project1
    g = {
        'op': lambda path: root.op(path) if path.startswith('/') else project1.op(path),
        'parent': lambda n=1: project1,
        'me': None, 'root': root, 'absTime': AbsTime(), 'app': App(), 'project': Project(),
        'ParMode': ParMode, 'debug': lambda *a: LOG.append('debug ' + ' '.join(map(str, a))),
    }
    for name in list(PARAMS) + ['mergeCHOP', 'containerCOMP']:
        g[name] = OpType(name)
    PARAMS.setdefault('mergeCHOP', [])
    return g


def main(paths):
    status = 0
    for path in paths:
        LOG.clear()
        try:
            runpy.run_path(path, init_globals=build_globals(), run_name='__main__')
            created = sum(1 for line in LOG if line.startswith('create'))
            print(f'OK   {os.path.basename(path)}: {created} ops created, {len(LOG)} actions')
            for line in exec_cook_callbacks():
                print('     ' + line)
            if os.environ.get('VERBOSE'):
                print('\n'.join(LOG))
        except Exception:
            status = 1
            print(f'FAIL {os.path.basename(path)}')
            traceback.print_exc()
    return status


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
