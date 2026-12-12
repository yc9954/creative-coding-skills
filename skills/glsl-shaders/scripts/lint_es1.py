#!/usr/bin/env python3
"""Portability lint for GLSL ES 1.00 / WebGL1 rules that glslangValidator does NOT enforce.
WebGL1 requires the Appendix A limits of the GLSL ES 1.00 spec: `for` loops with a constant
init and a loop condition against a constant expression; no `while` / `do-while`.
(headless-gl's compiler also accepts some of these, but browsers reject them.)
Usage: lint_es1.py shader.frag [...]   exit 1 on any error."""
import re, sys

def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), s, flags=re.S)
    return re.sub(r'//[^\n]*', '', s)

status = 0
for path in sys.argv[1:]:
    src = strip_comments(open(path, encoding='utf-8').read())
    consts = set(re.findall(r'\bconst\s+(?:int|float)\s+(\w+)', src)) | set(re.findall(r'#\s*define\s+(\w+)', src))
    errs = []
    lines = src.split('\n')
    for ln, line in enumerate(lines, 1):
        if re.search(r'\bwhile\s*\(', line) or re.search(r'\bdo\s*\{', line) or re.match(r'\s*do\s*$', line):
            errs.append((ln, 'while/do-while loops are not allowed in WebGL1; use for(int i=0;i<N;i++){ ... break; }'))
    for m in re.finditer(r'\bfor\s*\(([^;]*);([^;]*);([^)]*)\)', src):
        ln = src.count('\n', 0, m.start()) + 1
        init, cond, step = (x.strip() for x in m.groups())
        mi = re.match(r'(?:int|float)\s+(\w+)\s*=\s*(.+)$', init)
        if not mi:
            errs.append((ln, f'loop index must be declared in the for header: "{init}"')); continue
        var, start = mi.group(1), mi.group(2)
        def is_const(expr):
            ids = set(re.findall(r'[A-Za-z_]\w*', expr)) - {'int', 'float'}
            return all(i in consts for i in ids)
        if not is_const(start):
            errs.append((ln, f'loop init "{start}" is not a constant expression (ES1 Appendix A); e.g. min(iFrame,0) is ES3-only'))
        mc = re.match(rf'{var}\s*(<=|>=|<|>|==|!=)\s*(.+)$', cond)
        if not mc or not is_const(mc.group(2)):
            errs.append((ln, f'loop condition "{cond}" must compare {var} with a constant; use a constant max and break early'))
        if not re.match(rf'({var}\s*(\+\+|--)|(\+\+|--)\s*{var}|{var}\s*[-+]=\s*[\w.]+)$', step):
            errs.append((ln, f'loop step "{step}" must be ++, --, += const or -= const'))
    for ln, msg in errs:
        print(f'{path}:{ln}: ES1: {msg}')
    status |= bool(errs)
sys.exit(1 if status else 0)
