# Piece 12 Deployment Plan: TRIAGEDESK

- **Name:** TRIAGEDESK
- **Track / Piece:** Track 4 (FDAIPM), Day 5 (2026-12-24), Piece 12
- **Archetype client:** EU hospital imaging group (image intake and QC desk)
- **Industry:** Medical AI
- **Country:** EU
- **Current stack:** PACS ingest queue, manual header checks by radiographers, no shared QC exception record
- **Dataset used:** Kaggle Chest X-Ray Images (Pneumonia), Paul Mooney, 5,856 images. Repo slice: header fields of 24 real test-split JPEGs (`data/cxr_slice_features.csv`). `split_label` is dropped at load time and never used. No pixel data, no diagnosis.
- **AI deployed:** Reference-band acquisition QC gate (`t4d5/triagedesk.py`) returning PASS, REVIEW, or REFUSE with one routing decision and a mandatory NO_DIAGNOSIS refusal band on every response.

## Pain
Imaging groups run manual checks on X-ray files entering the archive. Format faults (RGB instead of grayscale, 16-bit instead of 8-bit), very small captures, and compression outliers reach the reading queue and are found late. The QC desk needs a fast, consistent intake gate that checks acquisition metadata only and never issues a diagnosis.

## Integration approach
Embedded Python module and CLI. The ingest side sends one image header record; the module compares it to a median bytes-per-pixel and dimension reference from the real CXR header slice, returns band, decision, findings, and the refusal band, and appends the decision to the JSON store with an event id and UTC timestamp. The gate runs before the file enters the reading queue.

## Before / after workflow
Before: radiographer opens files one by one and notices format faults by eye. After: each header passes the gate, REFUSE files are rejected and re-acquired, REVIEW files go to a QC hold, and PASS files route to the radiology queue with a stored record and the NO_DIAGNOSIS band.

## ROI formula (formula only; assumptions labelled)
`annual_value_eur = manual_qc_hours_saved_per_week * weeks_per_year * loaded_hourly_cost_eur`
Assumptions, all to be supplied by the imaging group: manual_qc_hours_saved_per_week, weeks_per_year, loaded_hourly_cost_eur. No client figure is claimed.

## Pricing (EUR)
Proposed list price: **EUR 4,200** one-time setup and reference calibration; **EUR 850 per month** per ingest node; **EUR 0.02 per image** above 25,000 images per month. On-premise deployment is included.

## Next department to expand
Archive quality reporting (same header record, monthly detector consistency report).

## Deployment plan text
TRIAGEDESK is deployed as an embedded intake QC service at the EU hospital imaging group's archive ingest point. Week 1 builds the reference from the group's own normal images and runs shadow mode beside manual checks. Week 2 enables JSON store write-back so every REFUSE and REVIEW has findings and a timestamp. Week 3 adds a weekly QC exception review with the radiographer team. Go-live requires the imaging quality lead to confirm in writing that the gate is not a medical device, makes no diagnosis, and that the NO_DIAGNOSIS band appears on every stored decision and screen.

## Thinking skills (5)
Safety, Constraint, Systems, Decision, Probabilistic.

## Key insight
An imaging group will accept an intake QC gate only when its scope is visibly limited to acquisition metadata, so the product must store and display a refusal band on every decision.

## Decision
Limit TRIAGEDESK to header-field consistency checks, drop disease labels at load time, and write a NO_DIAGNOSIS refusal band into every stored decision.

## Risk killed
The risk of a QC service being mistaken for diagnostic AI is killed by never reading disease labels, never using pixels, and embedding the refusal band inside the API and the store record.

## Status
PASS. Module and 21 tests run on the real 24-image CXR header slice; every row routes PASS with the NO_DIAGNOSIS band; JSON store write verified by unit test. Hosted live link BLOCKED-TOOL.
