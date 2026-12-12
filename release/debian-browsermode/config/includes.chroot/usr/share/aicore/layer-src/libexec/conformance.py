#!/usr/bin/env python3
"""conformance.py — driver conformance for THIS machine's hardware.

Browsermode5 landed the conformance stage (detect -> conform ->
size): for the device classes the loops depend on, record the PCI
id and the driver the kernel actually bound. Browsermode6 (THE
BAR delta D5) extends the display class into graded GPU PATHS:
the conformance record now carries the best-performance driver
paths as GRADED OPTIONS — detect -> select -> state the choice:

  rocm       AMD GPU + amdgpu bound. SELECTED only when the ROCm
             compute stack is actually present (/dev/kfd +
             rocminfo/rocm-smi or /opt/rocm). amdgpu bound with
             no stack = "packaged-not-active": the stack is an
             install-time / net-puller payload (named in
             gpu-paths.json), never silently assumed.
  nvidia     NVIDIA GPU. SELECTED when the proprietary nvidia
             driver is bound. nouveau bound = "packaged-not-
             active" (the proprietary driver lives in Debian's
             non-free area, outside this image's archive areas —
             an install-time owner choice, named not hidden).
  cpu-basic  Always available. SELECTED when no GPU path is —
             the honest floor, not a failure.

A path with no matching device is "not-applicable" with the
reason. The record states the SELECTED path and why; seat sizing
(headroom.py) reads it. No GPU exists in the test rig, so the
receipt there is the detection/selection logic exercised against
the rig's virtual display (virtio/bochs -> cpu-basic selected,
rocm/nvidia not-applicable) — the GPU paths themselves grade
NOT-YET until a GPU-bearing machine runs this stage (T-D1).

Used by: the greeter (stage 1b, writes conformance.json) and the
first-boot battery (check reads the same record + re-derives the
device list live). Stdlib only, read-only.
"""
import glob, json, os, time

STATE = "/var/lib/aicore"
OUT = os.path.join(STATE, "census", "conformance.json")
CLASSES = {"0x04": "audio", "0x03": "display", "0x02": "network"}
VENDORS = {"0x1002": "AMD", "0x10de": "NVIDIA", "0x8086": "Intel",
           "0x1af4": "Red Hat (virtio)", "0x1234": "QEMU (bochs)",
           "0x15ad": "VMware", "0x1ab8": "Parallels"}


def pci_devices():
    found, unbound = [], []
    for dev in sorted(glob.glob("/sys/bus/pci/devices/*")):
        try:
            cls = open(os.path.join(dev, "class")).read().strip()
            ven = open(os.path.join(dev, "vendor")).read().strip()
            did = open(os.path.join(dev, "device")).read().strip()
        except Exception:
            continue
        kind = CLASSES.get(cls[:4])
        if not kind:
            continue
        try:
            drv = os.path.basename(
                os.readlink(os.path.join(dev, "driver")))
        except Exception:
            drv = ""
        rec = {"class": kind, "id": f"{ven}:{did}",
               "vendor": VENDORS.get(ven, ven),
               "vendor_id": ven, "driver": drv or None}
        found.append(rec)
        if not drv:
            unbound.append(rec)
    return found, unbound


def rocm_stack_present():
    bits = []
    if os.path.exists("/dev/kfd"):
        bits.append("/dev/kfd present")
    for tool in ("rocminfo", "rocm-smi"):
        for base in ("/usr/bin", "/opt/rocm/bin"):
            if os.path.exists(os.path.join(base, tool)):
                bits.append(tool + " present")
    if os.path.isdir("/opt/rocm"):
        bits.append("/opt/rocm present")
    return bits


def gpu_paths(devices):
    """Grade the three best-performance paths against the
    detected display devices. Returns (paths, selected, reason)."""
    displays = [d for d in devices if d["class"] == "display"]
    amd = next((d for d in displays if d["vendor_id"] == "0x1002"),
               None)
    nvidia = next((d for d in displays
                   if d["vendor_id"] == "0x10de"), None)
    paths = []

    if amd is None:
        paths.append({"path": "rocm", "state": "not-applicable",
                      "reason": "no AMD GPU detected on this "
                                "machine"})
    else:
        stack = rocm_stack_present()
        if amd["driver"] == "amdgpu" and stack:
            paths.append({"path": "rocm", "state": "selected",
                          "device": amd["id"],
                          "driver": amd["driver"],
                          "reason": "amdgpu bound and the ROCm "
                                    "stack is present (" +
                                    ", ".join(stack) + ")"})
        elif amd["driver"] == "amdgpu":
            paths.append({"path": "rocm",
                          "state": "packaged-not-active",
                          "device": amd["id"],
                          "driver": amd["driver"],
                          "reason": "amdgpu is bound but the ROCm "
                                    "compute stack is not "
                                    "installed — it is an "
                                    "install-time payload (see "
                                    "gpu-paths.json), so the seat "
                                    "stays on the CPU path until "
                                    "the owner installs it"})
        else:
            paths.append({"path": "rocm",
                          "state": "packaged-not-active",
                          "device": amd["id"],
                          "driver": amd["driver"],
                          "reason": "AMD GPU detected but amdgpu "
                                    "is not the bound driver"})

    if nvidia is None:
        paths.append({"path": "nvidia", "state": "not-applicable",
                      "reason": "no NVIDIA GPU detected on this "
                                "machine"})
    else:
        if nvidia["driver"] == "nvidia":
            paths.append({"path": "nvidia", "state": "selected",
                          "device": nvidia["id"],
                          "driver": nvidia["driver"],
                          "reason": "the proprietary nvidia "
                                    "driver is bound"})
        else:
            paths.append({"path": "nvidia",
                          "state": "packaged-not-active",
                          "device": nvidia["id"],
                          "driver": nvidia["driver"],
                          "reason": "NVIDIA GPU is on the '" +
                                    str(nvidia["driver"] or "no") +
                                    "' driver; the proprietary "
                                    "nvidia driver is an "
                                    "install-time payload from "
                                    "Debian's non-free area "
                                    "(outside this image's archive "
                                    "areas) — an owner choice, "
                                    "named here, not taken "
                                    "silently"})

    gpu_selected = next((p for p in paths
                         if p["state"] == "selected"), None)
    if gpu_selected:
        paths.append({"path": "cpu-basic", "state": "available",
                      "reason": "the CPU path stays available "
                                "underneath the selected GPU path "
                                "(layering: GPU first, CPU floor "
                                "never removed)"})
        return paths, gpu_selected["path"], gpu_selected["reason"]
    paths.append({"path": "cpu-basic", "state": "selected",
                  "reason": "no GPU best-performance path is "
                            "active on this machine, so the seat "
                            "runs the CPU path — sized by the "
                            "headroom grade"})
    return paths, "cpu-basic", paths[-1]["reason"]


def build_record():
    devices, unbound = pci_devices()
    paths, selected, reason = gpu_paths(devices)
    return {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "order": "census (detect) -> conformance (drivers "
                     "bound to the detected hardware, GPU path "
                     "selected) -> sizing/loops/paths",
            "devices": devices, "unbound": unbound,
            "gpu_paths": paths, "selected_gpu_path": selected,
            "selected_reason": reason}


def main():
    rec = build_record()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(rec, f, indent=1)
    print(f"conformance: {len(rec['devices'])} devices "
          f"driver-bound, {len(rec['unbound'])} unbound; "
          f"gpu path selected: {rec['selected_gpu_path']} "
          f"({rec['selected_reason']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
