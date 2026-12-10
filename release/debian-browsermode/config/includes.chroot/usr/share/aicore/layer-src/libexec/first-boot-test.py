#!/usr/bin/env python3
"""first-boot-test.py — install-time firing test (browsermode3).

Install-time doctrine (Zak, 2026-12-09): the system is TESTED during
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
    rc, out, ms = run(["lsusb"], timeout=20)
    usb = [ln for ln in out.splitlines() if ln.strip()]
    import glob as g
    bt = g.glob("/sys/class/bluetooth/hci*")
    peri = {"usb": usb,
            "video": sorted(g.glob("/dev/video*")),
            "bluetooth_controllers": [os.path.basename(b) for b in bt]}
    return {"name": "peripherals", "pass": True, "ms": ms,
            "detail": f"usb={len(usb)} video={peri['video']} "
                      f"bt={peri['bluetooth_controllers']}",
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
    # Zak's ruling (2026-12-10): initialization like a normal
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


def main():
    os.makedirs(STATE, exist_ok=True)
    checks = []
    for fn in (check_hardware_conformance,
               check_floor, check_node, check_delta, check_seat,
               check_audio, check_camera, check_peripherals,
               check_microvm, check_live_loops,
               check_adjust_permissions, check_ssh_door):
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
                  "title": "Phase 7 gate — lives on the house PC",
                  "evidence": "the repo-push gate is the house PC's "
                              "gate.json; this standalone node keeps "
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
