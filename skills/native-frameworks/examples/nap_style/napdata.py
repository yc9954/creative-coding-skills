#!/usr/bin/env python3
"""NAP-style data-driven app model in Python: a JSON resource file ({"Objects": [...]} with Type and mID),
a resource manager that resolves pointers, initializes dependencies first and hot-reloads with rollback, and a
scene that spawns entity instances with component instances. Written from the NAP Framework manual (Resource
Management, Scene Management, FAQ) and the ResourceManager class reference. Our own code; NAP itself is MPL-2.0
C++ and nothing is copied. Use it to design or check a NAP data file's structure before writing the C++.

Documented rules followed:
- every object has Type and mID; a pointer is written as the target's mID, an array of pointers as a list;
  embedded objects are nested (the id can be omitted and one is generated) and still live in the manager;
  compounds (structs) are nested dicts; duplicate ids, unknown types and missing required properties fail;
- pointed-to objects are initialized first; cyclic dependencies are not supported;
- on a reload, objects stay in their original state until initialization succeeds; if init() fails the whole
  load is cancelled and the system returns to its state before the load; ObjectPtrs are swapped to the
  updated instances; devices get start() when created and stop()/start() when changed or removed, stopped
  before they are destroyed;
- entities hold Components and Children; a scene lists entities and may list the same one twice with
  different instance properties (overrides on top of the shared defaults); a component may declare components
  it depends on, which are initialized first (missing -> init fails); ComponentPtr "./Name" resolves to the
  sibling component of the same entity instance, per instance;
- update: parents before children, components in declaration order, children in declaration order.
Our reading where the pages are silent: change detection compares an object's properties; objects that point
(directly or through others) at a changed object are rebuilt too; destroy order is the reverse of init order.

Usage:
  python3 napdata.py --selftest [--out nap.png]
"""
import argparse
import copy
import math
import sys


class LoadError(Exception):
    pass


# ---- RTTI-ish registry -----------------------------------------------------------------------------------
TYPES = {}


def rtti(type_name, **props):
    """props: name -> (kind, required, default); kind in value | ptr | ptrs | embed | compound | compptr."""
    def deco(cls):
        cls.TYPE, cls.PROPS = type_name, props
        TYPES[type_name] = cls
        return cls
    return deco


class ObjectPtr:
    """A link the manager can retarget when the object it points at is replaced (hot reload)."""
    def __init__(self, target):
        self.target = target

    def __getattr__(self, k):
        if k == 'target':
            raise AttributeError(k)
        return getattr(self.target, k)


class Resource:
    log = None                                           # shared event log, set by the manager

    def __init__(self):
        self.mID = None

    def init(self):
        return True, ''

    def destroy(self):
        pass


# ---- the manager -----------------------------------------------------------------------------------------
class ResourceManager:
    def __init__(self):
        self.objects, self.raw, self.ptrs, self.log = {}, {}, [], []
        self._gen = 0
        Resource.log = self.log

    # flatten: pull embedded objects out into their own entries (generated ids where missing)
    def _flatten(self, doc):
        flat, order = {}, []

        def add(entry):
            if 'Type' not in entry:
                raise LoadError('object without Type')
            if entry['Type'] not in TYPES:
                raise LoadError(f"unknown type {entry['Type']}")
            entry = dict(entry)
            if 'mID' not in entry:
                self._gen += 1
                entry['mID'] = f"{entry['Type'].split('::')[-1]}_{self._gen}"
            if entry['mID'] in flat:
                raise LoadError(f"duplicate object ID {entry['mID']}")
            cls = TYPES[entry['Type']]
            for name, (kind, req, default) in cls.PROPS.items():
                if name not in entry:
                    if req:
                        raise LoadError(f"{entry['mID']}: required property {name} is not set")
                    continue
                v = entry[name]
                if kind in ('embed', 'ptr') and isinstance(v, dict):
                    entry[name] = add(v)
                elif kind in ('embeds', 'ptrs'):
                    entry[name] = [add(x) if isinstance(x, dict) else x for x in v]
            flat[entry['mID']] = entry
            order.append(entry['mID'])
            return entry['mID']

        for e in doc.get('Objects', []):
            add(e)
        return flat, order

    def _deps(self, entry):
        cls, out = TYPES[entry['Type']], []
        for name, (kind, _, _) in cls.PROPS.items():
            if name in entry and kind in ('ptr', 'embed'):
                out.append(entry[name])
            elif name in entry and kind in ('ptrs', 'embeds'):
                out.extend(entry[name])
        return out

    def _init_order(self, flat):
        order, state = [], {}

        def visit(i, path):
            if state.get(i) == 2:
                return
            if state.get(i) == 1:
                raise LoadError('cyclic dependency: ' + ' -> '.join(path + [i]))
            if i not in flat:
                raise LoadError(f"unresolved pointer to {i} (from {path[-1] if path else '?'})")
            state[i] = 1
            for d in self._deps(flat[i]):
                visit(d, path + [i])
            state[i] = 2
            order.append(i)

        for i in flat:
            visit(i, [])
        return order

    def _build(self, entry, lookup):
        cls = TYPES[entry['Type']]
        obj = cls()
        obj.mID = entry['mID']
        for name, (kind, req, default) in cls.PROPS.items():
            v = entry.get(name, copy.deepcopy(default))
            if kind in ('ptr', 'embed') and v is not None:
                p = ObjectPtr(lookup(v))
                self.ptrs.append((p, v))
                v = p
            elif kind in ('ptrs', 'embeds'):
                ps = []
                for x in v or []:
                    p = ObjectPtr(lookup(x))
                    self.ptrs.append((p, x))
                    ps.append(p)
                v = ps
            setattr(obj, name, copy.deepcopy(v) if kind in ('value', 'compound', 'compptr') else v)
        return obj

    def load(self, doc):
        """Load or hot-reload. Returns (ok, error). On failure nothing changes."""
        try:
            flat, _ = self._flatten(doc)
            order = self._init_order(flat)
        except LoadError as e:
            return False, str(e)
        changed = {i for i in flat if self.raw.get(i) != flat[i]}
        # our reading: anything that depends on a changed object is rebuilt too
        grew = True
        while grew:
            grew = False
            for i in flat:
                if i not in changed and any(d in changed for d in self._deps(flat[i])):
                    changed.add(i); grew = True
        removed = [i for i in self.objects if i not in flat]
        new = {}

        def lookup(i):
            return new[i] if i in new else self.objects[i]

        for i in order:                                  # build + init dependencies first, off to the side
            if i not in changed:
                continue
            obj = self._build(flat[i], lookup)
            ok, err = obj.init()
            if not ok:
                for o in reversed(list(new.values())):  # cancel: the old objects stay untouched
                    o.destroy()
                return False, f'{i}: init failed: {err}'
            new[i] = obj
        # commit: stop/destroy replaced and removed objects (reverse init order), swap pointers, start devices
        old_order = [i for i in reversed(self._order) if i in self.objects] if self.objects else []
        for i in old_order:
            if i in new or i in removed:
                self.objects[i].destroy()
        for i in removed:
            del self.objects[i]
        self.objects.update(new)
        for p, tid in self.ptrs:
            if tid in self.objects:
                p.target = self.objects[tid]
        for i in order:
            if i in new and hasattr(new[i], 'start'):
                new[i].start()
        self.raw, self._order = flat, order
        return True, ''

    _order = []

    def find(self, mid):
        o = self.objects.get(mid)
        if o is None:
            return None
        p = ObjectPtr(o)
        self.ptrs.append((p, mid))
        return p


# ---- demo resource types ---------------------------------------------------------------------------------
@rtti('demo::Shader', Source=('value', True, None))
class Shader(Resource):
    def init(self):
        Resource.log.append(('init', self.mID))
        return (True, '') if self.Source else (False, 'empty source')


@rtti('demo::Material', Shader=('ptr', True, None), Color=('compound', False, {'r': 1, 'g': 1, 'b': 1}))
class Material(Resource):
    def init(self):
        Resource.log.append(('init', self.mID))
        return True, ''


@rtti('demo::OscDevice', Port=('value', True, None))
class OscDevice(Resource):
    def init(self):
        Resource.log.append(('init', self.mID))
        return (True, '') if self.Port > 0 else (False, f'bad port {self.Port}')

    def start(self):
        Resource.log.append(('start', self.mID))

    def destroy(self):
        Resource.log.append(('stop', self.mID))


# ---- entities, components, scene ---------------------------------------------------------------------------
class Component(Resource):
    DEPENDS = ()
    INSTANCE = None


class ComponentInstance:
    def __init__(self, entity, resource, overrides):
        self.entity, self.resource = entity, resource
        kinds = type(resource).PROPS
        props = {k: getattr(resource, k) if kinds[k][0] in ('ptr', 'ptrs', 'embed', 'embeds')
                 else copy.deepcopy(getattr(resource, k)) for k in kinds}
        props.update(overrides)                          # instance properties on top of shared defaults
        self.p = props

    def init(self):
        return True, ''

    def update(self, t, log):
        log.append((self.entity.path, self.resource.mID))


@rtti('nap::TransformComponent', Translate=('compound', False, [0.0, 0.0]), Scale=('value', False, 1.0))
class TransformComponent(Component):
    pass


class TransformInstance(ComponentInstance):
    def init(self):
        self.local = list(self.p['Translate'])          # other components write the local translate
        return True, ''


TransformComponent.INSTANCE = TransformInstance


@rtti('demo::OrbitComponent', Radius=('value', False, 0.2), Speed=('value', False, 1.0), Phase=('value', False, 0.0))
class OrbitComponent(Component):
    DEPENDS = ('nap::TransformComponent',)


class OrbitInstance(ComponentInstance):
    def init(self):
        self.xf = self.entity.find(TransformComponent)
        if not self.xf:
            return False, 'needs a TransformComponent'
        self.base = list(self.xf.local)                  # works only because the transform is initialized first
        return True, ''

    def update(self, t, log):
        super().update(t, log)
        a = self.p['Phase'] + t * self.p['Speed']
        base = self.base
        self.xf.local = [base[0] + self.p['Radius'] * math.cos(a), base[1] + self.p['Radius'] * math.sin(a)]


OrbitComponent.INSTANCE = OrbitInstance


@rtti('demo::RenderCircleComponent', Material=('ptr', True, None), Transform=('compptr', True, None),
      Radius=('value', False, 0.05))
class RenderCircleComponent(Component):
    pass


class RenderCircleInstance(ComponentInstance):
    def init(self):
        path = self.p['Transform']
        if not path.startswith('./'):
            return False, f'only ./ paths are modelled ({path})'
        self.xf = self.entity.by_id(path[2:])
        return (True, '') if self.xf else (False, f'unresolved component path {path}')


RenderCircleComponent.INSTANCE = RenderCircleInstance


@rtti('nap::Entity', Components=('embeds', False, []), Children=('ptrs', False, []))
class Entity(Resource):
    pass


@rtti('nap::Scene', Entities=('compound', True, None))
class Scene(Resource):
    pass


class EntityInstance:
    def __init__(self, res, path, parent, overrides, log):
        self.res, self.path, self.parent = res, path, parent
        self.components, self.children = [], []
        for c in res.Components:
            cres = c.target
            self.components.append(type(cres).INSTANCE(self, cres, overrides.get(cres.mID, {})))
        # dependencies first, otherwise declaration order (documented: dependencies initialized first)
        done = set()

        def init_c(ci):
            if id(ci) in done:
                return
            for dep in type(ci.resource).DEPENDS:
                for other in self.components:
                    if type(other.resource).TYPE == dep:
                        init_c(other)
            ok, err = ci.init()
            if not ok:
                raise LoadError(f'{path}/{ci.resource.mID}: {err}')
            log.append(('init', path, ci.resource.mID))
            done.add(id(ci))

        for ci in self.components:
            for dep in type(ci.resource).DEPENDS:
                if not any(type(o.resource).TYPE == dep for o in self.components):
                    raise LoadError(f'{path}/{ci.resource.mID}: missing dependency {dep}')
            init_c(ci)
        for k, ch in enumerate(res.Children):
            self.children.append(EntityInstance(ch.target, f'{path}/{ch.target.mID}', self, overrides, log))

    def find(self, cls):
        return next((c for c in self.components if isinstance(c.resource, cls)), None)

    def by_id(self, mid):
        return next((c for c in self.components if c.resource.mID == mid), None)

    def update(self, t, log):
        for c in self.components:                     # components in declaration order
            c.update(t, log)
        for ch in self.children:                      # parent first, children in declaration order
            ch.update(t, log)

    def world(self, parent_xy=(0.0, 0.0)):
        xf = self.find(TransformComponent)
        loc = getattr(xf, 'local', xf.p['Translate']) if xf else [0, 0]
        xy = (parent_xy[0] + loc[0], parent_xy[1] + loc[1])
        yield self, xy
        for ch in self.children:
            yield from ch.world(xy)


def spawn(scene, log):
    out = []
    for k, item in enumerate(scene.Entities):
        ent = scene_lookup[0](item['Entity'])
        out.append(EntityInstance(ent, f"{item['Entity']}#{k}", None, item.get('InstanceProperties', {}), log))
    return out


scene_lookup = [None]


def make_doc(color2=(0.95, 0.45, 0.3), port=9000):
    """The demo data file: a sun entity with an orbiting planet child, spawned twice with overrides."""
    return {'Objects': [
        {'Type': 'demo::Shader', 'mID': 'FlatShader', 'Source': 'flat.frag'},
        {'Type': 'demo::Material', 'mID': 'SunMaterial', 'Shader': 'FlatShader', 'Color': {'r': 1.0, 'g': 0.8, 'b': 0.3}},
        {'Type': 'demo::Material', 'mID': 'PlanetMaterial', 'Shader': 'FlatShader',
         'Color': {'r': color2[0], 'g': color2[1], 'b': color2[2]}},
        {'Type': 'demo::OscDevice', 'mID': 'OscIn', 'Port': port},
        {'Type': 'nap::Entity', 'mID': 'Planet', 'Components': [
            {'Type': 'demo::OrbitComponent', 'mID': 'Orbit', 'Radius': 0.22, 'Speed': 2.0},
            {'Type': 'nap::TransformComponent', 'mID': 'Transform'},
            {'Type': 'demo::RenderCircleComponent', 'mID': 'Circle', 'Material': 'PlanetMaterial',
             'Transform': './Transform', 'Radius': 0.035}]},
        {'Type': 'nap::Entity', 'mID': 'Sun', 'Components': [
            {'Type': 'nap::TransformComponent', 'mID': 'SunTransform', 'Translate': [-0.45, 0.0]},
            {'Type': 'demo::RenderCircleComponent', 'mID': 'SunCircle', 'Material': 'SunMaterial',
             'Transform': './SunTransform', 'Radius': 0.08}],
         'Children': ['Planet']},
        {'Type': 'nap::Scene', 'mID': 'Scene', 'Entities': [
            {'Entity': 'Sun'},
            {'Entity': 'Sun', 'InstanceProperties': {'SunTransform': {'Translate': [0.45, 0.0]},
                                                     'Orbit': {'Speed': -3.0, 'Radius': 0.3, 'Phase': 1.0}}}]},
    ]}


def boot(doc):
    rm = ResourceManager()
    ok, err = rm.load(doc)
    if not ok:
        raise LoadError(err)
    scene_lookup[0] = lambda i: rm.objects[i]
    return rm


def render(out, frames=48):
    from PIL import Image, ImageDraw
    W, H = 900, 300
    img = Image.new('RGB', (W, H), (12, 12, 18))
    d = ImageDraw.Draw(img)
    rm = boot(make_doc())
    log = []
    insts = spawn(rm.objects['Scene'], log)
    for f in range(frames):
        t = f / 24
        ulog = []
        for e in insts:
            e.update(t, ulog)
        fade = (f + 1) / frames
        for e in insts:
            for ent, (x, y) in e.world():
                c = ent.find(RenderCircleComponent)
                col = c.resource.Material.Color
                r = c.p['Radius'] * H * (1.0 if f == frames - 1 else 0.35)
                px, py = W / 2 + x * H, H / 2 - y * H
                rgb = tuple(int(255 * col[k] * (0.25 + 0.75 * fade)) for k in 'rgb')
                if f == frames - 1:
                    d.ellipse([px - r, py - r, px + r, py + r], fill=rgb)
                else:
                    d.ellipse([px - r, py - r, px + r, py + r], outline=rgb)
    img.save(out)


def selftest(out):
    res = []

    def ok(name, cond, info=''):
        res.append(bool(cond))
        print(('PASS ' if cond else 'FAIL ') + name + (f' ({info})' if info else ''))

    # 1 load, pointers, embedded objects, compounds
    rm = boot(make_doc())
    mat = rm.objects['PlanetMaterial']
    comps = [i for i in rm.objects if i in ('Orbit', 'Transform', 'Circle')]
    ok('pointers resolve by mID, embedded components live in the manager, compounds stay structs',
       mat.Shader.target is rm.objects['FlatShader'] and len(comps) == 3 and isinstance(mat.Color, dict),
       f'{len(rm.objects)} objects')
    # 2 load errors
    errs = []
    for doc in ({'Objects': [{'Type': 'demo::Shader', 'mID': 'A', 'Source': 'x'}, {'Type': 'demo::Shader', 'mID': 'A', 'Source': 'y'}]},
                {'Objects': [{'Type': 'demo::Nope', 'mID': 'B'}]},
                {'Objects': [{'Type': 'demo::Material', 'mID': 'C'}]},
                {'Objects': [{'Type': 'demo::Material', 'mID': 'D', 'Shader': 'Missing'}]}):
        errs.append(ResourceManager().load(doc)[1])
    ok('duplicate id, unknown type, missing required property and unresolved pointer each fail',
       'duplicate' in errs[0] and 'unknown type' in errs[1] and 'required' in errs[2] and 'unresolved' in errs[3], '; '.join(errs))
    # 3 init order + cycles
    inits = [e[1] for e in rm.log if e[0] == 'init']
    cyc = ResourceManager().load({'Objects': [{'Type': 'nap::Entity', 'mID': 'E1', 'Children': ['E2']},
                                              {'Type': 'nap::Entity', 'mID': 'E2', 'Children': ['E1']}]})
    ok('the shader is initialized before both materials; a cycle is rejected',
       inits.index('FlatShader') < min(inits.index('SunMaterial'), inits.index('PlanetMaterial')) and not cyc[0], cyc[1])
    # 4 hot reload swaps pointers to new instances, unchanged objects keep their identity
    held = rm.find('PlanetMaterial')
    old_mat, old_shader, old_sun = rm.objects['PlanetMaterial'], rm.objects['FlatShader'], rm.objects['SunMaterial']
    good, _ = rm.load(make_doc(color2=(0.3, 0.7, 1.0)))
    ok('reload: the edited material is a new instance and a held ObjectPtr follows it; unchanged ones are kept',
       good and held.target is not old_mat and held.Color['b'] == 1.0 and rm.objects['FlatShader'] is old_shader
       and rm.objects['SunMaterial'] is old_sun)
    # 5 a failing reload changes nothing
    before = dict(rm.objects)
    nlog = len(rm.log)
    bad, err = rm.load(make_doc(color2=(0.1, 0.1, 0.1), port=-1))
    starts_after = [e for e in rm.log[nlog:] if e[0] == 'start']
    ok('reload with a failing init is cancelled: every object, the held pointer and the running device stay',
       not bad and all(rm.objects[k] is v for k, v in before.items()) and held.Color['b'] == 1.0 and not starts_after, err)
    # 6 device lifecycle
    rm2 = ResourceManager()
    rm2.load({'Objects': [{'Type': 'demo::OscDevice', 'mID': 'Osc', 'Port': 9000}]})
    rm2.load({'Objects': [{'Type': 'demo::OscDevice', 'mID': 'Osc', 'Port': 9001}]})
    rm2.load({'Objects': []})
    ev = [e[0] for e in rm2.log]
    ok('device: start on create, stop then start on change (new one initialized first), stop on removal',
       ev == ['init', 'start', 'init', 'stop', 'start', 'stop'], ' '.join(ev))
    # 7 spawn twice with instance properties
    log = []
    insts = spawn(rm.objects['Scene'], log)
    a, b = insts
    oa, ob = a.children[0].find(OrbitComponent), b.children[0].find(OrbitComponent)
    ok('the same entity spawned twice: separate instances, overrides only on the second, shared defaults kept',
       oa is not ob and oa.p['Speed'] == 2.0 and ob.p['Speed'] == -3.0 and ob.p['Radius'] == 0.3
       and rm.objects['Orbit'].Speed == 2.0 and b.find(TransformComponent).p['Translate'] == [0.45, 0.0])
    # 8 component dependencies
    order = [e[2] for e in log if e[0] == 'init' and e[1] == 'Sun#0/Planet']
    try:
        ResourceManager.__new__(ResourceManager)
        r3 = ResourceManager()
        r3.load({'Objects': [{'Type': 'nap::Entity', 'mID': 'Lonely', 'Components': [
            {'Type': 'demo::OrbitComponent', 'mID': 'O'}]}]})
        scene_lookup[0] = lambda i: r3.objects[i]
        EntityInstance(r3.objects['Lonely'], 'Lonely', None, {}, [])
        missing = 'no error'
    except LoadError as e:
        missing = str(e)
    scene_lookup[0] = lambda i: rm.objects[i]
    ok('Orbit is declared before Transform but Transform initializes first; a missing dependency fails',
       order == ['Transform', 'Orbit', 'Circle'] and 'missing dependency' in missing, f'{order}; {missing}')
    # 9 update order
    ulog = []
    a.update(0.0, ulog)
    ok('update: parent components in declaration order, then the child, then its components in order',
       ulog == [('Sun#0', 'SunTransform'), ('Sun#0', 'SunCircle'), ('Sun#0/Planet', 'Orbit'),
                ('Sun#0/Planet', 'Transform'), ('Sun#0/Planet', 'Circle')], str(ulog))
    # 10 ComponentPtr per instance
    ca, cb = a.children[0].find(RenderCircleComponent), b.children[0].find(RenderCircleComponent)
    r4 = ResourceManager()
    r4.load({'Objects': [
        {'Type': 'demo::Shader', 'mID': 'S', 'Source': 'x'}, {'Type': 'demo::Material', 'mID': 'M', 'Shader': 'S'},
        {'Type': 'nap::Entity', 'mID': 'Bad', 'Components': [
            {'Type': 'demo::RenderCircleComponent', 'mID': 'C', 'Material': 'M', 'Transform': './Nowhere'}]}]})
    try:
        EntityInstance(r4.objects['Bad'], 'Bad', None, {}, [])
        unresolved = 'no error'
    except LoadError as e:
        unresolved = str(e)
    ok('ComponentPtr "./Transform" resolves to each instance\'s own sibling; an unresolvable path fails',
       ca.xf is a.children[0].find(TransformComponent) and cb.xf is b.children[0].find(TransformComponent)
       and ca.xf is not cb.xf and 'unresolved' in unresolved, unresolved)
    # 11 render
    from PIL import Image
    import numpy as np
    import os
    render(out)
    render(out + '.again.png')
    x = np.asarray(Image.open(out)).astype(float)
    same = (np.asarray(Image.open(out + '.again.png')) == np.asarray(Image.open(out))).all()
    os.remove(out + '.again.png')
    ok('render of the spawned scene repeats exactly and is not blank', same and x.std() > 10, f'stddev {x.std():.1f}')
    print(f'{sum(res)}/{len(res)} checks passed')
    return all(res)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--out', default='nap.png')
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest(a.out) else 1)
    render(a.out)
    print(a.out)
