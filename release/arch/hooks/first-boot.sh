#!/bin/bash
# Installer hook (archiso/first-boot shape; Debian track uses the
# live-build hook of the same name and shape — addendum §3).
# Runs once at first boot: greeter census, tier formation, layer
# service enablement. Suggestions from auto-crawl are SUGGESTIONS —
# nothing installs silently (spec §1).
set -euo pipefail
systemctl enable ai-core-greeter.service ai-core-floor.service ai-core-dashboard.service
systemctl start ai-core-greeter.service
echo "AI Core first boot: census written to /var/lib/ai-core/census"
echo "Expectation table: /var/lib/ai-core/census/expectations.md"
