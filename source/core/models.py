"""Model stacks — models accepted from any angle, in ordered stacks.

Each slot (chat / reason / summarizer) carries a STACK of entries,
not a single model name. An entry is one of:

    {"kind": "seat", "model": "<name>", "port": <int, optional>,
     "base_url": "<optional>"}
        a local llama.cpp seat from the seat table (the conduit
        seats.json conduit_control and the dashboard read). The
        seat serves the OpenAI API (/v1/chat/completions,
        /v1/models, /health). The app discovers seats and talks
        to them; it does not start or swap them — that belongs
        to conduit_control / the dashboard.
    {"kind": "ollama", "model": "<name>"}
        a local Ollama model (the angle this app was born on) —
        legacy: saved stacks carrying ollama entries still
        resolve, but Ollama was retired on the home stack
        2026-11-22 and is no longer the default door.
    {"kind": "openai", "model": "<name>", "base_url": "<url>",
     "api_key": "<optional>"}
        any OpenAI-compatible endpoint — a neighbor machine's router,
        a free-tier cloud, a paid one. The ring does not care which
        side of the wall the model lives on; the cloud policy does.

Stacks persist through the memory ring service under
app:model-stacks (the app's existing pattern). The chat slot is
served by the first entry that is both reachable and allowed by the
cloud policy (core.settings, group "cloud"):

  never    — non-local entries never answer; local or silence.
  draft    — non-local entries may answer; their plain-text answers
             are labeled as cloud drafts (tool tokens pass through
             unlabeled — tools execute locally either way).
  allowed  — non-local entries answer as themselves.

Every resolution returns a per-entry report saying exactly what was
tried and why each entry was or wasn't served — a dead provider
degrades to the next plug, on the record, never a silent swap.

Only the chat slot has a caller today. Reason and summarizer stacks
are real configuration — displayed, ordered, persisted, probed —
and this module will not pretend anything calls them yet.

All network access goes through one opener so tests can drive every
path headlessly.
"""
import json
import os
import urllib.request

from core.protocol import SERVICE_PORTS, mcp_call

MEMORY_PORT = SERVICE_PORTS["memory"]
STACKS_KEY = "app:model-stacks"
OLLAMA_URL = "http://localhost:11434"  # legacy entries only
SEAT_URL = "http://127.0.0.1:11434"  # the deep seat's door

SLOTS = ("chat", "reason", "summarizer")
SLOT_TITLES = {
    "chat": "Chat — the conversational mind",
    "reason": "Reason — the deep tier (no caller yet)",
    "summarizer": "Summarizer — the inflow manager (no caller yet)",
}


# ---------------------------------------------------------------- seats
# The seat table is the one source conduit_control, the dashboard
# and this app all read (Zak's stack, 2026-12-02): a list of seat
# rows {name, kind, port, model, model_file, unit, pinned, flags}.
# The production door is the pinned llama-server row on :11434.

def seat_base(entry):
    """Where a seat entry lives on the wire."""
    if entry.get("base_url"):
        return entry["base_url"].rstrip("/")
    return f"http://127.0.0.1:{int(entry.get('port') or 11434)}"


def seats_table(path=None):
    """The seat table's rows, [] when no table is found. Search
    order: an explicit path, $AI_CORE_SEATS_JSON, the stack's
    conduit-control table, the app's own config dir."""
    candidates = [path] if path else [
        os.environ.get("AI_CORE_SEATS_JSON"),
        os.path.expanduser("~/george-lab/conduit-control/seats.json"),
        os.path.expanduser("~/.config/ai-core/seats.json"),
    ]
    for cand in candidates:
        if not cand:
            continue
        try:
            with open(cand) as f:
                data = json.load(f)
            rows = data if isinstance(data, list) \
                else data.get("seats")
            if isinstance(rows, list):
                return [r for r in rows if isinstance(r, dict)]
        except Exception:
            continue
    return []


def discover_seats(path=None):
    """One seat entry per llama.cpp seat in the table, by port,
    lowest first. Rows sharing a port collapse to one entry —
    the pinned row wins (on :11434 the pinned george-14-cpp row
    is the live seat; the ollama-era row beside it is history
    and is not a llama-server row at all)."""
    by_port = {}
    for row in seats_table(path):
        if row.get("kind") != "llama-server":
            continue
        port = row.get("port") or 11434
        entry = {"kind": "seat",
                 "model": row.get("name") or row.get("model")
                 or "seat",
                 "port": port,
                 "base_url": f"http://127.0.0.1:{port}"}
        current = by_port.get(port)
        if current is None or (row.get("pinned")
                               and not current[1]):
            by_port[port] = (entry, bool(row.get("pinned")))
    return [by_port[p][0] for p in sorted(by_port)]


def resident_models(port=11434, opener=None, timeout=3):
    """Model ids a seat reports as resident (/v1/models);
    [] when it's silent."""
    opener = opener or _opener
    try:
        _code, data = opener(
            "GET", f"http://127.0.0.1:{port}/v1/models",
            timeout=timeout)
        return [m["id"] for m in data.get("data", [])
                if isinstance(m, dict) and m.get("id")]
    except Exception:
        return []


def vision_seat(path=None):
    """The seat entry for the vision seat (the VL row of the
    table), or None when the table has none."""
    for entry in discover_seats(path):
        if "vl" in entry["model"] or entry.get("port") == 8092:
            return entry
    return None


def _seat_model_id(entry, opener, timeout=5):
    """The id the seat itself reports for its resident model —
    the only name the wire should carry (a seat table's model
    string is a description, not an id). None when unanswerable."""
    try:
        _code, data = opener("GET", f"{seat_base(entry)}/v1/models",
                             timeout=timeout)
        for m in data.get("data", []):
            if isinstance(m, dict) and m.get("id"):
                return m["id"]
    except Exception:
        pass
    return None


def _opener(method, url, payload=None, timeout=5, headers=None):
    """One HTTP round-trip -> (status_code, parsed_json).

    Raises on transport failure; callers translate that into an
    honest 'unreachable' instead of letting it escape.
    """
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode())


def human_error(e):
    """Translate a transport/model failure into guidance a person can
    act on. A raw exception string in the chat is a design failure:
    the user should learn what is down, why it matters, and the exact
    remedy — the technical tail rides along in parentheses, demoted,
    never deleted."""
    import urllib.error
    tail = f"({type(e).__name__}: {e})"
    if isinstance(e, urllib.error.HTTPError) and e.code == 404:
        return ("That model isn't resident on the seat — the door "
                "answered, but the seat holds a different model. "
                "Seats are swapped with conduit_control or the "
                "dashboard (the seat table is seats.json) — then "
                "ask me again. " + tail)
    if isinstance(e, urllib.error.URLError) and \
            ("111" in str(e) or "refused" in str(e).lower()):
        return ("I can't reach the seat at localhost:11434 — the model "
                "door isn't answering, so there's no brain on the other "
                "end yet. Start the seat from the dashboard's Seats "
                "tab, or: systemctl --user start george-14-cpp — then "
                "confirm it answers: curl localhost:11434/health. "
                + tail)
    if isinstance(e, (TimeoutError,)) or "timed out" in str(e).lower():
        return ("The model took longer than the patience setting allows. "
                "It may still be loading its seat — give it a moment, or "
                "raise patience in Options. " + tail)
    return f"Something failed on the way to the model. {tail}"


def entry_label(entry):
    if entry.get("kind") == "openai":
        return f"endpoint · {entry.get('model', '?')} @ {entry.get('base_url', '?')}"
    if entry.get("kind") == "seat":
        return f"seat · {entry.get('model', '?')} @ {seat_base(entry)}"
    return f"ollama · {entry.get('model', '?')}"


def is_local(entry):
    return entry.get("kind") in ("ollama", "seat")


def _sanitize_entry(entry):
    if not isinstance(entry, dict):
        return None
    kind = entry.get("kind")
    model = entry.get("model")
    if kind not in ("ollama", "openai", "seat") \
            or not isinstance(model, str) or not model:
        return None
    clean = {"kind": kind, "model": model}
    if kind == "seat":
        if isinstance(entry.get("base_url"), str) and entry["base_url"]:
            clean["base_url"] = entry["base_url"].rstrip("/")
        if isinstance(entry.get("port"), int) and entry["port"]:
            clean["port"] = entry["port"]
    if kind == "openai":
        base = entry.get("base_url")
        if not isinstance(base, str) or not base:
            return None
        clean["base_url"] = base.rstrip("/")
        if isinstance(entry.get("api_key"), str) and entry["api_key"]:
            clean["api_key"] = entry["api_key"]
    return clean


def default_stacks(config_model):
    """A fresh stack set: the configured model on the local seat
    serves chat; reason and summarizer start honestly empty."""
    return {
        "chat": [{"kind": "seat", "model": config_model,
                  "port": 11434}],
        "reason": [],
        "summarizer": [],
    }


def _merge_stacks(raw, config_model):
    stacks = default_stacks(config_model)
    if not raw:
        return stacks
    try:
        stored = json.loads(raw)
    except (TypeError, ValueError):
        return stacks
    if not isinstance(stored, dict):
        return stacks
    for slot in SLOTS:
        entries = stored.get(slot)
        if isinstance(entries, list):
            clean = [e for e in (_sanitize_entry(x) for x in entries)
                     if e is not None]
            stacks[slot] = clean
    return stacks


def load_stacks(config_model, call=None, port=MEMORY_PORT):
    call = call or mcp_call
    resp = call(port, {"action": "get", "key": STACKS_KEY}, timeout=2)
    return _merge_stacks(resp.get("value"), config_model)


def save_stacks(stacks, call=None, port=MEMORY_PORT):
    call = call or mcp_call
    resp = call(port, {"action": "set", "key": STACKS_KEY,
                       "value": json.dumps(stacks)}, timeout=2)
    return resp.get("status") == "ok"


def discover_ollama(opener=None, base_url=OLLAMA_URL, timeout=3):
    """Model names the local Ollama reports, [] when it's silent.

    Legacy: kept so stacks and callers written against the
    Ollama door keep working. The app's own discovery is
    discover_local_models() — the seat table's.
    """
    opener = opener or _opener
    try:
        _code, data = opener("GET", f"{base_url}/api/tags",
                             timeout=timeout)
        return [m["name"] for m in data.get("models", [])
                if isinstance(m, dict) and "name" in m]
    except Exception:
        return []


def discover_local_models(opener=None, timeout=3):
    """Model ids resident on the seat table's seats, deep seat
    first — the app's discovery since the door became the seat.
    [] when no seat answers."""
    opener = opener or _opener
    names = []
    for entry in discover_seats():
        try:
            _code, data = opener(
                "GET", f"{seat_base(entry)}/v1/models",
                timeout=timeout)
            for m in data.get("data", []):
                if isinstance(m, dict) and m.get("id") \
                        and m["id"] not in names:
                    names.append(m["id"])
        except Exception:
            continue
    return names


def probe_entry(entry, opener=None, timeout=3):
    """Ask one entry whether it can serve. Returns a report dict:
    {"state": "reachable"|"model-missing"|"unreachable",
     "detail": one honest line}. Never raises."""
    opener = opener or _opener
    try:
        if entry.get("kind") == "ollama":
            _code, data = opener("GET", f"{OLLAMA_URL}/api/tags",
                                 timeout=timeout)
            names = [m.get("name") for m in data.get("models", [])]
            if entry["model"] in names:
                return {"state": "reachable",
                        "detail": "Ollama has this model loaded"}
            return {"state": "model-missing",
                    "detail": "Ollama is up but doesn't list this model"}
        if entry.get("kind") == "seat":
            base = seat_base(entry)
            code, _data = opener("GET", f"{base}/health",
                                 timeout=timeout)
            if not (200 <= code < 300):
                return {"state": "unreachable",
                        "detail": f"seat answered HTTP {code} "
                                  f"on /health"}
            _c, data = opener("GET", f"{base}/v1/models",
                              timeout=timeout)
            ids = [m.get("id") for m in data.get("data", [])]
            if entry["model"] in ids:
                return {"state": "reachable",
                        "detail": "the seat is up and this model "
                                  "is resident"}
            # An entry that names a seat in the table denotes the
            # SEAT (by port); the resident id is the wire name and
            # may differ from the row's name (an --alias, say).
            row = next((r for r in seats_table()
                        if r.get("kind") == "llama-server"
                        and seat_base({"port": r.get("port")}) == base),
                       None)
            if row is not None and ids:
                return {"state": "reachable",
                        "detail": "seat up; resident model is "
                                  f"{ids[0]}"}
            return {"state": "model-missing",
                    "detail": ("the seat is up; resident model is "
                               f"{ids[0] if ids else 'none'} — seat "
                               "swaps belong to conduit_control / "
                               "the dashboard")}
        headers = {}
        if entry.get("api_key"):
            headers["Authorization"] = f"Bearer {entry['api_key']}"
        code, _data = opener("GET", f"{entry['base_url']}/models",
                             timeout=timeout, headers=headers)
        if 200 <= code < 300:
            return {"state": "reachable",
                    "detail": "endpoint answered its /models list"}
        return {"state": "unreachable",
                "detail": f"endpoint answered HTTP {code}"}
    except Exception as e:
        return {"state": "unreachable", "detail": f"no answer ({e})"}


def discover_sizes(path=None):
    """{model name: size GB} from the seat table's model files;
    {} when there is no table. Keys: the seat's name, its model
    string, and its --alias — the picker may know the model by
    any of them."""
    sizes = {}
    for row in seats_table(path):
        model_file = row.get("model_file")
        if not model_file:
            continue
        try:
            gb = round(os.path.getsize(model_file) / (1024 ** 3), 2)
        except OSError:
            continue
        keys = [row.get("name"), row.get("model")]
        flags = row.get("flags") or []
        for i, flag in enumerate(flags):
            if flag == "--alias" and i + 1 < len(flags):
                keys.append(flags[i + 1])
        for key in keys:
            if key:
                sizes[key] = gb
    return sizes

def fit_check(size_gb, avail_gb):
    """Can this machine seat a model of size_gb right now?

    Returns (ok, line). The need is the weights x 1.3 — KV cache
    and runtime ride on top — and a refusal names the arithmetic.
    On 2026-11-17 an unguarded 8B seat on a 7.6 GB laptop (3.1 GB
    free, no swap) got the whole Ollama service OOM-killed by the
    kernel; the app must refuse that seat before the kernel has
    to. Never raises.
    """
    need = size_gb * 1.3
    if need <= avail_gb:
        return True, (f"fits — needs ~{need:.1f} GB of the "
                      f"{avail_gb:.1f} GB free")
    return False, (f"needs ~{need:.1f} GB free (weights "
                   f"{size_gb:.1f} GB + cache and runtime) but only "
                   f"{avail_gb:.1f} GB is free — seating it would "
                   f"get Ollama killed by the kernel")


def mem_available_gb(path="/proc/meminfo"):
    """Free-memory truth for fit decisions; 0.0 when unreadable."""
    try:
        with open(path) as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024 * 1024)
    except (OSError, ValueError, IndexError):
        pass
    return 0.0


def mem_total_gb(path="/proc/meminfo"):
    """Total RAM; 0.0 when unreadable."""
    try:
        with open(path) as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) / (1024 * 1024)
    except (OSError, ValueError, IndexError):
        pass
    return 0.0


# The OS and desktop keep this much, whatever else is running —
# the same reserve the pairing uses (core/pairing.py).
OS_RESERVE_GB = 2.0


def machine_fit(size_gb, total_gb):
    """Can this MACHINE hold a model of size_gb — the pairing's
    question, asked against total RAM minus the OS reserve.
    Returns (ok, line).

    Distinct from fit_check (this MOMENT's free memory) on
    purpose: on 2026-11-18 the app's own paired voice was
    refused a seat because a browser had eaten the momentary
    free memory, and the picker branded it 'won't fit here' —
    while the same model had seated fine an hour earlier. A
    model that fits the machine gets its seat ATTEMPT; only a
    model that can never fit the machine is refused outright
    (the 8B-on-7.6 GB case this guard exists for)."""
    need = size_gb * 1.3
    usable = total_gb - OS_RESERVE_GB
    if need <= usable:
        return True, (f"fits this machine — needs ~{need:.1f} GB "
                      f"of its {usable:.1f} GB usable")
    return False, (f"too big for this machine — needs "
                   f"~{need:.1f} GB (weights {size_gb:.1f} GB + "
                   f"cache and runtime) but the machine has "
                   f"{usable:.1f} GB usable after the OS reserve")


def pick_default_model(available, sizes, total_gb, stack_top=None):
    """The app's default voice (Zak, 2026-11-18): the app sets
    ITSELF as the default — ai-core-talking, the model it built
    for this machine — then the stack's standing top, then the
    largest model that FITS THE MACHINE (machine_fit: total RAM
    minus the OS reserve, never the moment's free memory —
    a busy desktop must not dethrone the paired voice). Falls
    back to the talking model even unfit (its seat refusal
    explains the arithmetic) and finally to the first model."""
    if not available:
        return None

    def fits(name):
        s = sizes.get(name)
        return s is not None and machine_fit(s, total_gb)[0]

    for name in available:
        if name.split(":")[0] == "ai-core-talking" and fits(name):
            return name
    if stack_top and stack_top in available and fits(stack_top):
        return stack_top
    fitting = [n for n in available if fits(n)]
    if fitting:
        return max(fitting, key=lambda n: sizes.get(n, 0))
    for name in available:
        if name.split(":")[0] == "ai-core-talking":
            return name
    return available[0]


def model_label(name, sizes, total_gb):
    """What the picker shows — SHORT, because a dropdown entry
    sets the window's minimum width (2026-11-18: the long
    verdict form stretched the whole window). Whose voice and
    how big; the fit story lives in the seat state beside the
    picker and in the Models tab, not in the entry text."""
    bits = []
    if name.split(":")[0] == "ai-core-talking":
        bits.append("app voice")
    size = sizes.get(name)
    if size:
        bits.append(f"{size:.1f} GB")
    return name + (" · " + " · ".join(bits) if bits else "")


def seat_model(model, opener=None, timeout=10):
    """Prove a model's seat on the llama.cpp seat — the successor
    to loading it into Ollama. A llama-server seat holds exactly
    the model its service was started with; the app cannot load
    a different one into it and will not restart seats (seat
    swaps belong to conduit_control / the dashboard). So seating
    here means: a seat answers /health and the model is the
    resident one in /v1/models. Returns (ok, line); never
    raises."""
    opener = opener or _opener
    seats = discover_seats() or [
        {"kind": "seat", "model": model, "port": 11434}]
    for entry in seats:
        base = seat_base(entry)
        try:
            code, _data = opener("GET", f"{base}/health",
                                 timeout=timeout)
            if not (200 <= code < 300):
                continue
            _c, data = opener("GET", f"{base}/v1/models",
                              timeout=timeout)
        except Exception:
            continue
        ids = [m.get("id") for m in data.get("data", [])
               if isinstance(m, dict)]
        if model in ids:
            return True, (f"Seated: {model} is resident on the "
                          f"seat at {base} — proven by /health "
                          f"and /v1/models")
        if ids:
            return False, (f"{model} is not seated — the seat at "
                           f"{base} holds {ids[0]}. The app does "
                           f"not restart seats; swap it with "
                           f"conduit_control or the dashboard.")
    return False, (f"{model} could not be seated: no seat from "
                   f"the seat table is answering. Start the seat "
                   f"from the dashboard's Seats tab, then ask "
                   f"again.")

def resolve_chat_entry(stacks, policy="draft", budget_ok=True,
                       opener=None, timeout=3):
    """Pick who serves chat: the first reachable, policy-allowed
    entry in the chat stack, top first.

    Returns (entry_or_None, report) where report is a list of
    (entry, verdict) in stack order — verdicts: "served",
    "unreachable", "model-missing", "blocked by cloud policy",
    "blocked by session budget". The caller surfaces the report;
    nothing is swapped silently.
    """
    report = []
    for entry in stacks.get("chat", []):
        if not is_local(entry):
            if policy == "never":
                report.append((entry, "blocked by cloud policy"))
                continue
            if not budget_ok:
                report.append((entry, "blocked by session budget"))
                continue
        probe = probe_entry(entry, opener=opener, timeout=timeout)
        if probe["state"] == "reachable":
            report.append((entry, "served"))
            return entry, report
        report.append((entry, probe["state"]))
    return None, report


def chat_completion(entry, messages, timeout=30, opener=None):
    """One chat round-trip against one entry -> stripped text.

    Raises RuntimeError with an honest message on any failure; the
    tool loop already knows how to surface those.
    """
    opener = opener or _opener
    try:
        if entry.get("kind") == "seat":
            base = seat_base(entry)
            model = _seat_model_id(entry, opener, timeout) \
                or entry["model"]
            _code, data = opener(
                "POST", f"{base}/v1/chat/completions",
                payload={"model": model, "messages": messages},
                timeout=timeout)
            choices = data.get("choices") or []
            if not choices:
                raise RuntimeError(
                    "endpoint answered with no choices")
            return choices[0].get("message", {}).get(
                "content", "").strip()
        if entry.get("kind") == "ollama":
            _code, data = opener(
                "POST", f"{OLLAMA_URL}/api/chat",
                payload={"model": entry["model"],
                         "messages": messages, "stream": False},
                timeout=timeout)
            return data.get("message", {}).get("content", "").strip()
        headers = {}
        if entry.get("api_key"):
            headers["Authorization"] = f"Bearer {entry['api_key']}"
        _code, data = opener(
            "POST", f"{entry['base_url']}/chat/completions",
            payload={"model": entry["model"], "messages": messages},
            timeout=timeout, headers=headers)
    except Exception as e:
        raise RuntimeError(
            f"{entry_label(entry)} didn't answer: {e}") from e
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("endpoint answered with no choices")
    return choices[0].get("message", {}).get("content", "").strip()
