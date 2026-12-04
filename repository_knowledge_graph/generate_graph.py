#!/usr/bin/env python3
"""Scan the SCM dataset framework repo and emit graph_data.json for the explorer."""
import ast, json, os, re
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAN_DIRS = ["src", "backend/src/main/java", "frontend/src/app", "python-runtime", "scripts", "tests", "configs", "infra"]
SKIP_PARTS = {".venv", "node_modules", "__pycache__", ".git", "target", "dist"}

def rel(p): return os.path.relpath(p, ROOT).replace(os.sep, "/")
def skip(p): return any(x in SKIP_PARTS for x in p.split(os.sep))
def doc1(tree):
    d = ast.get_docstring(tree)
    return (d.strip().splitlines()[0].strip()[:200] if d else "")

class G:
    def __init__(self): self.nodes, self.edges = {}, set()
    def node(self, i, label, t, lang, path=None, line=None, summary="", extra=None):
        if i in self.nodes: return self.nodes[i]
        n = {"id": i, "label": label, "type": t, "language": lang, "path": path, "line": line, "summary": summary}
        if extra: n.update(extra)
        self.nodes[i] = n; return n
    def edge(self, s, d, t):
        if s != d and s in self.nodes and d in self.nodes: self.edges.add((s, d, t))

def walk(base_rel):
    base = os.path.join(ROOT, base_rel)
    if not os.path.isdir(base): return []
    out = []
    for dp, dns, fns in os.walk(base):
        dns[:] = [d for d in dns if d not in SKIP_PARTS]
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            if not skip(p): out.append(rel(p))
    return out

def scan_python(g):
    files = [f for d in SCAN_DIRS for f in walk(d) if f.endswith(".py")]
    mod_by_dotted = {}
    parsed = {}
    for f in files:
        full = os.path.join(ROOT, f)
        try:
            src = open(full, encoding="utf-8", errors="replace").read()
            tree = ast.parse(src)
        except Exception: continue
        top = f.split("/")[-1]
        fid = "py:" + f
        g.node(fid, top, "module", "python", path=f, line=1, summary=doc1(tree))
        parsed[f] = (tree, src)
        if top != "__init__.py":
            parts = f[:-3].split("/")
            dotted = ".".join(parts[1:]) if len(parts) > 1 else parts[0]
            mod_by_dotted[dotted] = fid
            if "." in dotted: mod_by_dotted[dotted.rsplit(".", 1)[0]] = fid

    for f, (tree, src) in parsed.items():
        fid = "py:" + f
        pkg_dir = os.path.dirname(f).replace("/", ".")
        ext = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level and node.level > 0:
                    parts = pkg_dir.split(".") + [""] * (node.level - 1)
                    if node.module: parts.append(node.module)
                    names = [".".join(x for x in parts if x)]
                else:
                    names = [node.module] if node.module else []
            else: continue
            for name in names:
                cand, resolved = name, None
                while cand:
                    if cand in mod_by_dotted: resolved = mod_by_dotted[cand]; break
                    cand = cand.rsplit(".", 1)[0] if "." in cand else ""
                if resolved and resolved != fid: g.edge(fid, resolved, "imports")
                elif name.split(".")[0] not in ("scm_dataset", "__future__") and name.split(".")[0] not in ext:
                    ext.append(name.split(".")[0])

        if ext: g.nodes[fid]["external"] = sorted(set(ext))[:12]
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                cid = "py:%s#%s" % (f, node.name)
                methods = [x.name for x in node.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))]
                g.node(cid, node.name, "class", "python", path=f, line=node.lineno,
                       summary=doc1(node), extra={"methods": methods[:24]})
                g.edge(fid, cid, "contains")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fnid = "py:%s#%s" % (f, node.name)
                g.node(fnid, node.name, "function", "python", path=f, line=node.lineno, summary=doc1(node))
                g.edge(fid, fnid, "contains")

def scan_java(g):
    files = [f for d in SCAN_DIRS for f in walk(d) if f.endswith(".java")]
    pkg_re = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.M)
    imp_re = re.compile(r"^\s*import\s+(?:static\s+)?([\w.*]+)\s*;", re.M)
    cls_re = re.compile(r"(?m)^\s*(?:public|protected|private)?\s*(?:abstract|final|sealed|non-sealed)?\s*(class|interface|enum|record)\s+(\w+)")
    ann_re = re.compile(r"@(RestController|Controller|Service|Repository|Component|Configuration|RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|FeignClient|Entity|Table)\b")
    for f in files:
        try: src = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read()
        except Exception: continue
        top = f.split("/")[-1].removesuffix(".java")
        fid = "java:" + f
        pkg = (pkg_re.search(src) or [None]) and (pkg_re.search(src).group(1) if pkg_re.search(src) else "")
        anns = sorted(set(ann_re.findall(src)))
        ext = []
        for imp in imp_re.findall(src):
            root_pkg = imp.split(".")[0]
            if root_pkg not in ("java", "javax") and root_pkg not in ext: ext.append(root_pkg)
        g.node(fid, top, "module", "java", path=f, line=1, summary="; ".join(anns)[:200], extra={"external": sorted(set(ext))[:12]})
        for m in cls_re.finditer(src):
            kind, name = m.group(1), m.group(2)
            if name == top and kind != "class": continue
            cid = "java:%s#%s" % (f, name)
            g.node(cid, name, "class", "java", path=f, line=src[:m.start()].count("\n") + 1, summary="; ".join(anns)[:200])
            g.edge(fid, cid, "contains")

def scan_ts(g):
    files = [f for d in SCAN_DIRS for f in walk(d) if f.endswith((".ts", ".html")) and "/app/" in "/" + f]
    imp_re = re.compile(r"import\s+(?:[\w{},*\s]+\s+from\s+)?['\"]([^'\"]+)['\"]")
    cls_re = re.compile(r"\b(?:class|interface)\s+(\w+)")
    for f in files:
        try: src = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read()
        except Exception: continue
        top = f.split("/")[-1]
        fid = "ts:" + f
        anns = []
        if f.endswith(".html"):
            m = re.search(r"<app-(\w+)", src)
            if m: anns.append("template:" + m.group(1))
        g.node(fid, top, "module", "typescript" if f.endswith(".ts") else "html", path=f, line=1, summary="; ".join(anns)[:200])
        if not f.endswith(".ts"): continue
        for name in cls_re.findall(src):
            cid = "ts:%s#%s" % (f, name)
            g.node(cid, name, "class", "typescript", path=f, line=1, summary="")
            g.edge(fid, cid, "contains")

def cross_stack(g):
    py_ids = [i for i in g.nodes if i.startswith("py:")]
    java_ids = [i for i in g.nodes if i.startswith("java:")]
    ts_ids = [i for i in g.nodes if i.startswith("ts:") and "#service" not in i]
    svc_java = [i for i in java_ids if "Service" in g.nodes[i]["label"] or any(a.startswith(("Service", "RestController")) for a in (g.nodes[i].get("summary") or "").split("; "))]
    api_java = [i for i in java_ids if "Controller" in g.nodes[i]["label"]]
    svc_ts = [i for i in ts_ids if "service" in g.nodes[i]["path"].lower()]
    comp_ts = [i for i in ts_ids if "component" in g.nodes[i]["path"].lower() or g.nodes[i]["type"] == "module" and ".html" not in i]
    for j in svc_java:
        for t in svc_ts[:6]: g.edge(t, j, "depends")
    for c in comp_ts[:10]:
        for a in api_java[:8]: g.edge(c, a, "depends")

def main():
    g = G()
    scan_python(g); scan_java(g); scan_ts(g)
    cross_stack(g)
    nodes = sorted(g.nodes.values(), key=lambda n: (n["type"], n["path"] or ""))
    for i, n in enumerate(nodes): n["id"] = "N%d" % i
    remap = {old: "N%d" % i for i, old in enumerate(sorted(g.nodes.keys(), key=lambda k: (g.nodes[k]["type"], g.nodes[k]["path"] or "")))}
    edges = [{"source": remap[s], "target": remap[d], "type": t} for s, d, t in sorted(g.edges)]
    stats = {"files": sum(1 for n in nodes if n["type"] == "module"), "classes": sum(1 for n in nodes if n["type"] == "class"),
             "functions": sum(1 for n in nodes if n["type"] == "function"), "edges": len(edges),
             "languages": sorted({n["language"] for n in nodes}), "generated_at": datetime.now(timezone.utc).isoformat()}
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graph_data.json")
    with open(out, "w", encoding="utf-8") as fh: json.dump({"meta": stats, "nodes": nodes, "edges": edges}, fh)
    print(json.dumps(stats, indent=2)); print("wrote", out)

if __name__ == "__main__": main()
