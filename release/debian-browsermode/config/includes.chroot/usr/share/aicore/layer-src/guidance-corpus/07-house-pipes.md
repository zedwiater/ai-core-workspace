# 07 — House Pipes (Home-Automation Patterns)

## One speech funnel

Every spoken answer — from any tier, any pipe, any door — passes through a **single speech funnel**: one component that owns speaker choice and volume policy for the whole house.

- Speaker choice (which room hears the answer) is decided in exactly one place, using presence and context records — never re-implemented per pipe.
- Volume policy (quiet hours, per-room caps, announcement priority) is enforced in the funnel, so a new pipe cannot accidentally shout.
- If it didn't go through the funnel, it doesn't get spoken. This is what makes whole-house audio behavior auditable and fixable in one spot.

## Scheduled announcements are not confirmations

An announcement playing is a record of the announcement — never proof that a human heard it, agreed, or acted. Design answers and logic accordingly:

- If the user asks "did they get the message?", the honest answer is "the announcement played at [time] on [speaker]" — full stop. Do not upgrade it to "yes, they know."
- Workflows that need an actual confirmation must ask for one (a reply, a button press, a door event) and treat the announcement as step one, not the outcome.
- The same applies to reminders generally: a fired reminder is a delivered stimulus, not a completed task.

## Camera truth needs two surfaces

Camera state is the classic one-surface trap (see `05-failure-lessons.md`):

- **Network reachability** (the camera answers on the network) and **stream/relay state** (frames are actually flowing through the relay/recorder) disagree often. A camera can ping happily while delivering no frames, and can look dead to one probe while streaming fine to another.
- Each surface alone yields an *assumption*, labeled as such. "The front camera is down" is only *known* when both surfaces agree — or when a human has looked at the actual picture.
- Status surfaces should show both signals side by side rather than collapsing them into one confident dot.
- Sensor design corollary: any detection organ (audio or vision) needs a **flowing floor** under it — rolling statistics for both the quiet band (what normal silence/emptiness looks like) and the active band (what legitimate household activity looks like), learned only from records that belong in each band. Verdicts are graded against both rails: below-floor is calm, between rails is known-legit activity however loud, above the active rail is a true event candidate. Detection, spikes, and model review are invalid without that floor context attached.

## Presence is graded evidence

Presence derived from device trackers, network sightings, or phone geolocation is **graded evidence, not fact**:

- Label the grade in the answer itself ("the tracker last saw a family member's phone at home 10 minutes ago — graded: likely home"), not in a footnote nobody reads.
- Randomized hardware addresses and borrowed/old devices make per-device identity shaky; where the question is "who is using what", resolve it from service-usage evidence (what services the device actually reached, compared against each person's known service profile) rather than from network sightings alone.
- Transient devices with no usage evidence behind them should be dissolved from consideration, not investigated — most are mayflies, not mysteries.
- State changes derived from presence or device state (a light on late, a speaker active) are **assumptions that chase data**: record the hypothesis, what would settle it, and the conclusion with its confidence when it settles. Direct answers the user gives in conversation outrank all of it and are harvested as top-priority ground truth.

## Scoped locks and the owner's override

Volume and policy locks are scoped, never global:

- **Per room**: a cap on the kitchen speaker says nothing about any other room.
- **Per time window**: a lock holds until its stated time, then lifts itself; it does not silently become permanent.
- **Scope is part of the record**: when a lock is set in a moment ("stop that for now"), its scope — this room, this evening, this situation — is written down with it. A moment-bound instruction expires with its moment; converting it into a standing rule requires an explicit decision, flagged as such.
- **The owner's override path always exists**: an announcement, or a request from the user themselves, bypasses a room lock when the system judges that room the right speaker. A lock the owner cannot override is a bug wearing a policy costume.

## Pipe patterns worth copying

- **Lights and actuators** go through the same deterministic pipes the router uses — dashboards and automations call the existing pipes rather than growing their own actuation code, so there is exactly one place where "turn it on" is implemented and logged.
- **Emergency path**: a detected emergency phrase or event has a guaranteed delivery route to the user's phone that does not depend on any model being awake — deterministic detection, deterministic send, receipt logged.
- **Media and snapshots** are pipes with receipts: a requested camera snapshot or clip grab returns the artifact or an honest failure, and the request, result, and file location are logged either way.
