#!/usr/bin/env python3
"""readmath as an MCP server (stdio, standard library only), for clients that do not load skills.

Tools read and check. They never write to a repo and never push. Drawing needs a client that can run Python.
"""
import io, json, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from readmath import __version__, look
from readmath.check import check

SKILL = Path(__file__).resolve().parent.parent
TOPICS = {"start": SKILL / "SKILL.md"}
for part in ("readmath-profile", "readmath-project"):
    f = SKILL.parent / part / "SKILL.md"
    if f.is_file(): TOPICS[part.split("-")[1]] = f
for folder in ("readmath", "readmath-profile", "readmath-project"):
    TOPICS.update({f.stem: f for f in sorted((SKILL.parent / folder / "references").glob("*.md"))})
text = lambda d: {"type": "string", "description": d}


def tool(name, about, props, need): return {"name": name, "description": about, "inputSchema": {"type": "object", "properties": props, "required": need}}


TOOLS = [
    tool("guide", "How to design a GitHub README. Read topic 'start' first, then 'profile' or 'project', before writing or changing any README. 'from-cv' turns a CV into a profile.", {"topic": {"type": "string", "enum": list(TOPICS)}}, ["topic"]),
    tool("look_at_person", "Public GitHub facts about a user, design signals with evidence, and what still has to be asked.", {"login": text("GitHub user name")}, ["login"]),
    tool("look_at_style", "The look and the taste notes the user saved in their own GitHub profile repo, or that this is their first time. Call it before designing anything.", {"login": text("the user's own GitHub name")}, ["login"]),
    tool("look_at_project", "Type, commands, licence, environment variables and gaps of a project folder on this computer.", {"path": text("absolute path of the project")}, ["path"]),
    tool("check_readme", "Finds missing information, blocks that repeat the GitHub page, broken links, empty phrases and unsafe pictures.",
         {"path": text("absolute path of README.md"), "kind": {"type": "string", "enum": ["project", "profile"]}, "types": {"type": "array", "items": {"type": "string"}}, "login": text("profile only: the account, to find repeats of pinned repos")}, ["path", "kind"]),
    tool("preview_readme", "Renders a README like GitHub does, light and dark, desktop and phone. Returns the picture files. Sends the Markdown to GitHub's renderer.", {"path": text("absolute path of README.md")}, ["path"]),
]


def call(name, a):
    if name == "guide": return TOPICS[a["topic"]].read_text(encoding="utf-8").replace("${CLAUDE_SKILL_DIR}", str(TOPICS[a["topic"]].parent)).replace('"SKILL/', f'"{SKILL}/')
    if name == "look_at_person": r = look.person(a["login"])
    elif name == "look_at_style": r = look.style(a["login"])
    elif name == "look_at_project": r = look.project(a["path"])
    elif name == "check_readme":
        pins = [p["nameWithOwner"] for p in look.person(a["login"])["pinned"] or []] if a.get("login") else ()
        r = check(a["path"], a["kind"], a.get("types") or [], False, pins)
    elif name == "preview_readme":
        from readmath.preview import preview
        r = preview(a["path"], tempfile.mkdtemp(prefix="readmath-preview-"))
    else: raise ValueError(f"unknown tool {name!r}")
    return json.dumps(r, ensure_ascii=False, indent=1)


def answer(m):
    way, p = m.get("method"), m.get("params") or {}
    if way == "initialize":
        return {"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "readmath", "version": __version__},
                "instructions": "Before writing any GitHub README, call guide with topic 'start', and look_at_style with the user's own GitHub name."}
    if way == "ping": return {}
    if way == "tools/list": return {"tools": TOOLS}
    if way == "tools/call":
        try:
            with redirect_stdout(io.StringIO()): out, bad = call(p["name"], p.get("arguments") or {}), False  # stdout belongs to the protocol
        except (Exception, SystemExit) as e: out, bad = f"{type(e).__name__}: {e}", True
        return {"content": [{"type": "text", "text": out}], "isError": bad}
    raise LookupError(way)


def main():
    for line in sys.stdin:
        if not line.strip(): continue
        try: m = json.loads(line)
        except ValueError: print(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "not JSON"}}), flush=True); continue
        if "id" not in m: continue  # a notification
        try: r = {"result": answer(m)}
        except LookupError as e: r = {"error": {"code": -32601, "message": f"unknown method {e}"}}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], **r}, ensure_ascii=False), flush=True)


if __name__ == "__main__": main()
