#!/usr/bin/env python3
"""
Static scanner for Vue 3 single-file components.

Produces candidate findings (performance, reuse, structure) for Claude to verify.
It is regex-based, not a real Vue compiler, so every finding is a *lead*, not a
verdict: the skill's workflow requires reading the flagged code before reporting.

Usage:
    python scan_components.py [SRC_DIR] [--format json|text] [--min-dup-files N]

SRC_DIR defaults to client/src. Standard library only.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

# Size thresholds (lines). Past these a component is usually doing more than one job.
LIMITS = {"total": 400, "template": 200, "script": 250}
# A template calling the same function this many times per render is worth a computed.
REPEATED_CALL_MIN = 3

BUILTIN_TEMPLATE_FUNCS = {
    "t", "$t", "$emit", "emit", "String", "Number", "Math", "Object", "Array", "JSON",
    "Boolean", "Date", "parseInt", "parseFloat", "isNaN", "encodeURIComponent",
}


def line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def parse_sfc(src):
    """Split an SFC into script/template/style blocks with absolute start offsets."""
    blocks = {"script": [], "style": [], "template": None}
    for kind in ("script", "style"):
        for m in re.finditer(rf"<{kind}\b([^>]*)>(.*?)</{kind}>", src, re.S):
            blocks[kind].append({"attrs": m.group(1), "body": m.group(2), "start": m.start(2)})
    # Blank out script/style so nested <template> tags inside the real template are
    # the only ones left, then take the outermost template.
    masked = src
    for kind in ("script", "style"):
        masked = re.sub(rf"<{kind}\b.*?</{kind}>", lambda m: " " * len(m.group(0)), masked, flags=re.S)
    open_m = re.search(r"<template\b[^>]*>", masked)
    close_idx = masked.rfind("</template>")
    if open_m and close_idx > open_m.end():
        blocks["template"] = {"body": src[open_m.end():close_idx], "start": open_m.end()}
    return blocks


def api_style(scripts):
    joined = "\n".join(s["body"] for s in scripts)
    if any(re.search(r"\bsetup\b", s["attrs"]) for s in scripts):
        return "script-setup"
    if re.search(r"^\s*setup\s*\(", joined, re.M):
        return "composition-setup()"
    if re.search(r"^\s*(data\s*\(\)|methods\s*:|computed\s*:|mounted\s*\(\))", joined, re.M):
        return "options"
    return "unknown"


def start_tags(template):
    """Yield (offset, tag_name, attrs_text) for every start tag in the template."""
    for m in re.finditer(r"<([A-Za-z][\w.-]*)((?:\s+[^\s=>/]+(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'))?)*)\s*/?>", template):
        yield m.start(), m.group(1), m.group(2)


def attr(attrs, *names):
    for n in names:
        m = re.search(rf"(?:^|\s){re.escape(n)}\s*=\s*\"([^\"]*)\"", attrs)
        if m:
            return m.group(1)
    return None


def defined_functions(script):
    """Names of functions defined in script: function decls, arrow consts, Options API methods."""
    names = set(re.findall(r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\(", script))
    names |= set(re.findall(r"\bconst\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>", script))
    names |= set(re.findall(r"^\s{2,}(?:async\s+)?([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{", script, re.M)) - {
        "if", "for", "while", "switch", "catch", "function", "setup", "data", "mounted", "created",
        "beforeUnmount", "unmounted", "onMounted", "watch", "computed",
    }
    return names


def function_bodies(script):
    """(name, offset, normalized_body_hash) for top-level-ish arrow/function helpers."""
    out = []
    pat = re.compile(
        r"(?:const\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>\s*|function\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*|^\s{2,}([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*)\{",
        re.M,
    )
    for m in pat.finditer(script):
        name = m.group(1) or m.group(2) or m.group(3)
        if name in {"if", "for", "while", "switch", "catch", "setup", "data"}:
            continue
        # Brace-match the body
        depth, i = 0, m.end() - 1
        while i < len(script):
            c = script[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        body = script[m.end():i]
        norm = re.sub(r"//.*", "", body)
        norm = re.sub(r"\s+", "", norm)
        if len(norm) >= 40:  # ignore trivial one-liners
            out.append((name, m.start(), hashlib.sha1(norm.encode()).hexdigest()[:12]))
    return out


def scan_file(path, root):
    src = path.read_text(encoding="utf-8")
    rel = str(path.relative_to(root.parent) if root.parent in path.parents else path)
    b = parse_sfc(src)
    script = "\n".join(s["body"] for s in b["script"])
    script_start = b["script"][0]["start"] if b["script"] else 0
    tpl = b["template"]["body"] if b["template"] else ""
    tpl_start = b["template"]["start"] if b["template"] else 0
    findings = []

    def add(rule, category, offset, detail, block_start=0):
        findings.append({"rule": rule, "category": category, "line": line_of(src, block_start + offset), "detail": detail})

    sizes = {
        "total": src.count("\n") + 1,
        "template": tpl.count("\n"),
        "script": script.count("\n"),
        "style": sum(s["body"].count("\n") for s in b["style"]),
    }
    for k, limit in LIMITS.items():
        if sizes[k] > limit:
            add("large-" + k, "structure", 0, f"{k} is {sizes[k]} lines (> {limit})")

    style = api_style(b["script"])
    if style == "options":
        add("options-api", "structure", 0, "Options API component in a Composition API codebase", script_start)

    # ---- Template checks ----
    funcs = defined_functions(script)
    for off, tag, attrs in start_tags(tpl):
        vfor = attr(attrs, "v-for")
        if vfor is None:
            continue
        key = attr(attrs, ":key", "v-bind:key")
        alias = re.match(r"\s*\(?\s*([\w$]+)\s*(?:,\s*([\w$]+))?", vfor)
        idx = alias.group(2) if alias else None
        if key is None and tag != "template":
            add("vfor-missing-key", "performance", off, f"<{tag} v-for=\"{vfor}\"> has no :key", tpl_start)
        elif key is not None and idx and key.strip() == idx:
            add("vfor-index-key", "performance", off, f"v-for=\"{vfor}\" uses index '{idx}' as :key", tpl_start)
        if attr(attrs, "v-if") is not None:
            add("vfor-with-vif", "performance", off, f"v-if on the same element as v-for=\"{vfor}\"", tpl_start)
        source = vfor.split(" in ", 1)[-1] if " in " in vfor else vfor.split(" of ", 1)[-1]
        if re.search(r"\w\s*\(|\.(filter|map|sort|slice|reduce|concat)\s*\(", source):
            add("vfor-computed-source", "performance", off,
                f"v-for source '{source.strip()}' is recomputed on every render", tpl_start)

    # Event handlers (@click="fn(x)") run on interaction, not on render, so blank them
    # out (same length, keeps offsets valid) before counting render-time calls.
    render_tpl = re.sub(r"(?:@|v-on:)[\w.:-]+\s*=\s*\"[^\"]*\"", lambda m: " " * len(m.group(0)), tpl)
    calls = defaultdict(list)
    for m in re.finditer(r"(?<![\w$.])([A-Za-z_$][\w$]*)\s*\(([^()]*)\)", render_tpl):
        name = m.group(1)
        if name in funcs and name not in BUILTIN_TEMPLATE_FUNCS:
            calls[(name, re.sub(r"\s+", "", m.group(2)))].append(m.start())
    for (name, args), offs in calls.items():
        # Calls with loop-variable args differ per item; identical literal args repeat work.
        if len(offs) >= REPEATED_CALL_MIN:
            add("repeated-template-call", "performance", offs[0],
                f"{name}({args}) is called {len(offs)}x in the template per render", tpl_start)

    # ---- Script checks ----
    for m in re.finditer(r"^\s*import\s+(?:\w+\s*,\s*)?(?:\{[^}]*\}|\w+)\s+from\s+['\"](axios|ky|ofetch)['\"]", script, re.M):
        add("direct-http-client", "reuse", m.start(), f"imports {m.group(1)} directly instead of using src/api.js", script_start)
    for m in re.finditer(r"\bfetch\s*\(\s*['\"`]https?://", script):
        add("direct-http-client", "reuse", m.start(), "calls fetch() directly instead of src/api.js", script_start)
    for m in re.finditer(r"https?://localhost:\d+", script):
        add("hardcoded-url", "reuse", m.start(), f"hardcoded {m.group(0)}", script_start)
    # A local '¥'/'$' symbol switch means the component prints USD numbers with a
    # yen sign instead of converting via utils/currency.js (a correctness bug).
    for m in re.finditer(r"===?\s*['\"]JPY['\"]\s*\?\s*['\"]¥['\"]", script):
        add("currency-symbol-no-conversion", "correctness", m.start(),
            "local ¥/$ symbol switch; amounts are likely shown unconverted (use formatCurrency)", script_start)
    for m in re.finditer(r"\bconsole\.(log|debug)\s*\(", script):
        add("console-log", "performance", m.start(), f"console.{m.group(1)} left in component", script_start)
    for m in re.finditer(r"deep\s*:\s*true", script):
        add("deep-watch", "performance", m.start(), "deep watcher traverses the whole object on every change", script_start)

    # Unused imports: name never referenced again in script or template.
    tpl_lower = tpl.lower()
    for m in re.finditer(r"^\s*import\s+(.+?)\s+from\s+['\"][^'\"]+['\"]", script, re.M):
        clause = m.group(1)
        names = re.findall(r"(?:\bas\s+)?([A-Za-z_$][\w$]*)", re.sub(r"\b\w+\s+as\s+", "", clause))
        for n in names:
            if n in {"as", "type"}:
                continue
            rest = script[:m.start()] + script[m.end():]
            kebab = re.sub(r"(?<!^)([A-Z])", r"-\1", n).lower()
            used = re.search(rf"(?<![\w$]){re.escape(n)}(?![\w$])", rest) or re.search(rf"<{re.escape(n)}\b", tpl) \
                or re.search(rf"<{re.escape(kebab)}\b", tpl_lower)
            if not used:
                add("unused-import", "structure", m.start(), f"'{n}' is imported but never used", script_start)

    # Components registered in components: {} but never rendered.
    reg = re.search(r"components\s*:\s*\{([^}]*)\}", script)
    if reg:
        for n in re.findall(r"[A-Z][\w$]*", reg.group(1)):
            kebab = re.sub(r"(?<!^)([A-Z])", r"-\1", n).lower()
            if not re.search(rf"<{n}\b", tpl) and not re.search(rf"<{kebab}\b", tpl_lower):
                add("unused-component", "structure", reg.start(), f"'{n}' registered but not used in template", script_start)

    return {
        "path": rel,
        "api_style": style,
        "lines": sizes,
        "findings": sorted(findings, key=lambda f: f["line"]),
        "_script": script,
        "_script_start": script_start,
        "_src": src,
        "_styles": b["style"],
    }


def style_rules(style_body):
    """(selector, normalized declarations) for flat CSS rules."""
    body = re.sub(r"/\*.*?\*/", "", style_body, flags=re.S)
    for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", body):
        sel = re.sub(r"\s+", " ", m.group(1)).strip()
        decls = sorted(d.strip() for d in m.group(2).split(";") if d.strip())
        if sel and len(decls) >= 2:
            yield sel, ";".join(decls)


def cross_file(results, src_root, min_files):
    out = []

    # 1. Same helper name defined in several components (formatDate, getStatusClass...).
    by_name = defaultdict(list)
    by_hash = defaultdict(list)
    for r in results:
        for name, off, h in function_bodies(r["_script"]):
            loc = f"{r['path']}:{line_of(r['_src'], r['_script_start'] + off)}"
            by_name[name].append(loc)
            by_hash[h].append((name, loc))
    lifecycle = {"loadData", "close", "handleClose", "onMounted", "setup"}
    for name, locs in sorted(by_name.items()):
        files = {l.rsplit(":", 1)[0] for l in locs}
        if len(files) >= min_files and name not in lifecycle and re.match(r"(format|parse|get|calc|compute|to|is)[A-Z]", name):
            out.append({"rule": "duplicated-helper", "category": "reuse",
                        "detail": f"'{name}' is defined in {len(files)} files", "locations": locs})
    for h, items in by_hash.items():
        files = {loc.rsplit(":", 1)[0] for _, loc in items}
        if len(files) >= 2:
            out.append({"rule": "identical-function-body", "category": "reuse",
                        "detail": "identical function bodies: " + ", ".join(sorted({n for n, _ in items})),
                        "locations": [loc for _, loc in items]})

    # 2. Identical CSS rules copied between components (e.g. a modal overlay).
    rules = defaultdict(set)
    for r in results:
        for s in r["_styles"]:
            for sel, decls in style_rules(s["body"]):
                rules[(sel, decls)].add(r["path"])
    # Group selectors by the exact set of files sharing them, so one copied "modal
    # stylesheet" shows up as one finding instead of a dozen per-selector ones.
    groups = defaultdict(list)
    for (sel, _), files in rules.items():
        if len(files) >= min_files:
            groups[tuple(sorted(files))].append(sel)
    for files, sels in sorted(groups.items(), key=lambda kv: (-len(kv[0]), -len(kv[1]))):
        out.append({"rule": "duplicated-css-rule", "category": "reuse",
                    "detail": f"{len(sels)} identical CSS rule(s) in {len(files)} files: " + ", ".join(sorted(sels)),
                    "locations": list(files)})

    # 3. Components nothing imports (dead code), and eagerly imported route views.
    all_js = "\n".join(p.read_text(encoding="utf-8") for p in src_root.rglob("*") if p.suffix in {".js", ".vue", ".ts"})
    for r in results:
        stem = Path(r["path"]).stem
        if stem == "App":
            continue
        if not re.search(rf"import\s+{stem}\b|['\"/]{stem}\.vue['\"]", all_js):
            out.append({"rule": "unreferenced-component", "category": "structure",
                        "detail": f"{stem}.vue is not imported anywhere", "locations": [r["path"]]})
    for p in src_root.rglob("*.js"):
        text = p.read_text(encoding="utf-8")
        if "createRouter" in text or "routes" in text:
            eager = re.findall(r"^import\s+(\w+)\s+from\s+['\"](\./views/[^'\"]+)['\"]", text, re.M)
            if eager:
                out.append({"rule": "eager-route-imports", "category": "performance",
                            "detail": f"{len(eager)} route views imported eagerly (no code splitting): "
                                      + ", ".join(n for n, _ in eager),
                            "locations": [str(p.relative_to(src_root.parent))]})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?", default="client/src")
    ap.add_argument("--format", choices=["json", "text"], default="text")
    ap.add_argument("--min-dup-files", type=int, default=3,
                    help="files a helper/CSS rule must repeat in to be flagged (default 3)")
    args = ap.parse_args()

    root = Path(args.src).resolve()
    if not root.is_dir():
        sys.exit(f"not a directory: {root}")
    files = sorted(p for p in root.rglob("*.vue") if "node_modules" not in p.parts)
    results = [scan_file(p, root) for p in files]
    cross = cross_file(results, root, args.min_dup_files)

    public = [{k: v for k, v in r.items() if not k.startswith("_")} for r in results]
    counts = defaultdict(int)
    for r in public:
        for f in r["findings"]:
            counts[f["rule"]] += 1
    for c in cross:
        counts[c["rule"]] += 1
    report = {
        "root": str(root),
        "components": len(public),
        "api_styles": {s: sum(1 for r in public if r["api_style"] == s) for s in sorted({r["api_style"] for r in public})},
        "rule_counts": dict(sorted(counts.items(), key=lambda kv: -kv[1])),
        "files": sorted(public, key=lambda r: -r["lines"]["total"]),
        "cross_file": cross,
    }

    if args.format == "json":
        json.dump(report, sys.stdout, indent=2)
        print()
        return
    print(f"Scanned {report['components']} components under {root}")
    print("API styles: " + ", ".join(f"{k}={v}" for k, v in report["api_styles"].items()))
    print("Rule counts: " + ", ".join(f"{k}={v}" for k, v in report["rule_counts"].items()))
    print()
    for r in report["files"]:
        l = r["lines"]
        print(f"## {r['path']}  [{r['api_style']}]  total={l['total']} template={l['template']} script={l['script']} style={l['style']}")
        for f in r["findings"]:
            print(f"  L{f['line']:<5} {f['category']:<11} {f['rule']:<24} {f['detail']}")
    print("\n## Cross-file")
    for c in report["cross_file"]:
        locs = c["locations"]
        shown = ", ".join(locs[:6]) + (f", +{len(locs) - 6} more" if len(locs) > 6 else "")
        print(f"  {c['category']:<11} {c['rule']:<24} {c['detail']}\n{'':38}{shown}")


if __name__ == "__main__":
    main()
