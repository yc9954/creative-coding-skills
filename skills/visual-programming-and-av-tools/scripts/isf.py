"""ISF (Interactive Shader Format) tools.
  parse:   python3 isf.py info shader.fs            -> prints the JSON header (inputs, passes)
  convert: python3 isf.py convert shader.fs out.frag [--set name=value ...] [--uniforms]
The converter turns a single-pass ISF *generator* into a plain WebGL1 / GLSL ES 1.00 fragment shader
that uses ShaderToy-style uniforms (iTime, iResolution, iFrame, iTimeDelta), so scripts/render.mjs can
render it headlessly and you can paste it into tools that expect plain GLSL. Each ISF input becomes a
const with its DEFAULT (or the --set value); with --uniforms it stays a uniform for your host to set.
Not supported: image/audio inputs, multiple PASSES, IMPORTED images (the converter refuses them)."""
import json, re, sys

def split_isf(src):
    m = re.match(r'\s*/\*(.*?)\*/', src, re.S)
    if not m: raise ValueError('ISF needs a /* JSON */ header as the first thing in the file')
    return json.loads(m.group(1)), src[m.end():]

GLSL_TYPE = {'float': 'float', 'bool': 'bool', 'long': 'int', 'event': 'bool', 'point2D': 'vec2', 'color': 'vec4'}

def literal(typ, v):
    if typ == 'float': return f'{float(v):.6f}'
    if typ in ('bool', 'event'): return 'true' if v else 'false'
    if typ == 'long': return str(int(v))
    if typ == 'point2D': return 'vec2({:.6f}, {:.6f})'.format(*map(float, v))
    if typ == 'color': return 'vec4({:.6f}, {:.6f}, {:.6f}, {:.6f})'.format(*map(float, v))
    raise ValueError(typ)

def convert(src, overrides=None, keep_uniforms=False):
    head, body = split_isf(src)
    if len(head.get('PASSES', [])) > 1 or head.get('IMPORTED'):
        raise ValueError('multi-pass / IMPORTED ISF is not supported by this converter')
    lines = [f'// converted from ISF {head.get("ISFVSN", "1.0")}: {head.get("DESCRIPTION", "")}'.rstrip()]
    lines += ['#define TIME iTime', '#define TIMEDELTA iTimeDelta', '#define FRAMEINDEX iFrame',
              '#define RENDERSIZE iResolution.xy', '#define PASSINDEX 0',
              '#define isf_FragNormCoord (gl_FragCoord.xy / iResolution.xy)',
              'const vec4 DATE = vec4(2026.0, 1.0, 1.0, 0.0);  // fixed so renders are reproducible']
    overrides = overrides or {}
    for inp in head.get('INPUTS', []):
        name, typ = inp['NAME'], inp['TYPE']
        if typ not in GLSL_TYPE: raise ValueError(f'input {name}: type {typ} not supported (images/audio need a host)')
        default = inp.get('DEFAULT', {'float': 0.0, 'bool': False, 'event': False, 'long': 0,
                                      'point2D': [0, 0], 'color': [0, 0, 0, 1]}[typ])
        val = overrides.get(name, default)
        if keep_uniforms: lines.append(f'uniform {GLSL_TYPE[typ]} {name};  // default {literal(typ, default)}')
        else: lines.append(f'const {GLSL_TYPE[typ]} {name} = {literal(typ, val)};')
    return head, '\n'.join(lines) + '\n' + body.lstrip('\n')

if __name__ == '__main__':
    cmd, path = sys.argv[1], sys.argv[2]
    src = open(path).read()
    if cmd == 'info':
        print(json.dumps(split_isf(src)[0], indent=2))
    elif cmd == 'convert':
        sets = {}
        for i, a in enumerate(sys.argv):
            if a == '--set':
                k, v = sys.argv[i + 1].split('=', 1); sets[k] = json.loads(v)
        _, out = convert(src, sets, '--uniforms' in sys.argv)
        open(sys.argv[3], 'w').write(out); print('wrote', sys.argv[3])
