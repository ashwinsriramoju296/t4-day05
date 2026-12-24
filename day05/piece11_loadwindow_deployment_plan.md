# Piece 11 Deployment Plan: LOADWINDOW

- **Name:** LOADWINDOW
- **Track / Piece:** Track 4 (FDAIPM), Day 5 (2026-12-24), Piece 11
- **Archetype client:** Kuwait transmission operator (outage planning desk)
- **Industry:** Energy Storage / Transmission
- **Country:** Kuwait
- **Current stack:** Maintenance window spreadsheet, SCADA load forecast export, email crew confirmations
- **Dataset used:** none. Deterministic rule service; test input is a synthetic fixture marked `"synthetic": true` (`tests/fixtures/loadwindow_synthetic.json`).
- **AI deployed:** Rule-based maintenance window advisement (`t4d5/loadwindow.py`) returning exception level (RED, AMBER, GREEN) and one action; JSON store write-back.

## Pain
Outage planners approve maintenance windows from a spreadsheet and a load forecast. Low reserve margin combined with critical customers, missing crews, or a high peak forecast can turn a routine window into a supply interruption. The planner wants a consistent written check with one decision and a stored reason per window.

## Integration approach
Embedded Python module and CLI. The planner sends one window record marked `synthetic: true` for the rule-service pilot; the module returns exception level, action, and appends the decision to the JSON store with an event id and UTC timestamp. Live use needs the operator's own SCADA fields under the same schema.

## Before / after workflow
Before: planner compares reserve margin and peak load by eye and approves by email. After: planner submits the window snapshot, the module stores level and action per window, and RED windows are escalated with reasons before the crew is called.

## ROI formula (formula only; assumptions labelled)
`annual_value_kwd = outage_planning_hours_saved_per_week * weeks_per_year * loaded_hourly_cost_kwd`
Assumptions, all to be supplied by the operator: outage_planning_hours_saved_per_week, weeks_per_year, loaded_hourly_cost_kwd. No client figure is claimed.

## Pricing (KWD)
Proposed list price: **KWD 2,600** one-time setup and rule workshop; **KWD 520 per month** per outage planning desk; **KWD 1.8 per window record** above 2,500 records per month.

## Next department to expand
Distribution network operations (same feeder and crew record).

## Deployment plan text
LOADWINDOW is deployed as an embedded rule service at the Kuwait transmission operator's outage planning desk. Week 1 fixes the reserve margin and peak load thresholds with senior planners and runs shadow mode beside the spreadsheet. Week 2 enables JSON store write-back so every RED and AMBER window has a stored reason and a timestamp. Week 3 adds a RED-first review list and a sample agreement check with planners. Go-live requires the planning manager to confirm that no window is approved automatically and that rule-service records stay marked synthetic until real SCADA fields are connected.

## Thinking skills (5)
Safety, Constraint, Systems, Decision, Sequential.

## Key insight
An outage planning desk needs a consistent reserve-margin check with one stored reason per window before a crew is booked, not a full optimisation model.

## Decision
Deploy a rule-based window advisement service that stores every level and action in the JSON store and keeps approval authority with the planning manager.

## Risk killed
The risk of a routine window becoming an interruption is killed by denying windows with low reserve margin and critical customers, and by rejecting any decision record not marked synthetic during the pilot.

## Status
PASS. Module and 21 tests run on the synthetic fixture; validator rejects non-synthetic records; JSON store write verified by unit test. Hosted live link BLOCKED-TOOL.
