# Laptop Audio Card-Flip Fix — 2026-12-19

## PLAIN

**What broke.** On the laptop (HP Chromebook x360, Debian AIOS build), sound
stopped coming out of the speakers. Every player looked healthy — VLC showed
the podcast episode playing and advancing, the volume control showed a live
stream, volumes were up — but the speakers were silent. It looked like the
players were crashing on seek and on opening multiple files; there was no
crash. There was just never any sound.

**Why.** The podcast USB receiver (the lapel-mic dongle) was plugged in when
the laptop booted, so it claimed sound-card slot 0 and pushed the laptop's
own audio chip (sof-rt5682) to slot 1. Parts of the audio setup address
devices by slot *number* — including the capture pin set by the 2026-12-17
mic fix (`plughw:0,1`) — so after the flip, those numbers pointed at the
wrong card. Software meters moved; the speakers were never driven.

**The cure** was the owner's: unplug the receiver and reboot. The built-in
chip came back as card 0 and sound returned, confirmed by ear at the machine
plus a test tone and a 10-second slice of the episode played through the
speaker output from the shell.

**So it cannot recur,** two pins now address audio by *name*, not number:

1. The kernel reserves the card slots in order — built-in chip first, USB
   audio second — so a plugged-in receiver can never take slot 0, at boot
   or on hot-plug.
2. The house-mic sampler's capture device is pinned by card name
   (`plughw:CARD=sofrt5682,DEV=1`), replacing the number pin from 2026-12-17.

Plugging the receiver in still makes it the default microphone (the system
prefers USB mics), which is what podcast recording wants — it just can't
silence the speakers or steal the house mic anymore. The podcast recorder
itself never used numbers: it probes every input and picks the one carrying
real audio, rejecting silent endpoints.

**For the flake line:** the laptop-class composition should carry both pins
(slot reservation + name-based capture) so a fresh install is born with them.

## PRECISE

- Machine: aicore-laptop (HP-Dragonair-rev4), Debian 13, kernel
  6.12.121+deb13-amd64, audio card driver `snd_soc_sof_rt5682`.
- Fault evidence, `/proc/asound/cards` with receiver in at boot:
  card 0 = Jieli USB Composite Device, card 1 = sof-rt5682 (devices:
  0 = Port1 playback, 1 = DMIC capture, 8 = DMIC16kHz). Post-reboot with
  receiver out: card 0 = sof-rt5682 only.
- During the fault: PipeWire 1.4.2 speaker sink present, unmuted, 40%;
  VLC 3.0.24 stream live per pavucontrol; mpv seek/pause/resume cycle clean;
  no segfaults in journal. Playback path software-healthy, output silent —
  consistent with the card-order flip, resolved by restoring card order.
- Cure verification: speaker sink volume set 75%; `pw-play` of a generated
  440 Hz / 3 s tone and a 10 s slice of `~/podcast/zak-and-maddie-ep1.mp3`
  through the Speaker sink; owner confirmed audibly ("Audio coming through",
  2026-12-19 12:34 ET).
- Hardening 1 — `/etc/modprobe.d/10-audio-order.conf` (new file):
  `options snd slots=snd-soc-sof_rt5682,snd-usb-audio`
  (module name verified in `lsmod`: `snd_soc_sof_rt5682`).
- Hardening 2 — `/var/lib/aicore/loopconfig.json`,
  `loops.audio.capture_device`: `plughw:0,1` →
  `plughw:CARD=sofrt5682,DEV=1`. Backup kept at
  `/var/lib/aicore/loopconfig.json.bak-20261219-cardfix`.
- Post-fix verification: `aicore-live-loops.service` restarted under the new
  pin; fresh segment `seg-20261219-173700.wav` written to the live-loops
  audio store with RMS level −47.4 dB (real room audio; the fault signature
  for a wrong capture device is exact digital zeros, RMS −inf).
  `aicore-transcribe.service` running, no `rc=11` engine failures in the
  post-reboot boot.
- Live system changed in place; this record is the repo copy. A re-battery
  or reinstall from this branch must re-apply both pins (they are not yet in
  the installer).
