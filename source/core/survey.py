#!/usr/bin/env python3
"""survey.py — AI Core strange-system survey (auto-crawl brick, 2026-12-03).

PLAIN: when AI Core lands on a machine it has never seen, this survey walks
the box before the app promises anything. It crawls what is actually there —
hardware, GPUs, model files, inference servers already running, services,
network position, Tailscale, a home-automation hub, camera sources — writes
what it found as registry cards in the app's own language, and turns the
findings into a suggestion list: which connections and pipes/paths this
household-lab pattern would build here, each with its reason and the
one-step hookup. A thing that is absent produces no suggestion for it;
absence is recorded as a finding, never papered over.

PRECISE: stdlib only, read-only (installs nothing, starts nothing, changes
nothing; HTTP probes are GETs against localhost candidate ports plus one
HTTPS reachability check, the same posture as census.py). Emits
survey.json (findings + registry cards + suggestions) and survey.html
(a static readable page) into --out DIR. Ships beside census.py in the
census kit and in the client payload at source/core/survey.py.

Usage: python3 survey.py [--out DIR]
"""
import glob, html, json, os, platform, re, shutil, socket, subprocess
import sys, time, urllib.request, urllib.error

PROBE_TIMEOUT = 1.5
# Ports the household-lab pattern knows how to use, probed on localhost.
SEAT_PORTS = [11434, 8080, 8081, 8090, 8091, 8092, 8094, 8000, 1234]
HA_PORT = 8123
RELAY_PORTS = [8554, 8555, 8889, 8890, 1984]
MODEL_ROOTS = ["~/models", "~/ai-core/models", "~/.ollama/models",
               "~/llama.cpp/models", "~/wave-sunday/data/models",
               "/opt/models", "/usr/share/models"]


def _get(url, timeout=PROBE_TIMEOUT):
    """Return (status, body_text) or (None, '') on any failure."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ai-core-survey/0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")[:20000]
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace")[:20000]
        except Exception:
            return e.code, ""
    except Exception:
        return None, ""


def _run(cmd, timeout=6):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout).stdout
    except Exception:
        return ""


# --- hardware (census.py's approach, kept self-contained) -------------------

def cpu_probe():
    logical = os.cpu_count() or 1
    model = ""
    try:
        for line in open("/proc/cpuinfo"):
            if line.lower().startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except Exception:
        pass
    return {"logical_threads": logical, "model": model}


def ram_probe():
    info = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            info[k.strip()] = int(v.split()[0]) // 1024
    except Exception:
        pass
    return {"total_mb": info.get("MemTotal", 0),
            "available_mb": info.get("MemAvailable", 0)}


def gpu_probe():
    gpus = []
    for card in sorted(glob.glob("/sys/class/drm/card[0-9]*")):
        try:
            vendor = open(os.path.join(card, "device/vendor")).read().strip()
        except Exception:
            continue
        vram = 0
        try:
            # Round, don't floor: an 8 GB-class card reports 7.98 GiB and
            # belongs to the 8 GB class the tier rules are written against.
            vram = round(int(open(os.path.join(
                card, "device", "mem_info_vram_total")).read())
                / (1024 ** 3), 1)
        except Exception:
            pass
        name = ""
        try:
            name = open(os.path.join(card, "device", "uevent")).read()
            m = re.search(r"PCI_SLOT_NAME=.*", name)
            name = ""
        except Exception:
            pass
        gpus.append({"vendor": {"0x1002": "AMD", "0x10de": "NVIDIA",
                                "0x8086": "Intel"}.get(vendor, vendor),
                     "vram_gb": vram})
    if shutil.which("nvidia-smi"):
        out = _run(["nvidia-smi", "--query-gpu=name,memory.total",
                    "--format=csv,noheader,nounits"], timeout=5)
        for i, line in enumerate(out.strip().splitlines()):
            if i < len(gpus) and "," in line:
                nm, mem = line.rsplit(",", 1)
                gpus[i]["name"] = nm.strip()
                try:
                    gpus[i]["vram_gb"] = round(int(mem) / 1024, 1)
                except Exception:
                    pass
    if shutil.which("rocm-smi"):
        out = _run(["rocm-smi", "--showproductname", "--showmeminfo", "vram"],
                   timeout=5)
        m = re.search(r"Card Series:\s*(.+)", out)
        if m and gpus:
            gpus[0].setdefault("name", m.group(1).strip())
    return gpus


def listening_ports():
    """LISTEN-state TCP ports from /proc/net/tcp{,6} — no ss dependency."""
    ports = set()
    for path in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            lines = open(path).read().splitlines()[1:]
        except Exception:
            continue
        for ln in lines:
            parts = ln.split()
            if len(parts) > 3 and parts[3] == "0A":  # 0A = LISTEN
                try:
                    ports.add(int(parts[1].rsplit(":", 1)[1], 16))
                except Exception:
                    pass
    return sorted(ports)


# --- inference servers --------------------------------------------------------

def params_b(name, size_gb):
    n = name.lower()
    for tok in ("30b", "32b", "27b", "14b", "13b", "12b", "9b", "8b", "7b",
                "4b", "3b", "2b", "1b"):
        if tok in n:
            return float(tok[:-1])
    return max(1.0, size_gb / 0.55) if size_gb else 0.0


def probe_seat(port):
    """Classify whatever answers on a candidate seat port."""
    base = f"http://127.0.0.1:{port}"
    found = {"port": port, "kind": None, "models": [], "detail": ""}
    st, body = _get(base + "/api/tags", timeout=1.2)
    if st == 200 and '"models"' in body:
        try:
            data = json.loads(body)
            found["kind"] = "ollama"
            found["models"] = [m.get("name", "?") for m in data.get("models", [])]
            found["detail"] = "Ollama API (/api/tags)"
            return found
        except Exception:
            pass
    st, body = _get(base + "/v1/models")
    models = []
    if st == 200:
        try:
            data = json.loads(body)
            models = [m.get("id", "?") for m in data.get("data", [])]
        except Exception:
            pass
    hst, hbody = _get(base + "/health", timeout=1.2)
    health_ok = hst == 200 and '"ok"' in hbody.replace(" ", "")
    if models or health_ok:
        kind = "llama.cpp" if health_ok else "openai-compatible"
        found["kind"] = kind
        found["models"] = models
        found["detail"] = (f"{kind} server (/v1/models"
                           + (", /health ok" if health_ok else "") + ")")
        return found
    if st is not None or hst is not None:
        found["kind"] = "http-other"
        found["detail"] = f"HTTP answers on :{port} but is not a known inference API"
    return found


def model_files():
    out = []
    roots = list(MODEL_ROOTS)
    extra = os.environ.get("AICORE_MODEL_DIRS", "")
    roots += [r for r in extra.split(":") if r]
    for root in roots:
        for p in glob.glob(os.path.expanduser(root) + "/**/*.gguf",
                           recursive=True):
            if "mmproj" in os.path.basename(p):
                continue
            try:
                size = round(os.path.getsize(p) / 1e9, 1)
            except Exception:
                size = 0.0
            out.append({"name": os.path.basename(p), "path": p,
                        "size_gb": size, "params_b": params_b(
                            os.path.basename(p), size)})
    return out


# --- network / tailscale / hub / cameras --------------------------------------

def network_probe(ports):
    net = {"interfaces": [], "lan_ip": "", "gateway": "", "behind_nat": None,
           "internet": False}
    try:
        net["interfaces"] = sorted(os.listdir("/sys/class/net"))
    except Exception:
        pass
    try:
        for line in open("/proc/net/route"):
            f = line.split()
            if len(f) > 2 and f[1] == "00000000":
                gw = f[2]
                net["gateway"] = ".".join(
                    str(int(gw[i:i + 2], 16)) for i in (6, 4, 2, 0))
                break
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((net["gateway"] or "8.8.8.8", 80))
        net["lan_ip"] = s.getsockname()[0]
        s.close()
    except Exception:
        try:
            net["lan_ip"] = socket.gethostbyname(socket.gethostname())
        except Exception:
            pass
    ip = net["lan_ip"]
    if ip:
        net["behind_nat"] = ip.startswith(("10.", "192.168.")) or \
            any(ip.startswith(f"172.{i}.") for i in range(16, 32))
    st, _ = _get("https://lite.duckduckgo.com/", timeout=4)
    net["internet"] = st is not None
    return net


def tailscale_probe(net):
    ts = {"binary": shutil.which("tailscale") is not None, "state": "absent",
          "ips": [], "hostname": ""}
    if "tailscale0" in net["interfaces"]:
        ts["state"] = "interface-up"
    if ts["binary"]:
        raw = _run(["tailscale", "status", "--json"], timeout=6)
        try:
            data = json.loads(raw)
            ts["state"] = data.get("BackendState", ts["state"])
            self_ = data.get("Self", {})
            ts["ips"] = self_.get("TailscaleIPs", [])
            ts["hostname"] = self_.get("HostName", "")
        except Exception:
            if ts["state"] == "absent":
                ts["state"] = "binary-present-state-unknown"
    return ts


def ha_probe(ports):
    ha = {"present": False, "how": "", "port": HA_PORT}
    if os.path.isdir(os.path.expanduser("~/.homeassistant")):
        ha.update(present=True, how="config directory ~/.homeassistant")
    if HA_PORT in ports:
        st, body = _get(f"http://127.0.0.1:{HA_PORT}/api/", timeout=1.2)
        if st in (200, 401, 403):
            ha.update(present=True,
                      how=f"HTTP :{HA_PORT}/api/ answered {st} (Home Assistant)")
        elif st is not None:
            ha.update(present=True,
                      how=f"HTTP :{HA_PORT} answers (unverified hub)")
    return ha


def camera_probe(ports):
    """RTSP sources discoverable from local config. Credentials and URL
    paths are never recorded — scheme, host and port only."""
    cams = {"sources": [], "relay_ports": [], "frigate_config": ""}
    pats = [os.path.expanduser("~/frigate*/config/*.yml"),
            os.path.expanduser("~/frigate*/config/*.yaml"),
            "/config/config.yml", "/config/config.yaml",
            os.path.expanduser("~/.config/go2rtc/go2rtc.yaml"),
            os.path.expanduser("~/go2rtc*.yaml")]
    seen = set()
    for pat in pats:
        for path in glob.glob(pat):
            try:
                text = open(path, errors="replace").read()
            except Exception:
                continue
            if "frigate" in path and (
                    os.path.basename(path).startswith("config")
                    or not cams["frigate_config"]):
                cams["frigate_config"] = path
            for m in re.finditer(r"rtsp://([^\s/'\"@]+@)?([^\s/:'\"]+)(?::(\d+))?",
                                 text):
                host = m.group(2)
                port = m.group(3) or "554"
                key = f"{host}:{port}"
                if key not in seen:
                    seen.add(key)
                    cams["sources"].append(
                        {"host": host, "port": int(port),
                         "from": os.path.basename(path)})
    cams["relay_ports"] = [p for p in RELAY_PORTS if p in ports]
    return cams


def services_probe():
    interesting = ("llama", "ollama", "home-assistant", "homeassistant",
                   "frigate", "docker", "mediamtx", "go2rtc", "tailscale",
                   "hermes", "ai-core", "george", "mqtt", "mosquitto")
    found, total = [], 0
    for scope in (["systemctl"], ["systemctl", "--user"]):
        out = _run(scope + ["list-units", "--type=service", "--state=running",
                            "--no-legend", "--no-pager"], timeout=8)
        for line in out.splitlines():
            name = line.split()[0] if line.split() else ""
            if name.endswith(".service"):
                total += 1
                if any(t in name.lower() for t in interesting):
                    found.append({"unit": name,
                                  "scope": "user" if "--user" in scope
                                  else "system"})
    docker = []
    if shutil.which("docker"):
        out = _run(["docker", "ps", "--format", "{{.Names}}\t{{.Image}}"],
                   timeout=6)
        for line in out.splitlines():
            if "\t" in line:
                n, img = line.split("\t", 1)
                docker.append({"name": n, "image": img})
    return {"running_total": total, "interesting": found, "docker": docker}


# --- crawl ----------------------------------------------------------------------

def crawl():
    ports = listening_ports()
    seats = []
    for p in SEAT_PORTS:
        if p in ports:
            seats.append(probe_seat(p))
    net = network_probe(ports)
    f = {"host": platform.node(),
         "os": f"{platform.system()} {platform.release()}",
         "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
         "cpu": cpu_probe(), "ram": ram_probe(), "gpus": gpu_probe(),
         "disk_free_gb": round(shutil.disk_usage(
             os.path.expanduser("~")).free / 1e9),
         "binaries": {"llama-server": bool(shutil.which("llama-server")) or
                      os.path.exists(os.path.expanduser(
                          "~/llama.cpp/build/bin/llama-server")),
                      "ollama": bool(shutil.which("ollama")),
                      "ffmpeg": bool(shutil.which("ffmpeg")),
                      "docker": bool(shutil.which("docker"))},
         "listening_ports": ports, "seats": seats,
         "model_files": model_files(), "network": net,
         "tailscale": tailscale_probe(net), "home_assistant": ha_probe(ports),
         "cameras": camera_probe(ports), "services": services_probe()}
    return f


# --- registry cards (the dashboard collectors' shape) ---------------------------

def cards_for(f):
    cards = []

    def card(name, path, group, kind, function, door=""):
        cards.append({"name": name, "path": path, "group": group,
                      "kind": kind, "function": function, "door": door,
                      "fix": "see survey suggestions", "bytes": 0})

    gpus = f["gpus"]
    gpu_txt = "; ".join(
        f"{g.get('name') or g['vendor']} {g['vram_gb']} GB VRAM"
        for g in gpus) or "no discrete GPU detected"
    card("hardware", "~", "Survey — Hardware", "hardware",
         f"{f['cpu']['model'] or 'CPU'} — {f['cpu']['logical_threads']} "
         f"threads; RAM {round(f['ram']['total_mb'] / 1024, 1)} GB; "
         f"GPU: {gpu_txt}; disk free {f['disk_free_gb']} GB; {f['os']}")
    for s in f["seats"]:
        if s["kind"]:
            card(f"seat :{s['port']} ({s['kind']})", f"127.0.0.1:{s['port']}",
                 "Survey — Seats", "service",
                 f"{s['detail']}; models answering: "
                 f"{', '.join(s['models']) or 'none listed'}",
                 door=f"http://127.0.0.1:{s['port']}")
    for m in f["model_files"]:
        card(m["name"], m["path"], "Survey — Seats", "model",
             f"GGUF model file on disk, {m['size_gb']} GB "
             f"(~{m['params_b']}B class); not necessarily being served")
        cards[-1]["bytes"] = int(m["size_gb"] * 1e9)
    for svc in f["services"]["interesting"]:
        card(svc["unit"], svc["unit"], "Survey — Services", "service",
             f"Running {svc['scope']}-scope systemd service relevant to "
             f"the household-lab pattern")
    for c in f["services"]["docker"]:
        card(f"docker: {c['name']}", c["name"], "Survey — Services",
             "service", f"Running container from image {c['image']}")
    if f["home_assistant"]["present"]:
        card("home-assistant", f"127.0.0.1:{HA_PORT}", "Survey — House",
             "service",
             f"Home Assistant detected ({f['home_assistant']['how']}) — "
             f"the house hub: lights, media players, sensors, calendars",
             door=f"http://127.0.0.1:{HA_PORT}")
    for src in f["cameras"]["sources"]:
        card(f"rtsp source {src['host']}:{src['port']}", src["from"],
             "Survey — House", "config",
             "RTSP camera source named in a local config file "
             "(credentials and path withheld by the survey)")
    ts = f["tailscale"]
    card("network position", "~", "Survey — Network", "hardware",
         f"LAN {f['network']['lan_ip'] or 'unknown'} via gateway "
         f"{f['network']['gateway'] or 'unknown'}; behind NAT: "
         f"{f['network']['behind_nat']}; internet reachable: "
         f"{f['network']['internet']}; Tailscale: {ts['state']}"
         + (f" ({', '.join(ts['ips'])})" if ts["ips"] else ""))
    return cards


# --- suggestions ------------------------------------------------------------------
# Every rule is grounded in the household-lab architecture as specified in
# the AI Core SPEC + census kit: a seats table of llama.cpp-class servers
# (deep seat on :11434, quick/conversation tier beside it), deterministic
# pipes in front of any model, a house pipe through Home Assistant, camera
# pipes over an RTSP relay, and Tailscale + key-based access recommended
# before anything is exposed. No rule reads the user's personal data; a
# finding that is absent produces no suggestion.

def suggest(f):
    out = []

    def sug(sid, title, reason, hookup, priority="medium"):
        out.append({"id": sid, "title": title, "reason": reason,
                    "hookup": hookup, "priority": priority})

    seats = {s["port"]: s for s in f["seats"] if s["kind"]}
    live = {p: s for p, s in seats.items()
            if s["kind"] in ("llama.cpp", "openai-compatible", "ollama")}
    vram = max([g["vram_gb"] for g in f["gpus"]], default=0)
    ram_gb = f["ram"]["total_mb"] / 1024.0
    threads = f["cpu"]["logical_threads"]

    # Seats already serving.
    if 11434 in live:
        s = live[11434]
        sug("seat-deep-11434", "Register :11434 as the deep seat pipe",
            f"A {s['kind']} inference server already answers on :11434 "
            f"({', '.join(s['models']) or 'model list empty'}) — in this "
            f"architecture :11434 is the deep seat's port.",
            "Add a seats-table entry {port: 11434, role: deep} and point "
            "the ask ladder's deep rung at http://127.0.0.1:11434/v1.",
            "high")
    for p, s in sorted(live.items()):
        if p == 11434:
            continue
        role = "embeddings organ" if p == 8094 else "conversation (quick) tier seat"
        if p == 8094:
            sug("seat-embed-8094", "Register :8094 as the embeddings organ",
                "An inference server answers on :8094, the embedding "
                "organ's port in this architecture — semantic indexing "
                "rides on it.",
                "Add a seats-table entry {port: 8094, role: embed} and "
                "point the semantic indexer at http://127.0.0.1:8094/v1.",
                "medium")
        else:
            sug(f"seat-conv-{p}", f"Register :{p} as a {role} pipe",
                f"A {s['kind']} inference server answers on :{p} "
                f"({', '.join(s['models']) or 'model list empty'}) — a "
                f"serving model beside the deep seat is the quick tier.",
                f"Add a seats-table entry {{port: {p}, role: quick}} and "
                f"point the ask ladder's quick rung at "
                f"http://127.0.0.1:{p}/v1.", "medium")
    for p, s in sorted(seats.items()):
        if s["kind"] == "ollama":
            sug(f"seat-ollama-{p}", f"Note the Ollama server on :{p}",
                "Ollama is serving here. This architecture's seats are "
                "llama.cpp-class servers described in one seats table; "
                "Ollama can be registered through its OpenAI-compatible "
                "endpoint, but the pattern's tooling (seat swaps, health "
                "probes) is written against llama.cpp.",
                "Either register it as a seat via its /v1 endpoint, or "
                "plan the move to a llama.cpp seat when the stack is "
                "built out.", "low")

    # Models on disk but nothing serving them.
    if not live and f["model_files"]:
        best = max(f["model_files"], key=lambda m: m["params_b"])
        sug("seat-serve-model", "Serve the largest on-disk model as a seat",
            f"{len(f['model_files'])} GGUF model file(s) are on disk but "
            f"no inference server answers — the largest, "
            f"{best['name']} (~{best['params_b']}B class), is the natural "
            f"first seat.",
            "Install/point llama.cpp's llama-server at that file on "
            ":11434, then register it in the seats table.", "high")

    # Hardware-class tier expectations (census calibration, stated plainly).
    if vram >= 16:
        sug("tier-gpu-deep", "GPU class: deep tier resident is realistic",
            f"{vram} GB of VRAM fits a deep-class (9–14B Q4) model with "
            f"room for its context cache, plus a conversation seat.",
            "Seat the deep model on the GPU (pinned) and the "
            "conversation model beside it; keep both in the seats table.",
            "medium")
    elif vram >= 8:
        sug("tier-gpu-8gb", "GPU class: conversation tier resident, deep on-demand",
            f"{vram} GB of VRAM (the 8 GB class) fits a conversation-class "
            f"model resident; a deep-class model fits only by evicting it, "
            f"so deep work is an announced on-demand seat swap.",
            "Pin the conversation model on the GPU; register the deep "
            "model as on-demand with its load time announced, never "
            "silent.", "medium")
    elif vram >= 4:
        sug("tier-gpu-small", "GPU class: small conversation models only",
            f"{vram} GB of VRAM fits small (≤4B) conversation models; "
            f"anything larger rides the CPU or loads on demand.",
            "Seat a ≤4B model on the GPU; expect deep questions to fall "
            "to CPU/on-demand and label them so.", "low")
    elif not live:
        if ram_gb >= 16 and threads >= 4:
            sug("tier-cpu", "No GPU: CPU conversation tier is realistic",
                f"{threads} threads and {round(ram_gb)} GB RAM seat a "
                f"conversation-class (≤7B Q4) model on CPU at "
                f"conversational-to-deliberate latency; deep work is "
                f"on-demand and announced.",
                "Serve a ≤7B Q4 GGUF with llama-server on CPU threads; "
                "set the expectation table's latency class from the "
                "census before promising speed.", "medium")
        else:
            sug("tier-floor", "Script floor carries this machine",
                f"No GPU, {threads} threads, {round(ram_gb)} GB RAM — "
                f"below the class where a local model answers honestly. "
                f"The deterministic script floor (pipes, lookups, web "
                f"search) is this machine's tier, and it never goes to "
                f"zero.",
                "Build the pipe/router layer first; add a model seat "
                "only when the hardware class changes.", "medium")

    # House hub.
    if f["home_assistant"]["present"]:
        sug("house-ha-pipe", "Build the house pipe on Home Assistant",
            f"Home Assistant is present ({f['home_assistant']['how']}) — "
            f"it is the one hub that already knows the lights, media "
            f"players, sensors and calendars.",
            "Create a long-lived access token in HA, store it "
            "server-side only (mode 600), and route lights / announce / "
            "media pipes through its API — the browser never holds the "
            "token.", "high")

    # Cameras / relay.
    if f["cameras"]["sources"] or f["cameras"]["relay_ports"]:
        bits = []
        if f["cameras"]["sources"]:
            bits.append(f"{len(f['cameras']['sources'])} RTSP source(s) "
                        f"named in local config")
        if f["cameras"]["relay_ports"]:
            bits.append("relay port(s) listening: " + ", ".join(
                str(p) for p in f["cameras"]["relay_ports"]))
        sug("house-camera-pipes", "Build camera pipes over the RTSP sources",
            "; ".join(bits) + " — the pattern's camera pipes (snapshot, "
            "clip search, two-surface state: network reachability AND "
            "stream state, each graded separately) ride on these.",
            "Point the snapshot/clip-search pipes at the relay paths; "
            "record camera state from both surfaces before calling a "
            "camera up or down.", "medium")

    # Tailscale — recommended before anything is exposed.
    ts = f["tailscale"]
    if ts["state"] in ("Running",) or ts["ips"]:
        sug("net-tailnet-up", "Tailscale is up — bind services to the tailnet",
            f"Tailscale reports {ts['state']} with tailnet address(es) "
            f"{', '.join(ts['ips'])} — the dashboard and mirrors can be "
            f"reachable anywhere without opening a public port.",
            "Bind the dashboard to the tailnet address, keep writes on "
            "the primary machine only, and let mirrors serve read-only "
            "over the tailnet.", "medium")
    elif ts["binary"] or ts["state"] == "interface-up":
        sug("net-tailnet-login", "Finish the Tailscale login (key-based)",
            "Tailscale is installed but not reporting a running tailnet "
            "connection — a half-joined node is not reachable and not "
            "protected.",
            "Run: tailscale up (with an auth key for unattended nodes), "
            "then confirm `tailscale status` shows this machine before "
            "binding anything to it.", "high")
    else:
        sug("net-tailnet-install",
            "Recommend: install Tailscale + key-based access before "
            "exposing anything",
            "No Tailscale on this machine. The dashboard and seats are "
            "about to be services other machines reach; on a bare LAN "
            "that means open ports, and over the internet it means "
            "public exposure. A tailnet gives every node a private "
            "address and key-based identity first.",
            "Install Tailscale, join with an auth key (SSH key access "
            "for the nodes), confirm `tailscale status`, and only then "
            "bind the dashboard/seats to the tailnet address — never "
            "0.0.0.0 on a public interface.", "high")

    if f["network"]["behind_nat"] and not ts["ips"]:
        sug("net-nat-note", "Note: this machine sits behind NAT",
            "Its LAN address is private, so nothing off-LAN can reach it "
            "without either port forwarding (not recommended) or a "
            "tailnet — one more reason the tailnet step comes first.",
            "Do not port-forward the dashboard or seats; use the "
            "tailnet address as the reachable name.", "low")
    return out


# --- output -----------------------------------------------------------------------

def render_html(f, suggestions):
    esc = html.escape
    rows = []
    for c in cards_for(f):
        rows.append(f"<tr><td>{esc(c['group'])}</td><td>{esc(c['name'])}"
                    f"</td><td>{esc(c['function'])}</td></tr>")
    sugs = []
    for s in suggestions:
        sugs.append(f"<li><strong>{esc(s['title'])}</strong> "
                    f"<em>({esc(s['priority'])})</em><br>"
                    f"Why: {esc(s['reason'])}<br>"
                    f"Hookup: {esc(s['hookup'])}</li>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AI Core survey — {esc(f['host'])}</title>
<style>
body {{ font-family: system-ui, sans-serif; font-size: 19px; margin: 2rem;
        max-width: 62rem; line-height: 1.45; }}
h1 {{ font-size: 2rem; }} h2 {{ margin-top: 2rem; }}
table {{ border-collapse: collapse; width: 100%; }}
td {{ border-top: 1px solid #8884; padding: .45rem .6rem;
      vertical-align: top; }}
li {{ margin-bottom: 1rem; }}
code {{ font-size: .92em; }}
</style></head><body>
<h1>AI Core survey — {esc(f['host'])}</h1>
<p>Crawled {esc(f['ts'])} · {esc(f['os'])} · this page is a static
survey bundle (survey.json beside it carries the same findings as data).
Absence is recorded as a finding: a thing the survey did not find is
listed as not found, never assumed.</p>
<h2>What the crawl found</h2>
<table>{''.join(rows)}</table>
<h2>Suggestions — connections and pipes for this machine</h2>
<ul>{''.join(sugs)}</ul>
</body></html>
"""


def main():
    out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv \
        else "."
    f = crawl()
    suggestions = suggest(f)
    bundle = {"generated": "survey.py", "ts": f["ts"], "host": f["host"],
              "findings": f, "cards": cards_for(f),
              "suggestions": suggestions}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "survey.json"), "w") as fh:
        json.dump(bundle, fh, indent=1)
    with open(os.path.join(out_dir, "survey.html"), "w") as fh:
        fh.write(render_html(f, suggestions))
    print(f"survey: {f['host']} — {len(bundle['cards'])} cards, "
          f"{len(suggestions)} suggestions")
    for s in suggestions:
        print(f"  [{s['priority']}] {s['title']}")
    print(f"  seats answering: "
          f"{[(s['port'], s['kind']) for s in f['seats'] if s['kind']]}")
    print(f"  home assistant: {f['home_assistant']}")
    print(f"  tailscale: {f['tailscale']['state']}")


if __name__ == "__main__":
    main()
