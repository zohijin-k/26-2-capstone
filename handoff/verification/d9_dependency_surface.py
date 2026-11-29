"""D9: symbols that common OCR code uses from modules OUTSIDE the parity manifest, compared officer vs youth.

For every common file (manifest `files`) and every common block of a mixed file, collect imports of in-repo modules
that are not themselves common, the names used from them, and the transitive closure of module-level names each of
those definitions references inside its own module. Each definition is compared by AST dump without docstrings.
Usage: python d9_dependency_surface.py OFFICER_ROOT YOUTH_ROOT  (prints a markdown report)
"""
import ast, json, sys
from pathlib import Path

O, Y = Path(sys.argv[1]), Path(sys.argv[2])
manifest = json.loads((O / 'engine_v2/common_ocr_manifest.json').read_text())
common_files = set(manifest['files'])
_tool = ast.parse((O / 'engine_v2/tools/common_ocr_parity.py').read_text())
mixed = next(ast.literal_eval(n.value) for n in _tool.body if isinstance(n, (ast.Assign, ast.AnnAssign)) and getattr((n.targets[0] if isinstance(n, ast.Assign) else n.target), 'id', '') == 'MIXED')

def mod_to_path(root, mod):
    p = root / (mod.replace('.', '/') + '.py')
    if p.exists(): return p
    p = root / mod.replace('.', '/') / '__init__.py'
    return p if p.exists() else None

def resolve(cur_rel, level, module):
    pkg = cur_rel.replace('/', '.').rsplit('.', 1)[0]  # strip .py later
    pkg = cur_rel[:-3].replace('/', '.')
    parts = pkg.split('.')[:-1]
    if cur_rel.endswith('__init__.py'): parts = pkg.split('.')[:-1]
    if level: parts = parts[:len(parts) - (level - 1)]
    return '.'.join([*parts, module] if module else parts) if level else module

def strip_doc(node):
    node = ast.parse(ast.unparse(node)).body[0] if not isinstance(node, ast.Module) else node
    for n in ast.walk(node):
        body = getattr(n, 'body', None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant) and isinstance(body[0].value.value, str):
            n.body = body[1:] or [ast.Pass()]
    return ast.dump(node)

def module_defs(tree):
    """name -> list of nodes defining it at module level (descending into top-level if/try)."""
    defs = {}
    def visit(stmts):
        for s in stmts:
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defs.setdefault(s.name, []).append(s)
            elif isinstance(s, (ast.Assign, ast.AnnAssign)):
                targets = s.targets if isinstance(s, ast.Assign) else [s.target]
                for t in targets:
                    for n in ast.walk(t):
                        if isinstance(n, ast.Name): defs.setdefault(n.id, []).append(s)
            elif isinstance(s, (ast.Import, ast.ImportFrom)):
                for a in s.names: defs.setdefault((a.asname or a.name).split('.')[0], []).append(s)
            elif isinstance(s, ast.If): visit(s.body); visit(s.orelse)
            elif isinstance(s, ast.Try): visit(s.body); [visit(h.body) for h in s.handlers]; visit(s.orelse); visit(s.finalbody)
    visit(tree.body)
    return defs

def closure(tree, names):
    defs = module_defs(tree); seen = set(); stack = list(names)
    while stack:
        n = stack.pop()
        if n in seen or n not in defs: continue
        seen.add(n)
        for node in defs[n]:
            for sub in ast.walk(node):
                if isinstance(sub, ast.Name) and sub.id in defs: stack.append(sub.id)
                if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name) and sub.value.id in ('cls', 'self'): pass
    return seen, defs

def common_nodes(rel, tree):
    if rel in common_files: return [tree]
    spec = mixed[rel]
    out = []
    for node in tree.body:
        names = [node.name] if hasattr(node, 'name') else [t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)] + ([node.target.id] if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) else [])
        if not names: out.append(node); continue  # imports and other statements count as common context
        if 'include' in spec: keep = any(n in spec['include'] for n in names)
        else: keep = not any(n in spec['exclude'] for n in names)
        if keep: out.append(node)
    return out

uses = {}  # module rel path -> set(names) ; '*' for whole module attr access collected separately
for rel in sorted(common_files | set(mixed)):
    tree = ast.parse((O / rel).read_text())
    nodes = common_nodes(rel, tree)
    aliases = {}
    global_uses, uses = uses, {}
    for top in nodes:
        for n in ast.walk(top):
            if isinstance(n, ast.ImportFrom):
                base = resolve(rel, n.level, n.module)
                if not base or not (base.startswith('demo') or base.startswith('engine_v2') or n.level): continue
                for a in n.names:
                    sub = f'{base}.{a.name}'
                    if mod_to_path(O, sub):  # imported a module
                        aliases[a.asname or a.name] = sub
                    elif mod_to_path(O, base):
                        uses.setdefault(base, set()).add(a.name)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    if a.name.startswith(('demo', 'engine_v2')) and mod_to_path(O, a.name):
                        aliases[a.asname or a.name] = a.name
    if rel in mixed:  # mixed file: keep only imported names that a common block actually references
        named = [t for t in nodes if not isinstance(t, (ast.Import, ast.ImportFrom))]
        refs = {n.id for t in named for n in ast.walk(t) if isinstance(n, ast.Name)}
        for t in nodes:
            if isinstance(t, ast.ImportFrom):
                base = resolve(rel, t.level, t.module)
                for a in t.names:
                    if (a.asname or a.name) not in refs and base in uses: uses[base].discard(a.name)
    for top in nodes:
        for n in ast.walk(top):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in aliases:
                uses.setdefault(aliases[n.value.id], set()).add(n.attr)
    for k, v in uses.items(): global_uses.setdefault(k, set()).update(v)
    uses = global_uses

def relpath(mod): return str(mod_to_path(O, mod).relative_to(O))
rows = []
for mod in sorted(uses):
    rel = relpath(mod)
    if rel in common_files: continue
    to, ty = ast.parse((O / rel).read_text()), ast.parse((Y / rel).read_text()) if (Y / rel).exists() else None
    names = sorted(uses[mod])
    if rel in mixed:
        spec = mixed[rel]
        names_out = [n for n in names if ('include' in spec and n not in spec['include']) or ('exclude' in spec and n in spec['exclude'])]
        if not names_out: continue
        names = names_out
    seen_o, defs_o = closure(to, names)
    seen_y, defs_y = closure(ty, names) if ty else (set(), {})
    diff = []
    for n in sorted(seen_o | seen_y):
        a = [strip_doc(x) for x in defs_o.get(n, [])]; b = [strip_doc(x) for x in defs_y.get(n, [])]
        if a != b: diff.append(n)
    rows.append((rel, names, sorted(seen_o | seen_y), diff))

print('| module (outside manifest) | used directly by common code | closure size | differing definitions in closure |')
print('|---|---|---|---|')
for rel, names, cl, diff in rows:
    print(f"| `{rel}` | {', '.join('`'+n+'`' for n in names)} | {len(cl)} | {', '.join('`'+d+'`' for d in diff) or 'none (AST-identical)'} |")
