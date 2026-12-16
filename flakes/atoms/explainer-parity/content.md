# Explainer — The parity criterion

## PLAIN
Zak's acceptance test (2026-12-14 19:55 ET): when the install drops, things should
work the way they work on the PC tonight — not 'the package is installed' but
'George answers, HA serves its config, Frigate sees the real cameras, the loops
drain'. The image's FIRST BOOT is the grade; a first boot that needs fixing first
has failed. Before Zak ever installs, the same walk runs in a rig VM and the
results are tabled function by function.

## PRECISE
Every carried function names its state leg: captured-from-records /
re-provisioned-by-script / persists-by-placement / NOT-CARRIED (with reason).
An unverified state leg grades READY-WITH-NAMED-GAP, never READY. The parity table
(function -> tonight's PC behavior -> image first-boot behavior -> verdict) is the
build report's core table; rig-only limits (real cameras are on the house LAN, the
rig is not) are named in the table, not smoothed over.
