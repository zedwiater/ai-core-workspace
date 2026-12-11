#!/usr/bin/env python3
"""audio-diag.py — the one-command audio diagnostic (browsermode4, A1).

the owner's browsermode3 metal verdict: Volume Control showed "Dummy
Output" — no sink — even though SOF firmware + alsa-ucm-conf were
in the image. This diagnostic answers, with receipts, WHY a given
boot has the audio state it has, and lands the answer in
/var/lib/aicore/audio-state.json where the greeter, the first-boot
test, the dashboard and the Herdr panes all read it:

  cards        aplay -l (does the SOF/HDA card probe at all?)
  capture      arecord -l
  sof_log      the kernel's own sof / snd lines from dmesg — did
               the firmware load, which topology, any DSP error
  dsp_driver   the snd_intel_dspcfg driver choice in force
               ("" = the per-device auto table; browsermode4
               build C removed the forced value — a forced
               dsp_driver abdicates plain HDA controllers to a
               DSP driver, rig-proven)
  ucm_profiles the UCM2 profiles present on disk for the card
  sinks        the session's sinks, parsed from wpctl status
               (WirePlumber's view — the authoritative one) with
               pactl as a second witness when it answers cleanly
  verdict      named_sink: a real (non-Dummy) sink exists
               dummy_only: only the fallback sink — the failure
               the owner saw, named as itself when it happens

BUILD D LESSON, baked in: see the write block at the end — the
file is left world-writable by every writer, and a denied write
degrades to a printed verdict, never a traceback.

BUILD B LESSON, baked in: the first version of this file trusted
raw pactl output lines as "sinks" — run as root against a user
session, pactl prints connection ERRORS, the error lines counted
as non-dummy sinks, and the verdict chirped "named sink present"
over a Dummy-only boot. The verdict now comes only from parsed
sink NAMES; unparseable output is no data, never good news.

Run as the live user when possible (wpctl needs the session);
as root it falls back to the first user session's runtime dir.
Stdlib only. Always exits 0 — the state file is the deliverable.
"""
import glob, json, os, re, subprocess, time

STATE = "/var/lib/aicore"
OUT = os.path.join(STATE, "audio-state.json")


def run(cmd, timeout=15, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, env=env)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return f"{type(e).__name__}: {e}"


def session_env():
    """wpctl needs XDG_RUNTIME_DIR of the session user."""
    env = dict(os.environ)
    if os.geteuid() != 0 and env.get("XDG_RUNTIME_DIR"):
        return env
    for d in sorted(glob.glob("/run/user/*")):
        if os.path.exists(os.path.join(d, "pipewire-0")) or \
                os.path.exists(os.path.join(d, "pulse")):
            env["XDG_RUNTIME_DIR"] = d
            return env
    return env


def wpctl_sink_names(wpctl_text):
    """Sink display names from `wpctl status`: the Audio tree's
    Sinks block, entries like '*  52. Built-in Audio Analog
    Stereo   [vol: 0.40]'."""
    names, in_audio, in_sinks = [], False, False
    for ln in wpctl_text.splitlines():
        if re.match(r"^Audio\s*$", ln):
            in_audio = True
            continue
        if re.match(r"^Video\s*$", ln):
            in_audio, in_sinks = False, False
        if not in_audio:
            continue
        if "Sinks:" in ln:
            in_sinks = True
            continue
        if in_sinks:
            m = re.search(r"\d+\.\s+(.+?)(?:\s{2,}|\s*\[|$)", ln)
            if m and ("│" in ln or "*" in ln or "─" in ln):
                names.append(m.group(1).strip())
            elif "Sources:" in ln or "Filters:" in ln or \
                    "Streams:" in ln:
                in_sinks = False
    return names


def pactl_sink_names(pactl_text):
    """Second witness: `pactl list sinks short` lines are
    'index<TAB>name<TAB>...'. Anything else (connection errors,
    warnings) is not data and is dropped."""
    names = []
    for ln in pactl_text.splitlines():
        m = re.match(r"^\d+\s+(\S+)", ln)
        if m:
            names.append(m.group(1))
    return names


def is_dummy(name):
    n = name.lower()
    return "dummy" in n or n in ("null", "auto_null")


def main():
    env = session_env()
    aplay = run(["aplay", "-l"], env=env)
    arecord = run(["arecord", "-l"], env=env)
    dmesg = run(["dmesg"], timeout=20)
    sof_lines = [ln for ln in dmesg.splitlines()
                 if re.search(r"\bsof\b|snd_|snd-|hda_|azx|dspcfg",
                              ln, re.I)][:40]
    dsp = ""
    try:
        dsp = open("/sys/module/snd_intel_dspcfg/parameters/"
                   "dsp_driver").read().strip()
    except Exception:
        pass
    wp_names = wpctl_sink_names(run(["wpctl", "status"], env=env))
    pa_names = pactl_sink_names(
        run(["pactl", "list", "sinks", "short"], env=env))
    all_names = wp_names or pa_names
    named = [n for n in all_names if not is_dummy(n)]
    cards = [ln for ln in aplay.splitlines()
             if ln.lower().startswith("card ")]
    ucm = sorted(os.path.basename(p) for p in
                 glob.glob("/usr/share/alsa/ucm2/Intel/*"))[:30]
    # --- conformance (the owner's ruling, 2026-12-10): key the audio
    # story off the DETECTED hardware, not the design machine's
    # assumptions. Name the codec this machine actually has and
    # the UCM profile (if any) that matches IT — e.g. the x360
    # class presents sof-rt5682; a generic "SOF present" claim
    # is how browsermode2 shipped a Dummy Output.
    detected_codec = ""
    try:
        for codec_path in sorted(
                glob.glob("/proc/asound/card*/codec#*")):
            for ln in open(codec_path).read().splitlines():
                if ln.lower().startswith("codec:"):
                    detected_codec = ln.split(":", 1)[1].strip()
                    break
            if detected_codec:
                break
    except Exception:
        pass
    card_long_names = []
    try:
        for ln in open("/proc/asound/cards").read().splitlines():
            if "]:" in ln:
                card_long_names.append(
                    ln.split("]:", 1)[1].strip())
    except Exception:
        pass
    machine_driver = ""
    for ln in sof_lines:
        m = re.search(r"\b(sof[-_][a-z0-9_-]+|snd[-_]sof[-_][a-z0-9_-]+)\b",
                      ln, re.I)
        if m:
            machine_driver = m.group(1)
            break
    probe_bits = set()
    for src in (detected_codec, machine_driver,
                " ".join(card_long_names)):
        for tok in re.findall(r"[a-z]{2,}\d{3,}[a-z0-9]*|\brt\d{4}\b|"
                              r"\bmax\d{4,}\b|\bsof[-_][a-z0-9]+\b",
                              (src or "").lower()):
            probe_bits.add(tok.replace("_", "-"))
    ucm_matches = []
    if probe_bits:
        try:
            for base, _dirs, files in os.walk("/usr/share/alsa/ucm2"):
                for name in files:
                    low = name.lower()
                    if any(b in low for b in probe_bits):
                        ucm_matches.append(
                            os.path.join(base, name)
                            .replace("/usr/share/alsa/ucm2/", ""))
                for d in list(_dirs):
                    if any(b in d.lower() for b in probe_bits):
                        ucm_matches.append(
                            os.path.join(base, d)
                            .replace("/usr/share/alsa/ucm2/", "")
                            + "/")
        except Exception:
            pass
    # D2 exercise (browsermode6): when the card IS sof-rt5682,
    # exercise the shipped UCM profile as far as this machine
    # allows — profile files present? does alsa-lib PARSE the
    # profile (alsaucm dump)? does the HiFi verb enumerate
    # devices? On the QEMU rig there is no such card, so the
    # honest record there is "profile shipped; card absent —
    # the parse against the real card is the metal test". On
    # metal this block produces the first three receipts of
    # the PROVENANCE §5 verification ladder.
    ucm_exercise = None
    prof_dir = "/usr/share/alsa/ucm2/Intel/sof-rt5682"
    if os.path.isdir(prof_dir):
        ucm_exercise = {
            "profile_dir": prof_dir,
            "profile_files": sorted(os.listdir(prof_dir)),
            "conf_d_symlink": os.path.exists(
                "/usr/share/alsa/ucm2/conf.d/sof-rt5682/"
                "sof-rt5682.conf"),
            "card_present": any("sof-rt5682" in c
                                for c in card_long_names),
            "alsaucm_parse": "not attempted — card absent",
            "hifi_devices": None}
        if ucm_exercise["card_present"]:
            out = run(["alsaucm", "-c", "sof-rt5682",
                       "dump", "text"], timeout=20)
            parsed = ("SectionUseCase" in out or
                      "SectionDevice" in out)
            ucm_exercise["alsaucm_parse"] = (
                "parsed — alsaucm dump returned the profile "
                "text" if parsed else
                "FAILED — dump output: " + out.strip()[:200])
            out2 = run(["alsaucm", "-c", "sof-rt5682",
                        "list", "_verb"], timeout=20)
            ucm_exercise["hifi_devices"] = out2.strip()[:300]
    state = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "ucm_exercise": ucm_exercise,
        "cards": cards,
        "card_present": bool(cards),
        "detected_codec": detected_codec,
        "card_long_names": card_long_names,
        "machine_driver": machine_driver,
        "ucm_profile_matches": sorted(set(ucm_matches))[:20],
        "capture_devices": [ln for ln in arecord.splitlines()
                            if ln.lower().startswith("card ")],
        "sof_log_tail": sof_lines,
        "dsp_driver": dsp,
        "ucm2_intel_profiles": ucm,
        "sinks": all_names,
        "sink_source": "wpctl" if wp_names else
                       "pactl" if pa_names else "none",
        "named_sink": bool(named),
        "dummy_only": bool(all_names) and not named,
        "verdict": ("named sink present: " + named[0] if named else
                    "DUMMY ONLY — no real sink enumerated "
                    "(the browsermode3 failure)" if all_names else
                    "no sinks parsed (session audio not up, or "
                    "both wpctl and pactl silent)"),
    }
    os.makedirs(STATE, exist_ok=True)
    # Build D rig lesson: the greeter-stage run is ROOT and left
    # this file root-owned; the session-stage run (the live user,
    # the one whose wpctl verdict is authoritative) then died
    # with PermissionError and the greeter's pre-session verdict
    # stuck forever. Two rules from that: (1) whoever writes the
    # file leaves it world-writable so the next stage can
    # overwrite; (2) a failed write never becomes a traceback —
    # the verdict still prints, because the printed verdict is
    # the diagnostic's door.
    try:
        with open(OUT, "w") as f:
            json.dump(state, f, indent=1)
        try:
            os.chmod(OUT, 0o666)
        except Exception:
            pass
        print(f"AUDIO_STATE named_sink={state['named_sink']} "
              f"cards={len(cards)} -> {OUT}")
    except PermissionError:
        print(f"AUDIO_STATE named_sink={state['named_sink']} "
              f"cards={len(cards)} verdict={state['verdict']!r} "
              f"(could not write {OUT}: permission denied — the "
              f"verdict above is this run's, the file keeps an "
              f"earlier stage's)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
