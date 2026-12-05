"""The Intercept & Compute loop — the client's beating center.

Extracted from ai-client.py unchanged in behavior: ask the model; if
the reply is a TOOL: token, intercept it, execute it against the ring
services (or, for shell, locally — as it has always been), feed the
result back as a TOOL_RESULT message, and loop — up to max_loops
times — until the model answers in plain text.

The loop is GUI-free. The client injects three callables:

    chat(history) -> str        one Ollama round-trip, stripped text
    emit(text, sender)          surface a bubble ("ai" / "system")
    execute(tool_string) -> str defaults to execute_tool_payload here
"""
import subprocess
import time

from core.models import human_error
from core.protocol import SERVICE_PORTS, is_tool_call, mcp_call, parse_tool_token


def execute_tool_payload(tool_string, call=None):
    """Execute one TOOL: token and format the result for the model.

    Dispatch and result formatting are exactly the client's historical
    behavior, including which actions each service is asked to run.
    `call` is the wire caller (core.protocol.mcp_call by default).
    """
    if call is None:
        call = mcp_call
    try:
        subsystem, action, params = parse_tool_token(tool_string)

        if subsystem == "shell" and action == "exec":
            cmd = params.get("cmd")
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
            return f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"

        elif subsystem == "files":
            resp = call(SERVICE_PORTS["files"], params | {"action": action})
            if resp.get("status") == "ok":
                if action == "read":
                    return f"File content ({resp.get('size',0)} bytes):\n{resp.get('content','')}"
                elif action == "write":
                    return f"Wrote {resp.get('written',0)} bytes to {resp.get('path','')}"
                elif action == "search":
                    matches = "\n".join(resp.get("matches", []))
                    return f"Matches:\n{matches}" if matches else "No matches found"
            return f"Files error: {resp.get('message','Unknown')}"

        elif subsystem == "web":
            resp = call(SERVICE_PORTS["web"], params | {"action": action})
            if resp.get("status") == "ok":
                c = resp.get("content", "")
                return f"Web content ({len(c)} chars):\n{c[:2000]}"
            return f"Web error: {resp.get('message','Unknown')}"

        elif subsystem == "vision":
            resp = call(SERVICE_PORTS["vision"], params | {"action": action})
            if resp.get("status") == "ok":
                if action in ("list", "list_cameras"):
                    cams = "\n".join(resp.get("cameras", []))
                    return f"Cameras ({resp.get('count',0)}):\n{cams}"
                elif action in ("capture", "grab"):
                    return f"Frame captured: {resp.get('path','')} ({resp.get('size',0)} bytes)"
            return f"Vision error: {resp.get('message','Unknown')}"

        elif subsystem == "memory":
            resp = call(SERVICE_PORTS["memory"], params | {"action": action})
            if resp.get("status") == "ok":
                if action == "get" or action == "recall":
                    return f"Memory: {resp.get('value','(empty)')}"
                elif action == "set" or action == "store":
                    return "Memory stored"
                elif action in ("list", "list_keys"):
                    entries = "\n".join(f"{e['key']} ({e['ts']})" for e in resp.get("entries", []))
                    return f"Memory keys:\n{entries}" if entries else "No stored keys"
            return f"Memory error: {resp.get('message','Unknown')}"

        elif subsystem == "coding":
            resp = call(SERVICE_PORTS["coding"], params | {"action": action})
            if resp.get("status") == "ok":
                out = resp.get("stdout", "")
                err = resp.get("stderr", "")
                result = ""
                if out: result += f"Output:\n{out}\n"
                if err: result += f"Errors:\n{err}\n"
                if action == "eval" and "result" in resp:
                    result += f"Result: {resp['result']}"
                return result or "(no output)"
            return f"Coding error: {resp.get('message','')}"

        elif subsystem == "sound":
            resp = call(SERVICE_PORTS["sound"], params | {"action": action})
            if resp.get("status") == "ok":
                parts = []
                if "heard" in resp and resp["heard"]:
                    parts.append(f"Heard: {resp['heard']}")
                if resp.get("note"):
                    parts.append(resp["note"])
                if "level_db" in resp:
                    parts.append(f"Level: {resp['level_db']} dB "
                                 f"via {resp.get('input')}")
                if resp.get("path"):
                    parts.append(f"Saved: {resp['path']}")
                if resp.get("alarm"): parts.append("⚠️ ALARM DETECTED")
                if resp.get("wake_word"): parts.append("👋 Wake word heard")
                if "cooldown_remaining_s" in resp:
                    parts.append(f"Cooldown: {resp['cooldown_remaining_s']}s")
                return "\n".join(parts) if parts else "Sound service OK"
            return f"Sound error: {resp.get('message','Unknown')}"

        elif subsystem == "dwell":
            resp = call(SERVICE_PORTS["dwell"], params | {"action": action})
            if resp.get("status") == "ok":
                if action == "status":
                    return (f"Dwell loop {'ON' if resp.get('enabled') else 'OFF'}"
                            f" (every {resp.get('dwell_s')}s), "
                            f"review queue {resp.get('queue_depth')}, "
                            f"last level {resp.get('last_level')} dB")
                if action == "timeline":
                    lines = [f"{time.strftime('%H:%M:%S', time.localtime(e.get('ts', 0)))} "
                             f"{e.get('kind')} {e.get('cam', '')} {e.get('level_db', '')}"
                             for e in resp.get("entries", [])]
                    return "\n".join(lines) if lines else "No dwell entries yet"
                if action == "queue":
                    lines = [f"{e.get('cam')} — {e.get('reason')} — {e.get('path')}"
                             for e in resp.get("entries", [])]
                    return "\n".join(lines) if lines else "Review queue is empty"
                return "Dwell OK"
            return f"Dwell error: {resp.get('message','Unknown')}"

        elif subsystem == "voice":
            resp = call(SERVICE_PORTS["voice"], params | {"action": action})
            if resp.get("status") == "ok":
                return f"Voice: {resp.get('engine','')} - \"{resp.get('text','')[:60]}\""
            return f"Voice error: {resp.get('message','Unknown')}"

    except Exception as e:
        return f"Tool error: {str(e)}"
    return "Unknown tool command."


def _last_user_question(history):
    """The most recent real user question in history, if any.

    TOOL_RESULT messages carry role "user" too, but they are the
    loop's own plumbing — not something a person asked — so they
    never become the web fallback's search query.
    """
    for msg in reversed(history):
        if msg.get("role") != "user":
            continue
        content = msg.get("content", "")
        if content.startswith("TOOL_RESULT:"):
            continue
        return content
    return None


def _web_fallback_answer(question):
    """Ask the web leg for a question the seat could not answer.

    Uses core.websearch (DuckDuckGo lite, stdlib only — no model in
    the loop). Returns the composed answer text, or None when the
    search came back empty; a search failure raises, and the caller
    treats that the same as empty. The wording follows websearch's
    own doctrine: snippets are leads, not verified facts.
    """
    from core import websearch
    results, fetch_s = websearch.search(question, 5)
    if not results:
        return None
    lines = [
        "The local model didn't answer in time, so I looked this up "
        f"on the web instead (DuckDuckGo, {fetch_s}s):",
        "",
    ]
    for r in results:
        title = r.get("title", "")
        snippet = r.get("snippet", "")
        url = r.get("url", "")
        if snippet:
            lines.append(f"• {title} — {snippet} ({url})")
        else:
            lines.append(f"• {title} ({url})")
    lines.append("")
    lines.append("These are search snippets — leads, not verified "
                 "facts; opening a page is the verification step.")
    return "\n".join(lines)


def run_tool_loop(history, chat, emit, execute=None, max_loops=5,
                  progress=None):
    """Run the Intercept & Compute cycle against a live history list.

    history is mutated in place (tool exchanges and the final answer
    are appended), exactly as the client's inline loop mutated it.

    progress, when given, is called with a short beat name at each
    wait: "thinking" before every model call (the long silence on
    a CPU seat — Zak's play session, 2026-11-17: a sent chat gave
    no sign of life until it errored) and "tool" before every
    tool execution. The loop stays dumb; the surface words it.

    Seat failure (the chat call itself raises — timeout, no entry,
    didn't answer) before any answer has surfaced falls through to
    the deterministic web leg (_web_fallback_answer) instead of
    dying on the error card: a question gets a sourced web answer,
    never a bare timeout (Zak's repair order, 2026-12-05). If the
    web leg also comes back empty or unreachable, the seat's error
    is surfaced with a line saying the web was tried. Failures from
    tool execution keep the plain error — they are about the tool,
    not the seat.
    """
    if execute is None:
        execute = execute_tool_payload
    loop_count = 0
    answered = False
    fallback_tried = False
    while loop_count < max_loops:
        stage = "chat"
        try:
            if progress is not None:
                progress("thinking")
            ai_output = chat(history)
            stage = "tool"
            if is_tool_call(ai_output):
                emit(f"⚙️ Tool:\n{ai_output}", "system")
                if progress is not None:
                    progress("tool")
                tool_result = execute(ai_output)

                history.append({"role": "assistant", "content": ai_output})
                history.append({"role": "user", "content": f"TOOL_RESULT: {tool_result}"})
                loop_count += 1
                continue
            else:
                emit(ai_output, "ai")
                answered = True
                history.append({"role": "assistant", "content": ai_output})
                break
        except Exception as e:
            if stage == "chat" and not answered and not fallback_tried:
                fallback_tried = True
                question = _last_user_question(history)
                if question:
                    try:
                        answer = _web_fallback_answer(question)
                    except Exception:
                        answer = None
                    if answer is not None:
                        emit(answer, "ai")
                        history.append({"role": "assistant",
                                        "content": answer})
                        break
                    emit(human_error(e)
                         + "\nI also tried a web search (DuckDuckGo), "
                           "but it came back empty or unreachable — "
                           "so I have no answer for this one right "
                           "now.", "ai")
                    break
            emit(human_error(e), "ai")
            break
