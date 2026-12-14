#!/usr/bin/env python3
"""first-boot-test.py — install-time firing test (browsermode3).

Install-time doctrine (design ruling, 2026-12-09): the system is TESTED during
install/first boot — the configured loops/processes actually FIRE
and are checked to populate timely under idle flow. Results land in
/var/lib/aicore/setup-record.json (per-loop pass/fail) and a
human-readable section is appended to /var/lib/aicore/expectations.md.

Checks (each honest — a missing piece records FAIL with its reason,
never a fabricated pass):
  floor_roundtrip  floor.py ask time via the aicore-floor wrapper path
  node_roundtrip   HTTP GET http://127.0.0.1:8099/ (loopback dashboard)
  delta_write_readback  append a delta record under /var/lib/aicore/
                        and read it back byte-identical
  seat_smoke       aicore-seat answers one simple question from
                   weights; answer + timing recorded
Browsermode4 additions:
  audio_diagnostic audio-diag.py ran and recorded the card/sof/UCM
                   facts (the session-side sink verdict lives in
                   audio-state.json and refreshes at login)
  camera_surface   guvcview present + uvcvideo module present; the
                   /dev/video* reality is recorded either way
  peripherals      the install peripheral census (B6): USB, video,
                   audio, bluetooth — lands in the record's
                   "peripherals" section, pass = census written
  microvm_instructions  the Docker Sandboxes launcher + its
                   instructions exist (D15: presented, not silent)
  live_loops       the live-loops service has written its storage
                   record (D14: temp loops run in live mode too)
Final-revision additions (metal gates, 2026-12-14):
  ucm_modes_sink   every UCM file world-readable + the
                   session's sink verdict not Dummy-only
  install_source_verify  on a live boot, the install source
                   (mounted squashfs) read whole, no errors
  image_completeness  /etc/hosts real, hostname real, ssh
                   host keys present
  seat_state_refresh  after a netpull, seat-choice names
                   the model actually seated
  ha_requirement_closure  the HA venv carries the full
                   default_config requirement closure
The run also writes gate-state.json from these checks — this
machine's local gate conditions (the Gate tab's source).
Stdlib only. Always exits 0 — the record is the deliverable, and a
failed check must not wedge first boot.
"""
import json, os, subprocess, sys, time
import urllib.request

STATE = "/var/lib/aicore"
RECORD = os.path.join(STATE, "setup-record.json")
DELTAS = os.path.join(STATE, "deltas")


def run(cmd, timeout=120):
    t0 = time.perf_counter()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode, (r.stdout or "") + (r.stderr or ""), \
            round((time.perf_counter() - t0) * 1000)
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}", \
            round((time.perf_counter() - t0) * 1000)


def check_floor():
    rc, out, ms = run(["/usr/bin/python3", "/usr/libexec/aicore/floor.py",
                       "ask", "time"], timeout=15)
    ok = rc == 0 and '"ok": true' in out
    return {"name": "floor_roundtrip", "pass": bool(ok), "ms": ms,
            "detail": out.strip().splitlines()[-1][:300] if out.strip() else f"rc={rc}"}


def check_node():
    last = ""
    t0 = time.perf_counter()
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8099/",
                                        timeout=3) as r:
                body = r.read(200)
            ms = round((time.perf_counter() - t0) * 1000)
            return {"name": "node_roundtrip", "pass": r.status == 200,
                    "ms": ms, "detail": f"HTTP {r.status}, {len(body)}B head read"}
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            time.sleep(2)
    return {"name": "node_roundtrip", "pass": False,
            "ms": round((time.perf_counter() - t0) * 1000),
            "detail": f"dashboard did not answer on 127.0.0.1:8099 in ~60s: {last}"}


def check_delta():
    os.makedirs(DELTAS, exist_ok=True)
    path = os.path.join(DELTAS, "first-boot.jsonl")
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kind": "first-boot-test", "source": "aicore-firstboot",
           "note": "delta/storage write+readback probe (install-time doctrine)"}
    line = json.dumps(rec)
    t0 = time.perf_counter()
    try:
        with open(path, "a") as f:
            f.write(line + "\n")
        with open(path) as f:
            tail = f.read().strip().splitlines()[-1]
        ok = tail == line
        return {"name": "delta_write_readback", "pass": bool(ok),
                "ms": round((time.perf_counter() - t0) * 1000),
                "detail": f"wrote+read back {len(line)}B at {path}"}
    except Exception as e:
        return {"name": "delta_write_readback", "pass": False,
                "ms": round((time.perf_counter() - t0) * 1000),
                "detail": f"{type(e).__name__}: {e}"}


def check_seat():
    seat = "/usr/local/bin/aicore-seat"
    if not os.path.exists(seat):
        return {"name": "seat_smoke", "pass": False, "ms": 0,
                "detail": "aicore-seat wrapper absent"}
    rc, out, ms = run([seat, "What is 2+2? Answer with just the number."],
                      timeout=300)
    answer = ""
    for ln in out.splitlines():
        if ln.startswith("SEAT_ANSWER:"):
            answer = ln.split(":", 1)[1].strip()
    ok = rc == 0 and bool(answer)
    return {"name": "seat_smoke", "pass": bool(ok), "ms": ms,
            "detail": f"answer={answer[:200]!r}" if ok else
                      f"rc={rc} out_tail={out.strip()[-300:]!r}"}


def check_audio():
    rc, out, ms = run(["/usr/bin/python3",
                       "/usr/libexec/aicore/audio-diag.py"], timeout=60)
    st = {}
    try:
        with open(os.path.join(STATE, "audio-state.json")) as f:
            st = json.load(f)
    except Exception:
        pass
    ok = rc == 0 and bool(st)
    return {"name": "audio_diagnostic", "pass": bool(ok), "ms": ms,
            "detail": f"cards={st.get('cards', [])} "
                      f"named_sink={st.get('named_sink')} "
                      f"verdict={st.get('verdict', '?')}"[:300]}


def check_camera():
    import glob as g
    mods = g.glob("/lib/modules/*/kernel/drivers/media/usb/uvc/"
                  "uvcvideo.ko*")
    devs = sorted(g.glob("/dev/video*"))
    ok = os.path.exists("/usr/bin/guvcview") and bool(mods)
    return {"name": "camera_surface", "pass": bool(ok), "ms": 0,
            "detail": f"guvcview={'yes' if os.path.exists('/usr/bin/guvcview') else 'NO'} "
                      f"uvcvideo_module={'yes' if mods else 'NO'} "
                      f"video_devices={devs or 'none on this boot'}"}


def check_peripherals():
    # D12: the probe tool itself may be absent (usbutils is in
    # the bm6 package list, but the check must never record a
    # raw exception string as the setup record's fact) — an
    # unavailable probe is a recorded capability, not an error.
    import shutil as _sh
    if _sh.which("lsusb"):
        rc, out, ms = run(["lsusb"], timeout=20)
        usb = [ln for ln in out.splitlines() if ln.strip()]
        usb_note = None
    else:
        usb, ms = [], 0
        usb_note = ("lsusb unavailable (usbutils not installed) "
                    "— USB inventory recorded as a capability "
                    "gap, not probed")
    import glob as g
    bt = g.glob("/sys/class/bluetooth/hci*")
    peri = {"usb": usb,
            "video": sorted(g.glob("/dev/video*")),
            "bluetooth_controllers": [os.path.basename(b) for b in bt]}
    if usb_note:
        peri["usb_probe"] = usb_note
    return {"name": "peripherals", "pass": True, "ms": ms,
            "detail": f"usb={len(usb)} video={peri['video']} "
                      f"bt={peri['bluetooth_controllers']}" +
                      (f" ({usb_note})" if usb_note else ""),
            "peripherals": peri}


def check_microvm():
    ok = os.path.exists("/usr/local/bin/aicore-microvm-setup")
    return {"name": "microvm_instructions", "pass": bool(ok), "ms": 0,
            "detail": "Docker Sandboxes launcher present; setup + "
                      "sign-in are the user's steps, presented by "
                      "the launcher (D15)" if ok else
                      "launcher MISSING"}


def check_adjust_permissions():
    # Browsermode5, item 3: the desktop user must be able to
    # write the state aicore-adjust exists to adjust. Proven
    # structurally here (dir root:aicore 2775, loopconfig in
    # group aicore + group-writable, a human user seated in the
    # group); the persona test proves it live as the user.
    import grp, pwd, stat as statmod
    cfg = os.path.join(STATE, "loopconfig.json")
    bits = []
    ok = True
    try:
        st = os.stat(STATE)
        gname = grp.getgrgid(st.st_gid).gr_name
        if gname != "aicore" or not (st.st_mode & statmod.S_IWGRP):
            ok = False
            bits.append(f"state dir group={gname} "
                        f"mode={oct(st.st_mode & 0o7777)}")
        else:
            bits.append("state dir root:aicore group-writable")
    except Exception as e:
        ok = False
        bits.append(f"state dir unreadable: {e}")
    if os.path.exists(cfg):
        try:
            st = os.stat(cfg)
            gname = grp.getgrgid(st.st_gid).gr_name
            if gname != "aicore" or not (st.st_mode & statmod.S_IWGRP):
                ok = False
                bits.append(f"loopconfig group={gname} "
                            f"mode={oct(st.st_mode & 0o7777)}")
            else:
                bits.append("loopconfig group-writable")
        except Exception as e:
            ok = False
            bits.append(f"loopconfig unreadable: {e}")
    seated = []
    for pw in pwd.getpwall():
        if pw.pw_uid >= 1000 and pw.pw_dir.startswith("/home/"):
            try:
                groups = [g.gr_name for g in grp.getgrall()
                          if pw.pw_name in g.gr_mem]
            except Exception:
                groups = []
            if "aicore" in groups:
                seated.append(pw.pw_name)
    if seated:
        bits.append("users seated in aicore group: " +
                    ", ".join(seated))
    else:
        ok = False
        bits.append("no human user is in the aicore group yet")
    return {"name": "adjust_permissions", "pass": bool(ok), "ms": 0,
            "detail": "; ".join(bits)}


def check_ssh_door():
    # Browsermode5, item 1: key-only sshd + a staged
    # authorized_keys in a human home.
    import glob as globmod
    bits = []
    ok = True
    conf = ""
    try:
        conf = open("/etc/ssh/sshd_config.d/60-aicore.conf").read()
    except Exception:
        pass
    if "PasswordAuthentication no" in conf:
        bits.append("sshd key-only drop-in present")
    else:
        ok = False
        bits.append("sshd key-only drop-in MISSING")
    staged = [p for p in globmod.glob("/home/*/.ssh/authorized_keys")]
    if staged:
        bits.append("authorized_keys staged: " + ", ".join(staged))
    else:
        ok = False
        bits.append("no staged authorized_keys in any home")
    return {"name": "ssh_door", "pass": bool(ok), "ms": 0,
            "detail": "; ".join(bits)}


def check_hardware_conformance():
    # the owner's ruling (2026-12-10): initialization like a normal
    # OS — detect the actual hardware first, conform drivers to
    # IT, only then set loops/tiers/paths against it. This check
    # is the battery's first stage for that reason: for every
    # PCI device in the classes the loops depend on (audio,
    # display, network), record the device and the driver the
    # kernel actually bound to it. A present device with NO
    # driver bound is a conformance failure — the machine's
    # hardware was seen but not served — and it is named here
    # rather than discovered later as a dead loop.
    import glob as g
    classes = {"0x04": "audio", "0x03": "display", "0x02": "network"}
    found, unbound = [], []
    for dev in sorted(g.glob("/sys/bus/pci/devices/*")):
        try:
            cls = open(os.path.join(dev, "class")).read().strip()
            ven = open(os.path.join(dev, "vendor")).read().strip()
            did = open(os.path.join(dev, "device")).read().strip()
        except Exception:
            continue
        kind = classes.get(cls[:4])
        if not kind:
            continue
        drv = ""
        try:
            drv = os.path.basename(
                os.readlink(os.path.join(dev, "driver")))
        except Exception:
            drv = ""
        rec = f"{kind} {ven}:{did} driver={drv or 'NONE'}"
        found.append(rec)
        if not drv:
            unbound.append(rec)
    ok = bool(found) and not unbound
    return {"name": "hardware_conformance", "pass": bool(ok),
            "ms": 0,
            "detail": ("detected + driver-bound: " +
                       "; ".join(found) if found else
                       "no audio/display/network PCI devices "
                       "detected") +
                      ("; UNBOUND: " + "; ".join(unbound)
                       if unbound else "")}


def check_live_loops():
    p = os.path.join(STATE, "live-loops", "storage.json")
    for _ in range(10):  # the service starts in parallel; give it a
        if os.path.exists(p):  # short, bounded chance to write
            break
        time.sleep(2)
    ok = os.path.exists(p)
    detail = ""
    if ok:
        try:
            with open(p) as f:
                detail = json.load(f).get("note", "")
        except Exception:
            pass
    return {"name": "live_loops", "pass": bool(ok), "ms": 0,
            "detail": detail or "live-loops storage record absent "
                                "(service may still be starting)"}


def _load_mod(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check_stt_selftest():
    # D1: the offline dictation engine must transcribe the
    # shipped sample with NO key and no network.
    try:
        stt = _load_mod("aicore_stt", "/usr/libexec/aicore/stt.py")
        eng = stt.engine()
        if not eng:
            return {"name": "stt_selftest", "pass": False, "ms": 0,
                    "detail": "no offline STT engine configured "
                              "(stt.json absent or payload "
                              "missing) — D1 not landed"}
        sample = eng.get("sample") or "/usr/share/aicore/stt/sample-jfk.wav"
        text, ms, label = stt.transcribe(sample)
        ok = bool(text) and "ask not" in text.lower()
        return {"name": "stt_selftest", "pass": ok, "ms": ms,
                "detail": f"engine={label} sample transcript: "
                          f"{(text or '')[:90]!r}"}
    except Exception as e:
        return {"name": "stt_selftest", "pass": False, "ms": 0,
                "detail": f"harness error: {type(e).__name__}: {e}"}


def check_transcription_drain():
    # D3: a queued segment must come OUT of the queue as a
    # transcript — enqueue a copy of the sample, run one worker
    # pass, and read the transcript delta back.
    try:
        stt = _load_mod("aicore_stt2", "/usr/libexec/aicore/stt.py")
        eng = stt.engine()
        if not eng:
            return {"name": "transcription_drain", "pass": False,
                    "ms": 0, "detail": "no offline STT engine — "
                                       "the queue cannot drain"}
        sample = eng.get("sample") or "/usr/share/aicore/stt/sample-jfk.wav"
        qdir = os.path.join(STATE, "transcription-queue")
        os.makedirs(qdir, exist_ok=True)
        dst = os.path.join(qdir, "battery-selftest.wav")
        import shutil as _sh
        _sh.copyfile(sample, dst)
        # The worker deliberately skips files younger than 5s
        # (they may still be recording); a battery copy is
        # complete by construction — age it past the guard.
        old = time.time() - 60
        os.utime(dst, (old, old))
        rc, out, ms = run([sys.executable,
                           "/usr/libexec/aicore/transcribe-worker.py",
                           "--once"], timeout=180)
        sidecar = dst + ".txt"
        tlog = os.path.join(STATE, "deltas", "transcripts.jsonl")
        found = ""
        if os.path.exists(tlog):
            for ln in open(tlog).read().splitlines()[-50:]:
                try:
                    rec = json.loads(ln)
                except Exception:
                    continue
                if "battery-selftest" in str(rec.get("segment", "")):
                    found = rec.get("text", "")
        ok = os.path.exists(sidecar) and "ask not" in found.lower()
        return {"name": "transcription_drain", "pass": bool(ok),
                "ms": ms,
                "detail": f"queued segment -> transcript delta: "
                          f"{found[:90]!r} (sidecar "
                          f"{'written' if os.path.exists(sidecar) else 'MISSING'})"}
    except Exception as e:
        return {"name": "transcription_drain", "pass": False,
                "ms": 0,
                "detail": f"harness error: {type(e).__name__}: {e}"}


def check_cpp_conduit_seat():
    # D4: the .cpp conduit is a runnable artifact in-image:
    # binary + source present, the seat table probes, the seat
    # answers on its port, and a launch receipt exists.
    import urllib.request as u
    src = os.path.exists("/usr/share/aicore/cpp-seats/conduit_control.cpp")
    binary = os.path.exists("/usr/share/aicore/cpp-seats/conduit_control")
    table = os.path.join(STATE, "cpp-seats", "seats.json")
    receipts = os.path.join(STATE, "cpp-seats", "seat_receipts.jsonl")
    health = False
    for _ in range(15):
        try:
            with u.urlopen("http://127.0.0.1:11436/health",
                           timeout=3) as r:
                health = r.status == 200
            if health:
                break
        except Exception:
            time.sleep(2)
    ok = src and binary and os.path.exists(table) and health
    return {"name": "cpp_conduit_seat", "pass": bool(ok), "ms": 0,
            "detail": f"source={'yes' if src else 'NO'} "
                      f"binary={'yes' if binary else 'NO'} "
                      f"table={'yes' if os.path.exists(table) else 'NO'} "
                      f"seat_health_11436={'yes' if health else 'NO'} "
                      f"launch_receipt={'yes' if os.path.exists(receipts) else 'pending'}"}


def check_gpu_conformance():
    # D5 / T-D1: conformance.json must carry the graded GPU
    # paths and a stated selection. (A GPU pass itself needs
    # GPU hardware; the rig's honest outcome is cpu-basic
    # selected with the accelerator paths graded + named.)
    # The greeter writes the record under census/; the flat
    # path is the fallback.
    p = os.path.join(STATE, "census", "conformance.json")
    if not os.path.exists(p):
        p = os.path.join(STATE, "conformance.json")
    try:
        with open(p) as f:
            conf = json.load(f)
        raw = conf.get("gpu_paths") or {}
        if isinstance(raw, list):
            paths = {e.get("path"): e for e in raw
                     if isinstance(e, dict)}
        else:
            paths = raw
        sel = conf.get("selected_gpu_path")
        ok = all(k in paths for k in ("rocm", "nvidia",
                                      "cpu-basic")) and bool(sel)
        grades = ", ".join(f"{k}={v.get('state') or v.get('grade')}"
                           for k, v in sorted(paths.items()))
        return {"name": "gpu_conformance", "pass": bool(ok),
                "ms": 0,
                "detail": f"selected={sel} ({grades})"}
    except Exception as e:
        return {"name": "gpu_conformance", "pass": False, "ms": 0,
                "detail": f"conformance.json unreadable: {e}"}


def _wait_http(url, tries=40, delay=3, want=None):
    import urllib.request as u
    last = None
    for _ in range(tries):
        try:
            req = u.Request(url, method="GET")
            with u.urlopen(req, timeout=4) as r:
                last = r.status
        except Exception as e:
            code = getattr(e, "code", None)
            if code is not None:
                last = code
        if last is not None:
            if want is None:
                return last  # any HTTP answer = up
            if last == want:
                return last
            # A non-wanted HTTP answer (e.g. Frigate's 500
            # while its first start settles) is a STARTING
            # state, not the verdict — keep polling.
        time.sleep(delay)
    return last


def check_frigate_active():
    # Expansion spec: Frigate ships installed and ACTIVE on
    # the node. First start includes the one-time docker load,
    # so the check waits (bounded) for the API.
    code = _wait_http("http://127.0.0.1:5000/api/version",
                      tries=80, delay=3, want=200)
    ok = code == 200
    return {"name": "frigate_active", "pass": bool(ok), "ms": 0,
            "detail": "local Frigate API answers on :5000 "
                      f"(version endpoint -> {code})" if ok else
                      "local Frigate API did not answer on :5000 "
                      f"(last={code}) — aicore-frigate.service / "
                      "docker state is the receipt to read"}


def check_model_payload_chain():
    # The owner's correction (2026-12-10): aptitude -> chosen
    # model -> hash verified -> seated, receipted by the
    # netpuller stage. A bundled/fallback mode passes only WITH
    # its reason recorded — silence fails.
    try:
        mp = json.load(open("/var/lib/aicore/payload-stage/"
                            "model-payload.json"))
        if mp.get("mode") == "net-puller":
            ok = mp.get("sha256_verified") is True \
                and os.path.exists(mp.get("seated") or "")
            det = "netpuller: %s seated, hash verified" % \
                (mp.get("chosen") or {}).get("name")
        else:
            ok = bool(mp.get("reason")) \
                and mp.get("seated") == "floor"
            det = "%s: %s" % (mp.get("mode"), mp.get("reason"))
        return {"name": "model_payload_chain", "pass": bool(ok),
                "ms": 0, "detail": det[:200]}
    except Exception as e:
        return {"name": "model_payload_chain", "pass": False,
                "ms": 0, "detail": str(e)[:160]}


def check_ha_active():
    code = _wait_http("http://127.0.0.1:8123/", tries=40, delay=3)
    ok = code is not None
    return {"name": "ha_active", "pass": bool(ok), "ms": 0,
            "detail": "local Home Assistant answers on :8123 "
                      f"(-> {code}; onboarding is the owner's)"
                      if ok else
                      "local Home Assistant did not answer on "
                      ":8123 — aicore-ha.service is the receipt "
                      "to read"}


def check_frigate_loopback():
    # D-2 (2026-12-11): after the install's cameras are set,
    # Frigate loops back — every published port binds
    # 127.0.0.1 only, and the API does NOT answer on the
    # node's own LAN address. (Frigate's :5000 API is
    # unauthenticated by design; loopback is the posture.)
    rc, out, ms = run(["docker", "port", "aicore-frigate"],
                      timeout=30)
    binds = [ln.strip() for ln in out.splitlines() if "->" in ln]
    ok = rc == 0 and len(binds) >= 3 and \
        all("-> 127.0.0.1:" in ln for ln in binds)
    detail = f"docker port bindings: {binds}"
    if ok:
        rc2, ips, _ = run(["hostname", "-I"], timeout=10)
        ip = ips.split()[0] if ips.split() else ""
        if ip:
            try:
                urllib.request.urlopen(
                    f"http://{ip}:5000/api/version", timeout=3)
                ok = False
                detail += f"; BUT the API answered on {ip} — " \
                          f"NOT loopback-only"
            except Exception:
                detail += f"; API refused on LAN address {ip} " \
                          f"(loopback-only confirmed)"
    return {"name": "frigate_loopback", "pass": bool(ok),
            "ms": ms, "detail": detail[:240]}


def check_ha_version():
    # F-2 (bm6 security pass): the shipped HA must be the
    # clean line — >= 2026.12.2 (CVE-2026-33045 + the orjson
    # correction). HA-VERSION.txt is the build hook's own
    # receipt; a fallback line grades NOT-YET here, on its
    # face, never PASS.
    try:
        txt = open("/usr/share/aicore/ha-venv/HA-VERSION.txt") \
            .read().strip()
        first = txt.splitlines()[0].strip()
        ver = tuple(int(x) for x in first.split("."))
        ok = ver >= (2026, 12, 2)
        return {"name": "ha_version", "pass": bool(ok), "ms": 0,
                "detail": f"HA {first} — " +
                          ("clean line (>= 2026.12.2)"
                           if ok else
                           "NOT the clean line: " +
                           txt.replace("\n", "; ")[:160])}
    except Exception as e:
        return {"name": "ha_version", "pass": False, "ms": 0,
                "detail": f"HA-VERSION.txt unreadable: {e}"}


def check_update_window():
    # D-3 (2026-12-11): the reboot window is recorded at
    # install and RENDERED into the unattended-upgrades
    # config; the announcer timer is enabled. Chosen and
    # known, never a surprise.
    try:
        rec = json.load(open(os.path.join(STATE,
                                          "update-window.json")))
        win = rec.get("window", "")
        conf = open("/etc/apt/apt.conf.d/"
                    "52aicore-reboot-window").read()
        ok = win in conf and \
            'Automatic-Reboot "true"' in conf and \
            f'Automatic-Reboot-Time "{win}"' in conf
        rc, out, _ = run(["systemctl", "is-enabled",
                          "aicore-reboot-care.timer"], timeout=15)
        timer = out.strip() == "enabled"
        return {"name": "update_window",
                "pass": bool(ok and timer), "ms": 0,
                "detail": f"window {win} "
                          f"(source={rec.get('source')}), "
                          f"rendered into 52aicore-reboot-window: "
                          f"{ok}, announcer timer enabled: "
                          f"{timer}"}
    except Exception as e:
        return {"name": "update_window", "pass": False, "ms": 0,
                "detail": f"update window not landed: {e}"}


def check_reboot_announcer():
    # D-3 functional test, run against a SYNTHETIC state dir
    # (the real one is never faked): a pending kernel + a
    # window inside the 2-hour lead must produce the
    # announcement record + the delta. The toast outcome is
    # whatever the synthetic run records (no graphical
    # session exists at first-boot time — the record says
    # so; the toast leg itself is graded in the persona
    # walk, where a session exists).
    import tempfile
    td = tempfile.mkdtemp(prefix="aicore-announcer-")
    try:
        lt = time.localtime(time.time() + 3600)
        win = time.strftime("%H:%M", lt)
        with open(os.path.join(td, "update-window.json"),
                  "w") as f:
            json.dump({"window": win, "source": "test"}, f)
        with open(os.path.join(td, "kernel-update-state.json"),
                  "w") as f:
            json.dump({"pending_kernel": "0.0.0-battery-test",
                       "enabled": True}, f)
        env = dict(os.environ, AICORE_STATE=td)
        r = subprocess.run(
            ["/usr/bin/python3",
             "/usr/libexec/aicore/reboot-announcer.py"],
            capture_output=True, text=True, timeout=60, env=env)
        ann = {}
        try:
            ann = json.load(open(os.path.join(
                td, "reboot-announce.json")))
        except Exception:
            pass
        dl = os.path.join(td, "deltas", "reboot.jsonl")
        delta_ok = os.path.exists(dl) and \
            "reboot-announce" in open(dl).read()
        ok = r.returncode == 0 and \
            ann.get("state") == "announced" and delta_ok
        return {"name": "reboot_announcer", "pass": bool(ok),
                "ms": 0,
                "detail": "synthetic pending kernel + window "
                          f"{win} (+1h): announced="
                          f"{ann.get('state')}, delta written="
                          f"{delta_ok}, toast outcome="
                          f"{(ann.get('channels') or {}).get('toast')}"}
    except Exception as e:
        return {"name": "reboot_announcer", "pass": False,
                "ms": 0, "detail": f"announcer test error: {e}"}
    finally:
        import shutil
        shutil.rmtree(td, ignore_errors=True)


def check_test_link():
    # Muse Test Link (the owner's ruling, 2026-12-11): the
    # testing-only door. On a TEST build (this tree's flavor)
    # the machinery must be present and ARMED: the flavor
    # stamp read, the greeter's toggle record written (the
    # default, or the owner's own choice), the unit enabled,
    # the sshd key-only drop-in in place. If Tailscale is
    # already authenticated, the effect leg runs too: the
    # ready endpoint must answer on the tailnet address
    # with its JSON shape and must NOT answer on the LAN
    # address. Before auth — the normal first-boot state,
    # sign-in is the owner's step — the armed state is the
    # grade and the detail says so. On a production build
    # the grade flips: the record must say the door is
    # absent. The full metal flow (Muse's first reach ->
    # the approval card in the owner's app -> SSH) is the
    # owner's metal test, not this battery's claim.
    import importlib.util
    bits = []
    try:
        spec = importlib.util.spec_from_file_location(
            "aicore_test_link", "/usr/libexec/aicore/test-link.py")
        tl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tl)
    except Exception as e:
        return {"name": "test_link", "pass": False, "ms": 0,
                "detail": f"test-link.py unusable: {e}"}
    fl = tl.flavor()
    rec = tl.load()
    if fl["flavor"] == "production":
        ok = bool(rec) and rec.get("mode") == "absent"
        return {"name": "test_link", "pass": bool(ok), "ms": 0,
                "detail": "production build: door absent "
                          "(record mode="
                          f"{rec.get('mode') if rec else None})"}
    ok = True
    if rec is None:
        ok = False
        bits.append("no test-link.json record (greeter "
                    "ensure did not run)")
    elif rec.get("mode") != "testing-with-Muse":
        ok = False
        bits.append(f"record mode={rec.get('mode')}")
    else:
        bits.append(f"toggle recorded: "
                    f"enabled={rec.get('enabled')} "
                    f"(source={rec.get('source')})")
    rc, out, _ = run(["systemctl", "is-enabled",
                      "aicore-testlink.service"], timeout=15)
    if out.strip() != "enabled":
        ok = False
        bits.append("aicore-testlink.service not enabled")
    try:
        conf = open("/etc/ssh/sshd_config.d/60-aicore.conf").read()
        if "PasswordAuthentication no" not in conf:
            ok = False
            bits.append("sshd key-only drop-in weakened/absent")
    except Exception:
        ok = False
        bits.append("sshd key-only drop-in MISSING")
    if rec is not None and not rec.get("enabled"):
        bits.append("owner toggle is OFF — door correctly "
                    "dark; remaining legs skipped")
        return {"name": "test_link", "pass": bool(ok), "ms": 0,
                "detail": "; ".join(bits)[:240]}
    state, ip = tl.tailscale_state()
    if state == "Running" and ip:
        try:
            with urllib.request.urlopen(
                    f"http://{ip}:{fl['port']}/",
                    timeout=4) as r:
                body = json.loads(r.read())
            if body.get("service") == "muse-test-link" and \
                    body.get("ready"):
                bits.append(
                    f"ready endpoint answers on tailnet "
                    f"{ip}:{fl['port']} (build "
                    f"{body.get('build_id')}, dashboard "
                    f"{body.get('dashboard')})")
            else:
                ok = False
                bits.append(f"endpoint on {ip} answered with "
                            f"an unexpected shape")
        except Exception as e:
            ok = False
            bits.append(f"Tailscale Running but the ready "
                        f"endpoint did not answer on "
                        f"{ip}:{fl['port']}: {e}")
        rc2, ips, _ = run(["hostname", "-I"], timeout=10)
        lan = ips.split()[0] if ips.split() else ""
        if lan and lan != ip:
            try:
                urllib.request.urlopen(
                    f"http://{lan}:{fl['port']}/", timeout=3)
                ok = False
                bits.append(f"BUT the endpoint answered on "
                            f"LAN address {lan} — NOT "
                            f"tailnet-only")
            except Exception:
                bits.append(f"endpoint refused on LAN "
                            f"address {lan} (tailnet-only "
                            f"confirmed)")
    else:
        bits.append(f"armed: Tailscale BackendState={state} "
                    f"— the endpoint leg arms when the owner "
                    f"signs in (their step)")
    return {"name": "test_link", "pass": bool(ok), "ms": 0,
            "detail": "; ".join(bits)[:240]}


def check_goose_link():
    # The Goose harness leg (the swap-in build, 2026-12-12).
    # Goose is the conversation leg behind the Ask surface;
    # this check grades its SEATING, the way test_link grades
    # the test door:
    #   * both pinned binaries present, sha256 == PAYLOAD.md;
    #   * `goose --version` runs as the aicore-goose user;
    #   * the rendered config locks the boundary on its face
    #     (approve mode, every forbidden extension disabled,
    #     the bridge the only enabled extension, its
    #     available_tools == the bridge manifest);
    #   * the mediator answers its admin door with the same
    #     manifest (the live tool surface);
    #   * a LIVE ACP session over the socket-activated
    #     service opens (initialize + session/new + a prompt
    #     round-trip), and the mediator's session log shows
    #     it served tools/list with exactly the manifest
    #     names to that session;
    #   * the write boundary proves itself BOTH ways: a
    #     planner_add_reminder call with no approval is HELD
    #     (planner unchanged, proposal recorded), and with a
    #     dashboard-style one-shot approval it EXECUTES
    #     (the probe reminder is then removed again);
    #   * no SKILL.md anywhere in the goose user's world
    #     (Goose's core load_skill tool stays inert).
    # Named residual, stated not smoothed: the model-facing
    # tool list is not enumerable over ACP; the legs above
    # pin it by construction (locked config + the mediator's
    # served list + the dashboard client rejecting any
    # non-bridge permission request at ask time).
    import glob as _glob
    import hashlib
    import importlib.util
    import socket as _socket
    bits = []
    ok = True
    PINS = {
        "goose": "19b040d3e302afc97141b3fb71c22d0f6c79316bf818e18eb"
                 "408e156cfa6a5ae",
        "goose-acp": "99f21597450f5fe51f1f2f91324a78c2a05d699c5121"
                     "5379580ed879a673d4f0"}
    for name, want in PINS.items():
        p = "/usr/lib/aicore/goose/" + name
        try:
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            if h != want:
                ok = False
                bits.append(f"{name} hash MISMATCH")
        except Exception:
            ok = False
            bits.append(f"{name} binary MISSING")
    if ok:
        bits.append("binaries pinned+hashed")
    rc, out, _ = run(["runuser", "-u", "aicore-goose", "--",
                      "/usr/lib/aicore/goose/goose", "--version"],
                     timeout=20)
    if rc == 0 and "1.63.0" in out:
        bits.append("goose runs as aicore-goose")
    else:
        ok = False
        bits.append(f"goose --version as aicore-goose failed "
                    f"(rc={rc})")
    # the bridge manifest is the single source for the tool set
    manifest_names = []
    try:
        spec = importlib.util.spec_from_file_location(
            "aicore_goose_bridge",
            "/usr/libexec/aicore/aicore-goose-bridge.py")
        gb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gb)
        manifest_names = [t["name"] for t in gb.manifest()]
    except Exception as e:
        ok = False
        bits.append(f"bridge manifest unreadable: {e}")
    # config on its face
    cfg_path = "/var/lib/aicore/goose/config/goose/config.yaml"
    try:
        cfg = open(cfg_path).read()
        if "GOOSE_MODE: approve" not in cfg:
            ok = False
            bits.append("config GOOSE_MODE is not approve")
        for name in gb.FORBIDDEN:
            if (("%s: {type:" % name) not in cfg) or \
                    (("%s, enabled: false" % name) not in cfg):
                ok = False
                bits.append(f"config does not disable {name}")
        if "name: aicore" not in cfg or "enabled: true" not in cfg:
            ok = False
            bits.append("config bridge extension not enabled")
        for t in manifest_names:
            if t not in cfg:
                ok = False
                bits.append(f"config available_tools lacks {t}")
        if ok:
            bits.append("config locked (approve, forbidden off, "
                        "bridge only)")
    except Exception:
        ok = False
        bits.append("goose config.yaml MISSING")

    def sock_rpc(path, obj, timeout=15):
        s = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(path)
        s.sendall((json.dumps(obj) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
        s.close()
        return json.loads(buf.decode() or "{}")

    ADMIN = "/run/aicore/goose-admin.sock"
    BRIDGE = "/run/aicore-goose-bridge/goose-bridge.sock"
    status = {}
    try:
        status = sock_rpc(ADMIN, {"method": "aicore/status"})
        if status.get("tools") != manifest_names:
            ok = False
            bits.append("mediator tool list != manifest")
        else:
            bits.append("mediator live, manifest served")
    except Exception as e:
        ok = False
        bits.append(f"mediator admin door silent: {e}")
    # write boundary, both directions, over the bridge socket
    planner_path = os.path.join(STATE, "planner.json")
    before = ""
    try:
        before = open(planner_path).read()
    except Exception:
        before = ""
    probe_text = "battery goose_link probe reminder"
    try:
        r1 = sock_rpc(BRIDGE, {
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "planner_add_reminder",
                       "arguments": {"text": probe_text,
                                     "due": ""}}})
        held_txt = ((r1.get("result") or {}).get("content")
                    or [{}])[0].get("text", "")
        after = ""
        try:
            after = open(planner_path).read()
        except Exception:
            after = ""
        if "Held by the AI Core mediator" in held_txt and \
                after == before:
            bits.append("write HELD without approval")
        else:
            ok = False
            bits.append("write without approval was NOT held "
                        "cleanly")
        sock_rpc(ADMIN, {"method": "aicore/approve",
                         "params": {
                             "tools": ["planner_add_reminder"],
                             "ttl_s": 120}})
        r2 = sock_rpc(BRIDGE, {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "planner_add_reminder",
                       "arguments": {"text": probe_text,
                                     "due": ""}}})
        exec_txt = ((r2.get("result") or {}).get("content")
                    or [{}])[0].get("text", "")
        pl = {}
        try:
            pl = json.load(open(planner_path))
        except Exception:
            pl = {}
        rems = pl.get("reminders", [])
        if probe_text in exec_txt and \
                any(r.get("text") == probe_text for r in rems):
            bits.append("write EXECUTED with one-shot approval")
            # leave no probe residue in the owner's planner
            pl["reminders"] = [r for r in rems
                               if r.get("text") != probe_text]
            with open(planner_path, "w") as f:
                json.dump(pl, f, indent=1)
        else:
            ok = False
            bits.append("approved write did NOT execute")
    except Exception as e:
        ok = False
        bits.append(f"write probe error: {e}")
    # live ACP session over the socket-activated service
    log_path = os.path.join(STATE, "goose",
                            "bridge-sessions.jsonl")
    log_before = 0
    try:
        log_before = os.path.getsize(log_path)
    except Exception:
        log_before = 0
    try:
        s = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        s.settimeout(120)
        s.connect("/run/aicore-goose.sock")
        f = s.makefile("rwb", buffering=0)

        def send(o):
            f.write((json.dumps(o) + "\n").encode())

        def read_until(mid, budget_s):
            deadline = time.time() + budget_s
            while time.time() < deadline:
                line = f.readline()
                if not line:
                    raise ConnectionError("acp closed")
                m = json.loads(line)
                if m.get("method") == \
                        "session/request_permission" and \
                        "id" in m:
                    tc = (m.get("params") or {}).get(
                        "toolCall") or {}
                    title = tc.get("title") or ""
                    want = "allow_once" if title.startswith(
                        "aicore:") else "reject_once"
                    pick = None
                    for o in (m.get("params") or {}).get(
                            "options") or []:
                        if o.get("kind") == want:
                            pick = o.get("optionId")
                            break
                    send({"jsonrpc": "2.0", "id": m["id"],
                          "result": {"outcome": {
                              "outcome": "selected",
                              "optionId": pick}}})
                    continue
                if "id" in m and m.get("id") == mid and \
                        ("result" in m or "error" in m):
                    return m
            raise TimeoutError("acp call")

        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": 1,
                         "clientCapabilities": {
                             "fs": {"readTextFile": False,
                                    "writeTextFile": False},
                             "terminal": False},
                         "clientInfo": {
                             "name": "aicore-battery",
                             "version": "1.0"}}})
        r = read_until(1, 30)
        if "result" not in r:
            raise RuntimeError("initialize refused")
        send({"jsonrpc": "2.0", "id": 2, "method": "session/new",
              "params": {"cwd": "/var/lib/aicore/goose/data",
                         "mcpServers": []}})
        r = read_until(2, 60)
        sid = (r.get("result") or {}).get("sessionId")
        if not sid:
            raise RuntimeError("no session")
        send({"jsonrpc": "2.0", "id": 3,
              "method": "session/prompt",
              "params": {"sessionId": sid,
                         "prompt": [{"type": "text",
                                     "text": "Say hello in "
                                             "one short "
                                             "sentence."}]}})
        r = read_until(3, 240)
        if (r.get("result") or {}).get("stopReason"):
            bits.append("live ACP session round-tripped")
        else:
            ok = False
            bits.append("ACP prompt gave no stopReason")
        s.close()
    except Exception as e:
        ok = False
        bits.append(f"live ACP leg failed: "
                    f"{type(e).__name__}: {e}")
    # the mediator must have served tools/list == manifest to
    # that session
    try:
        with open(log_path) as fh:
            fh.seek(log_before)
            new = fh.read()
        served = []
        for ln in new.splitlines():
            try:
                d = json.loads(ln)
            except Exception:
                continue
            if d.get("event") == "tools/list":
                served = d.get("tools") or []
        if served == manifest_names:
            bits.append("mediator served exactly the manifest "
                        "to the live session")
        else:
            ok = False
            bits.append(f"tools/list served {served} != "
                        f"manifest")
    except Exception as e:
        ok = False
        bits.append(f"bridge session log unreadable: {e}")
    skills = _glob.glob("/var/lib/aicore/goose/**/SKILL.md",
                        recursive=True)
    if skills:
        ok = False
        bits.append(f"SKILL.md present in the goose world: "
                    f"{skills[:2]}")
    else:
        bits.append("no skills in the goose world "
                    "(load_skill inert)")
    return {"name": "goose_link", "pass": bool(ok), "ms": 0,
            "detail": "; ".join(bits)[:400]}


def check_apt_sources():
    # Kernel patch path, source leg (respin fix, 2026-12-12): the
    # installer left the respin's first rig install with ONLY the
    # cdrom line -- no network source, a dead update path under a
    # healthy-looking state file. PASS iff apt's configuration
    # carries at least one network (http/https) source AND a
    # security suite; the greeter's stage (0) writes the stock
    # source when none exists, and its record is cited here.
    import glob as _glob
    import re as _re
    suites = []
    net = False
    files = ["/etc/apt/sources.list"] + sorted(
        _glob.glob("/etc/apt/sources.list.d/*"))
    for f in files:
        try:
            lines = open(f).read().splitlines()
        except Exception:
            continue
        for ln in lines:
            ln = ln.strip()
            if ln.startswith("#"):
                continue
            m = _re.match(r"deb(\s+\[[^]]*\])?\s+https?://\S+\s+(\S+)",
                          ln)
            if m:
                net = True
                suites.append(m.group(1))
            if ln.startswith("URIs:") and "http" in ln:
                net = True
            if ln.startswith("Suites:"):
                suites.extend(ln.split(":", 1)[1].split())
    sec = any("security" in x for x in suites)
    rec = ""
    try:
        d = json.load(open(os.path.join(STATE, "apt-sources.json")))
        rec = (f"greeter: wrote={d.get('wrote_sources')} "
               f"cdrom_commented={d.get('commented_cdrom')}")
    except Exception:
        rec = "greeter record absent"
    ok = bool(net and sec)
    return {"name": "apt_sources", "pass": ok, "ms": 0,
            "detail": (f"network_source={net} security_suite={sec} "
                       f"suites={sorted(set(suites))}; {rec}")[:240]}


def check_ucm_modes_sink():
    # Final-revision gates 2/18 (metal, 2026-12-14): the board
    # UCM set /usr/share/alsa/ucm2/Intel/sof-rt5682 shipped
    # 0640 root:root. WirePlumber runs as the session user,
    # could not open the profile, and PipeWire fell back to
    # Dummy Output while every root-side probe looked healthy.
    # The battery therefore audits MODES (whoever runs it, the
    # modes are the defect — a root-side `alsaucm listcards`
    # reads 0640 root files happily and would chirp a false
    # pass) and takes the sink verdict from audio-state.json,
    # whose session-stage run is the authority. NOT-APPLICABLE
    # follows the peripherals precedent: a machine with no
    # audio hardware does not fail the battery for hardware it
    # does not have — the detail names it instead.
    import stat as statmod
    cards = []
    try:
        for ln in open("/proc/asound/cards").read().splitlines():
            if "[" in ln and "]" in ln:
                cards.append(ln.strip()[:60])
    except Exception:
        pass
    ucm_root = "/usr/share/alsa/ucm2"
    violations, audited = [], 0
    if os.path.isdir(ucm_root):
        for root, _dirs, files in os.walk(ucm_root):
            for fn in files:
                p = os.path.join(root, fn)
                try:
                    audited += 1
                    if not (os.stat(p).st_mode & statmod.S_IROTH):
                        violations.append(p)
                except Exception:
                    pass
    st = {}
    try:
        with open(os.path.join(STATE, "audio-state.json")) as f:
            st = json.load(f)
    except Exception:
        pass
    if not cards and not os.path.isdir(ucm_root):
        return {"name": "ucm_modes_sink", "pass": True, "ms": 0,
                "detail": "NOT-APPLICABLE: no ALSA cards and no "
                          "UCM tree on this machine"}
    bits, ok = [], True
    if violations:
        ok = False
        bits.append(f"{len(violations)} UCM files NOT "
                    f"world-readable (the 2026-12-14 silent-audio "
                    f"defect): " + ", ".join(violations[:4]))
    elif audited:
        bits.append(f"UCM modes clean ({audited} files audited)")
    if cards:
        bits.append(f"cards={len(cards)}")
        if st.get("named_sink"):
            bits.append("session verdict: " +
                        str(st.get("verdict", "named sink"))[:80])
        elif st.get("dummy_only"):
            ok = False
            bits.append("session verdict: DUMMY ONLY — no real "
                        "sink (the browsermode3 failure)")
        else:
            ok = False
            bits.append("session sink verdict unconfirmed "
                        "(audio-state.json names no sink; "
                        f"verdict={st.get('verdict', 'absent')})")
    else:
        bits.append("no ALSA cards this boot (modes leg only)")
    return {"name": "ucm_modes_sink", "pass": bool(ok), "ms": 0,
            "detail": "; ".join(bits)[:300]}


def check_install_source_verify():
    # Final-revision gate 10/18 (metal, 2026-12-13): the stick
    # carried a corrupt dd write; partitioning wiped the prior
    # OS and only THEN did the base install discover the
    # source was unreadable. The source is verified — full
    # decompress — BEFORE it is trusted: at build time (the
    # build script extracts the built squashfs whole) and in
    # the installer before partitioning. THIS check is the
    # in-guest leg: on a LIVE boot the install source is the
    # mounted squashfs under our feet, and the battery reads
    # every file in it whole — a corrupt block fails the read
    # here, in the session, before any install starts. On an
    # installed system the source is gone; the check is
    # NOT-APPLICABLE and says where the gate lives instead.
    roots = ["/lib/live/mount/root",
             "/run/archiso/airootfs"]
    import glob as g
    roots += sorted(d for d in
                    g.glob("/run/live/rootfs/*")
                    if os.path.isdir(d))
    root = next((p for p in roots if os.path.isdir(p)), None)
    if root:
        files = nbytes = 0
        bad = ""
        t0 = time.perf_counter()
        for dirpath, _dirs, fnames in os.walk(root):
            for fn in fnames:
                p = os.path.join(dirpath, fn)
                try:
                    with open(p, "rb") as f:
                        while True:
                            chunk = f.read(1 << 20)
                            if not chunk:
                                break
                            nbytes += len(chunk)
                    files += 1
                except Exception as e:
                    bad = f"{p}: {type(e).__name__}: {e}"
                    break
            if bad:
                break
        ms = round((time.perf_counter() - t0) * 1000)
        if bad:
            return {"name": "install_source_verify",
                    "pass": False, "ms": ms,
                    "detail": ("live source read FAILED at " +
                               bad)[:300]}
        return {"name": "install_source_verify", "pass": True,
                "ms": ms,
                "detail": f"live source fully read: {files} "
                          f"files, {nbytes} B decompressed "
                          f"from {root} with no read error"}
    imgs = (g.glob("/run/live/medium/live/*.squashfs") +
            g.glob("/run/archiso/bootmnt/**/airootfs.sfs",
                   recursive=True))
    if imgs:
        return {"name": "install_source_verify", "pass": False,
                "ms": 0,
                "detail": "live source present at " + imgs[0] +
                          " but not mounted at a known root — "
                          "unverified in-guest; the installer "
                          "must verify it before partitioning "
                          "(final-revision gate 10)"}
    return {"name": "install_source_verify", "pass": True,
            "ms": 0,
            "detail": "NOT-APPLICABLE on an installed system: "
                      "the install source is not present "
                      "in-guest; the full-decompress gate "
                      "lives at build time and in the "
                      "installer before partitioning "
                      "(final-revision gate 10)"}


def check_image_completeness():
    # Final-revision gate 20 (metal, 2026-12-14): the image
    # shipped a 0-BYTE /etc/hosts, the placeholder hostname
    # localhost.localdomain, and ZERO ssh host keys (sshd -t:
    # "no hostkeys available" — the OS sshd could never start
    # until hand-fixed on the metal). d-i creates all three on
    # a stock install; a live-build image must create them
    # in-image or at first boot. Presence is the gate: hosts
    # non-empty with a localhost mapping and the hostname
    # resolvable from it, a real hostname, >= 1 host key.
    import glob as g
    bits, ok = [], True
    hosts_txt = None
    try:
        hosts_txt = open("/etc/hosts").read()
    except Exception as e:
        ok = False
        bits.append(f"/etc/hosts unreadable: {e}")
    nodename = os.uname().nodename
    if hosts_txt is not None:
        if not hosts_txt.strip():
            ok = False
            bits.append("/etc/hosts is EMPTY (0 bytes — the "
                        "2026-12-14 metal defect)")
        else:
            has_local = any(
                ln.split()[:1] == ["127.0.0.1"] and
                "localhost" in ln.split()[1:]
                for ln in hosts_txt.splitlines()
                if ln.strip() and not ln.startswith("#"))
            if has_local:
                bits.append("/etc/hosts non-empty, localhost "
                            "mapped")
            else:
                ok = False
                bits.append("/etc/hosts has no 127.0.0.1 "
                            "localhost mapping")
            if nodename and nodename not in hosts_txt:
                ok = False
                bits.append(f"hostname {nodename!r} not in "
                            f"/etc/hosts (sudo's 'unable to "
                            f"resolve host' warning)")
    if nodename in ("", "localhost", "localhost.localdomain"):
        ok = False
        bits.append(f"hostname is the placeholder "
                    f"{nodename!r}")
    else:
        bits.append(f"hostname={nodename}")
    keys = [p for p in g.glob("/etc/ssh/ssh_host_*_key")
            if not p.endswith(".pub")]
    if keys:
        types = sorted(os.path.basename(p).replace(
            "ssh_host_", "").replace("_key", "") for p in keys)
        bits.append(f"ssh host keys present: {types}")
    else:
        ok = False
        bits.append("ZERO ssh host keys — sshd can never "
                    "start (the 2026-12-14 metal defect)")
    return {"name": "image_completeness", "pass": bool(ok),
            "ms": 0, "detail": "; ".join(bits)[:300]}


def check_seat_state_refresh():
    # Final-revision gate 7 sub-gate (metal, 2026-12-14): the
    # net-puller landed Qwen2.5-3B (hash-verified) and both
    # servers serve it, but seat-choice.json was never
    # rewritten after the pull — it still describes the
    # bundled 0.5B floor, and the surfaces that read it told
    # the owner the seat was "bundled". Post-pull state
    # refresh is part of the pull: after a netpull the seat
    # record must NAME the model actually seated, and the
    # seat symlink must resolve to the seated file.
    try:
        mp = json.load(open("/var/lib/aicore/payload-stage/"
                            "model-payload.json"))
    except Exception as e:
        return {"name": "seat_state_refresh", "pass": False,
                "ms": 0,
                "detail": f"model-payload.json unreadable: {e}"}
    sc_txt = ""
    try:
        sc_txt = open(os.path.join(
            STATE, "seat-choice.json")).read()
    except Exception:
        pass
    mode = mp.get("mode", "")
    if mode == "net-puller":
        chosen = mp.get("chosen") or {}
        name = chosen.get("name", "")
        fname = chosen.get("file", "")
        seated = mp.get("seated") or ""
        bits, ok = [], True
        if (name and name in sc_txt) or \
                (fname and fname in sc_txt):
            bits.append("seat-choice.json names the pulled "
                        "model")
        else:
            ok = False
            bits.append("seat-choice.json does NOT name the "
                        "pulled model — the record still "
                        "describes the pre-pull state (the "
                        "2026-12-14 stale-label defect)")
        link = "/usr/share/aicore/seat/model.gguf"
        if os.path.lexists(link):
            real = os.path.realpath(link)
            if seated and real == seated:
                bits.append("seat symlink resolves to the "
                            "seated file")
            else:
                ok = False
                bits.append(f"seat symlink resolves to "
                            f"{real}, payload record seats "
                            f"{seated}")
        else:
            bits.append("no seat symlink at the shared-layer "
                        "path (record leg graded alone)")
        return {"name": "seat_state_refresh",
                "pass": bool(ok), "ms": 0,
                "detail": "; ".join(bits)[:300]}
    # bundled / fallback: seat-choice IS the pre-pull record
    # by design; grade that the two records do not disagree.
    ok = bool(sc_txt) and mp.get("seated") == "floor"
    return {"name": "seat_state_refresh", "pass": bool(ok),
            "ms": 0,
            "detail": (f"mode={mode}: floor seated; "
                       f"seat-choice present={bool(sc_txt)} — "
                       f"records consistent" if ok else
                       f"mode={mode}: seat-choice "
                       f"present={bool(sc_txt)}, payload "
                       f"seated={mp.get('seated')!r} — records "
                       f"disagree")}


def check_ha_requirement_closure():
    # Final-revision gate 14 (metal, 2026-12-14): HA core
    # answered while its UI 404'd — home-assistant-frontend
    # was never in the read-only venv and HA cannot
    # self-install into it; behind it, default_config's lazy
    # tail (PyTurboJPEG + its native lib, the matter set) was
    # missing too, so HA-internal camera/stream/matter would
    # fail setup forever. The build must ship the full
    # default_config requirement closure at HA's pins — or
    # trim default_config to what ships; if a future build
    # trims, this list is trimmed in the same commit.
    # Presence is graded from the venv's own dist-info (the
    # receipts pip wrote), plus the native turbojpeg library
    # PyTurboJPEG dlopens.
    import ctypes.util, glob as g, re as _re
    venv = "/usr/share/aicore/ha-venv"
    want = ["home-assistant-frontend", "openai",
            "aiohasupervisor", "file-read-backwards",
            "infrared-protocols", "rf-protocols",
            "androidtvremote2", "pyturbojpeg",
            "matter-python-client", "matter-ble-proxy"]
    have = set()
    for d in g.glob(os.path.join(
            venv, "lib", "python*", "site-packages",
            "*.dist-info")):
        base = os.path.basename(d)[:-len(".dist-info")]
        have.add(_re.sub(r"[-_]+", "-",
                         base.rsplit("-", 1)[0]).lower())
    if not have:
        return {"name": "ha_requirement_closure",
                "pass": False, "ms": 0,
                "detail": "no dist-info under " + venv +
                          " — the HA venv is absent or not a "
                          "venv (HA ships by doctrine; absence "
                          "fails)"}
    missing = [w for w in want if w not in have]
    bits = []
    if missing:
        bits.append("missing from the venv: " +
                    ", ".join(missing))
    lib = ctypes.util.find_library("turbojpeg")
    if "pyturbojpeg" in have and not lib:
        bits.append("PyTurboJPEG present but native "
                    "libturbojpeg not found (camera/stream "
                    "still fails)")
    ok = not bits
    if ok:
        bits.append(f"full default_config closure present "
                    f"({len(want)} distributions; native "
                    f"libturbojpeg: {lib})")
    return {"name": "ha_requirement_closure",
            "pass": bool(ok), "ms": 0,
            "detail": "; ".join(bits)[:300]}


def main():
    os.makedirs(STATE, exist_ok=True)
    checks = []
    for fn in (check_hardware_conformance,
               check_floor, check_node, check_delta, check_seat,
               check_audio, check_camera, check_peripherals,
               check_microvm, check_live_loops,
               check_adjust_permissions, check_ssh_door,
               check_stt_selftest, check_transcription_drain,
               check_cpp_conduit_seat, check_gpu_conformance,
               check_model_payload_chain,
               check_frigate_active, check_ha_active,
               check_frigate_loopback, check_ha_version,
               check_update_window, check_reboot_announcer,
               check_test_link, check_goose_link,
               check_apt_sources,
               check_ucm_modes_sink,
               check_install_source_verify,
               check_image_completeness,
               check_seat_state_refresh,
               check_ha_requirement_closure):
        try:
            checks.append(fn())
        except Exception as e:
            checks.append({"name": fn.__name__, "pass": False, "ms": 0,
                           "detail": f"harness error: {type(e).__name__}: {e}"})
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "host": os.uname().nodename,
              "overall_pass": all(c["pass"] for c in checks),
              "checks": checks}
    for c in checks:
        if "peripherals" in c:
            record["peripherals"] = c.pop("peripherals")
    with open(RECORD, "w") as f:
        json.dump(record, f, indent=1)
    # gate-state.json — this machine's local gate conditions, from
    # these very checks (the Gate tab + dashboard read it).
    conds = []
    for i, c in enumerate(checks, 1):
        conds.append({"n": i,
                      "state": "met" if c["pass"] else "pending",
                      "title": f"First-boot check: {c['name']}",
                      "evidence": f"{c['detail']} ({c['ms']} ms)"})
    conds.append({"n": len(conds) + 1, "state": "not_started",
                  "title": "Phase 7 gate — an upstream project gate",
                  "evidence": "the repo-push gate is decided upstream "
                              "of this node; this standalone node keeps "
                              "no copy and invents none"})
    gate = {"updated": record["ts"], "conditions": conds}
    with open(os.path.join(STATE, "gate-state.json"), "w") as f:
        json.dump(gate, f, indent=1)
    exp = os.path.join(STATE, "expectations.md")
    try:
        with open(exp, "a") as f:
            f.write("\n## First-boot test (install-time doctrine)\n\n")
            f.write(f"- run: {record['ts']} on {record['host']}\n")
            for c in checks:
                f.write(f"- {'PASS' if c['pass'] else 'FAIL'} "
                        f"{c['name']} ({c['ms']} ms) — {c['detail']}\n")
            f.write(f"- overall: {'PASS' if record['overall_pass'] else 'FAIL'}\n")
    except Exception:
        pass
    print(f"FIRSTBOOT_RECORD {'PASS' if record['overall_pass'] else 'FAIL'} "
          f"-> {RECORD}")
    for c in checks:
        print(f"  {'PASS' if c['pass'] else 'FAIL'} {c['name']} {c['ms']}ms {c['detail']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
