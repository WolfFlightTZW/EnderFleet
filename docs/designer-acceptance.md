# Conversational Infrastructure Designer

Phase 4 design specification. This is a proposed experience and acceptance contract, with no automatic deployment authority.

## Interaction

Start with a free-text goal and background. Extract explicit requirements, tentative inferences, observed facts and unresolved decisions separately. Ask one or two material questions at a time and retain answered decisions. Support both an end-state goal and intermediate milestones.

On desktop, place conversation beside an editable system, dependency and network diagram. Show a selected system inspector and a review panel with assumptions, sources, capacity estimates and exact versioned changes. On mobile use tabs for conversation, diagram and review. The sequence is Discuss, Design, Validate, Review, Deploy, Verify and Manage. Save intermediate designs.

Compare compatible existing capacity with expansion and new placement. Respect explicit placement restrictions. The operator chooses. Preserve logical workload identity for future migration. Baseline research uses public authoritative documentation without an AI subscription. An optional operator-configured local Ollama or external model may propose alternatives, with protected credentials and no secret disclosure. Cite sources and identify uncertainty. Deterministic validation and reviewed provider/Salt changes govern execution.

## Sandbox acceptance scenario

Request a dedicated small reliable lab forwarding DNS resolver, with no existing host as placement. Ask about local zones, upstreams, filtering, failover and network policy. Propose a new compatible sandbox workload and Salt states for resolver configuration. Where authorized managed gateway or client controls exist, propose scoped rules restricting direct DNS, including their limitations for encrypted DNS and unmanaged clients. Review exact changes and dependencies before deployment. Verify permitted resolution and blocked direct DNS in an isolated sandbox, then monitor and report. No real network changes are authorized by this example.

Acceptance includes persistent decisions, editable topology, explicit placement constraints, source-linked assumptions, bounded capacity validation, versioned diff and operator approval, verified postconditions and clear rollback. Missing authority or conflicting requirements must stop execution.
