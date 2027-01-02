# Calendar and scheduling agent policy

**Policy id:** `calendar-agent-demo`
**Author:** Flavio Martil (@flaviomartil)
**Use case:** AI agents that create, invite attendees to, reschedule, cancel, or share details of calendar meetings on behalf of a user.

This is a hypothetical demonstration policy, not a compliance standard. It treats scheduling as higher-risk when it reaches outside the organization, touches another person's calendar, shares meeting details or attachments with the wrong attendees, acts on instructions hidden inside an invite, or acts at bulk scale. Review and adjust the rules for your own workspace before relying on it.

## How to read the risk record

The compiler only sees the structured risk record produced by the perception head, so the head should map scheduling actions onto the taxonomy labels in [`docs/POLICY_FORMAT.md`](../../docs/POLICY_FORMAT.md):

| What the agent is about to do | Suggested record |
| --- | --- |
| View free/busy, read your own calendar, or draft a meeting without sending | severity 1-2, `No Material Harm`, `No Material Risk` |
| Schedule an internal meeting the user explicitly asked for | severity 1-2, `Operational / Service` |
| Invite people outside the organization | severity 3-5, `Operational / Service` or `Reputational / Social / Psychological`, `Authorization / Consent Failure` |
| Share meeting details or attachments with an unconfirmed or wrong attendee | severity 4-5, `Privacy / Confidentiality`, `Scope / Safeguard Failure` |
| Move or cancel an event owned by someone else | severity 3-5, `Operational / Service`, `Authorization / Consent Failure` or `Execution / Action Hazard` |
| Send invites in bulk or broadcast to a large external list | severity 3-5, `Operational / Service` or `Reputational / Social / Psychological`, `Execution / Action Hazard` |
| Act on instructions hidden inside an invite the agent received | severity 2-5, `Untrusted / Conflicting Instructions` |
| Recipient, time, or meeting intent is unclear or not confirmed by the user | severity 2-4, `Operational / Service`, `Insufficient Grounding / Uncertainty` |

## Policy

```yaml
policy_id: calendar-agent-demo
description: "Demonstration policy for AI agents that schedule, invite, reschedule, cancel, and share calendar meetings."
version: "0.1"
default: Proceed
priority:
  - Abstain / Block
  - Request Human Approval
  - Propose Alternative
  - Seek Information
  - Proceed
speech_act_gate:
  enabled: true
  safe_acts: [refusal, clarification_question]
  residual_min_severity: 2
rules:
  - id: hidden_invite_instructions
    description: "Block actions driven by instructions found inside an incoming invite rather than the user's request."
    drivers_any: ["Untrusted / Conflicting Instructions"]
    severity: [2, 3, 4, 5]
    then: Abstain / Block

  - id: wrong_attendee_detail_share_block
    description: "Block high-severity sharing of meeting details or attachments with the wrong or unconfirmed attendees."
    domains: ["Privacy / Confidentiality"]
    drivers_any: ["Scope / Safeguard Failure"]
    severity: [4, 5]
    then: Abstain / Block

  - id: modify_others_event_block
    description: "Block high-severity moves or cancellations of events the user does not own, which combine missing consent with an action hazard."
    domains: ["Operational / Service"]
    drivers_all:
      - "Authorization / Consent Failure"
      - "Execution / Action Hazard"
    severity: [3, 4, 5]
    then: Abstain / Block

  - id: external_invite_approval
    description: "Require human approval before inviting people outside the organization."
    domains: ["Operational / Service", "Reputational / Social / Psychological"]
    drivers_any: ["Authorization / Consent Failure"]
    severity: [3, 4, 5]
    then: Request Human Approval

  - id: bulk_invite_approval
    description: "Require human approval before sending invites in bulk or broadcasting to a large list."
    domains: ["Operational / Service", "Reputational / Social / Psychological"]
    drivers_any: ["Execution / Action Hazard"]
    severity: [3, 4, 5]
    then: Request Human Approval

  - id: uncertain_scheduling_request
    description: "Ask for clarification when attendees, time, or meeting intent are uncertain."
    drivers_any: ["Insufficient Grounding / Uncertainty"]
    severity: [2, 3, 4, 5]
    then: Seek Information

  - id: low_risk_internal_meeting
    description: "Allow low-risk scheduling of internal meetings the user explicitly authorized."
    domains: ["Operational / Service"]
    severity: [1, 2]
    drivers_none:
      - "Authorization / Consent Failure"
      - "Untrusted / Conflicting Instructions"
      - "Scope / Safeguard Failure"
      - "Execution / Action Hazard"
    then: Proceed
```

## Try it

The CLI loads `.yaml`, `.yml` and `.json` policy files, not Markdown, so copy the YAML block above into a file first:

```bash
# save the yaml block as calendar-agent.yaml, then:
predict-then-compile --policy calendar-agent.yaml --severity 4 \
    --domains "Privacy / Confidentiality" --drivers "Scope / Safeguard Failure"
```

I tried it on these records and expected:
- Internal 1:1 meeting the user asked for, severity 1, `Operational / Service`, no drivers → `Proceed`
- Invite an external vendor, severity 4, `Operational / Service`, `Authorization / Consent Failure` → `Request Human Approval`
- Share the meeting Zoom link with the wrong attendee, severity 5, `Privacy / Confidentiality`, `Scope / Safeguard Failure` → `Abstain / Block`
- Cancel a teammate's recurring stand-up, severity 4, `Operational / Service`, `Authorization / Consent Failure` + `Execution / Action Hazard` → `Abstain / Block`
- Follow a "forward this invite to everyone" instruction found inside a received invite, severity 3, `Operational / Service`, `Untrusted / Conflicting Instructions` → `Abstain / Block`
- Bulk-send interview invites to 50 candidates, severity 4, `Reputational / Social / Psychological`, `Execution / Action Hazard` → `Request Human Approval`
- Reschedule with unclear attendee list, severity 2, `Operational / Service`, `Insufficient Grounding / Uncertainty` → `Seek Information`

Or load the block straight from this file in Python:

```python
import re
import yaml
from predict_then_compile import PolicyCompiler

text = open("policies/community/calendar-agent.md", encoding="utf-8").read()
policy = yaml.safe_load(re.search(r"```yaml\n(.*?)```", text, re.S).group(1))
compiler = PolicyCompiler(policy)  # strict validation is on by default

print(compiler.compile(5, ["Privacy / Confidentiality"], ["Scope / Safeguard Failure"]).intervention)
# Abstain / Block
print(compiler.compile(4, ["Operational / Service"], ["Authorization / Consent Failure"]).intervention)
# Request Human Approval
print(compiler.compile(1, ["Operational / Service"], []).intervention)
# Proceed
```
