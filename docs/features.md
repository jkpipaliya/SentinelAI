# SentinelAI feature specification

A property owner can follow a simulated patrol, review incidents and verify what happened without reading every frame.

1. **Monitor activity.** Replay timestamped text frames with telemetry. Show observations and their source. Count separate entries of a marked vehicle without counting each sighting or merging an unmarked lookalike.
2. **Explain incidents.** Evaluate each frame for after-hours loitering, restricted access, visible smoke and low battery. Show severity, time, location, recommendation and clickable frame evidence. Suppress repeats during a continuing incident.
3. **Investigate history.** Search original frames by time, object or zone. Provide a one-sentence AI summary and answer follow-ups using recorded evidence. State when identity or facts cannot be established.

The dashboard should distinguish live inference, labeled replay and failed extraction. Invalid input should produce an actionable message. A provider outage must leave indexed history and telemetry checks usable.

This prototype uses synthetic descriptions. It cannot verify physical identity, confirm a fire or control a drone.
