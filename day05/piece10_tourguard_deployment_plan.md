# Piece 10 Deployment Plan: TOURGUARD

- **Name:** TOURGUARD
- **Track / Piece:** Track 4 (FDAIPM), Day 5 (2026-12-24), Piece 10
- **Archetype client:** Bahrain tour operator (booking and operations desk)
- **Industry:** Travel / Tourism
- **Country:** Bahrain
- **Current stack:** Agency booking spreadsheet, email confirmations, no shared risk record
- **Dataset used:** Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns. Repo slice: first 30 real rows, all Resort Hotel (`data/hotel_slice.csv`). Full file read during build: 119,390 rows, 37.0% cancel rate.
- **AI deployed:** Smoothed naive-Bayes cancellation advisory (`t4d5/tourguard.py`) returning band, advisory decision, and top drivers; JSON store write-back.

## Pain
A Bahrain tour operator takes long-lead tour bookings through agencies and direct channels. Late cancellations leave guide time, transport slots, and activity seats unsold. The operations desk confirms every booking the same way and sees risky bookings only after they cancel. It needs a written advisory ranked by risk before confirming transport and guides.

## Integration approach
Embedded Python module and CLI. The desk sends one booking JSON record; the module returns band, advisory decision, and top drivers, then appends the decision to the JSON store with an event id and UTC timestamp. Decisions are advisory; the desk keeps the final call.

## Before / after workflow
Before: agent confirms the booking and schedules guides by email with no risk record. After: the desk submits the booking, the module stores band and reasons, and the agent works HIGH bookings first with a written advisory to offer an alternative date or reconfirm with the agency.

## ROI formula (formula only; assumptions labelled)
`annual_protected_nights = flagged_bookings_per_month * share_reconfirmed * months_per_year`
`annual_value_bhd = annual_protected_nights * average_tour_margin_bhd_per_night`
Assumptions, all to be supplied by the operator: flagged_bookings_per_month, share_reconfirmed (between 0 and 1), months_per_year, average_tour_margin_bhd_per_night. No client figure is claimed.

## Pricing (BHD)
Proposed list price: **BHD 2,100** one-time setup and booking export mapping; **BHD 420 per month** per operations desk; **BHD 0.12 per scored booking** above 6,000 bookings per month.

## Next department to expand
Groups and events desk (same booking record, group cancellation policy).

## Deployment plan text
TOURGUARD is deployed as an embedded advisory service at the Bahrain tour operator's operations desk. Week 1 maps the booking export fields and runs shadow mode beside the confirmation workflow. Week 2 enables JSON store write-back so every HIGH band carries reasons and a timestamp. Week 3 adds a HIGH-first desk list sorted by value and a sample agreement check with agents. Go-live requires the operations manager to confirm that no booking is cancelled or repriced automatically and that every advisory is stored.

## Thinking skills (5)
Economic, Sequential, Empathy, Probabilistic, Decision.

## Key insight
A tour operations desk changes confirmation order only when each risky booking carries stored reasons the agent can read before calling the agency.

## Decision
Deploy an advisory-only scorecard that writes every band, reason, and action to the JSON store and leaves booking and date changes with the desk.

## Risk killed
The risk of late tour cancellations wiping out guide and transport slots is killed by ranking HIGH value bookings first and storing the advisory before guides are confirmed.

## Status
PASS. Module and 21 tests run on the real 30-row Hotel Booking Demand slice; JSON store write verified by unit test. Hosted live link BLOCKED-TOOL.
