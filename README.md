# t4-day05: Track 4, Day 5 (2026-12-24) (FDAIPM)

Day 5 catch-up. Three simulated client deployments for three industries and three countries: Travel / Tourism (Bahrain), Energy Storage / Transmission (Kuwait), Medical AI (EU). No archetype+industry+country combination repeats an earlier deployment.

| Piece | Deployment | Archetype client (simulated) | Industry | Country | Dataset | Prototype |
|---|---|---|---|---|---|---|
| 10 | TOURGUARD | Bahrain tour operator | Travel / Tourism | Bahrain | Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns | `t4d5/tourguard.py` |
| 11 | LOADWINDOW | Kuwait transmission operator | Energy Storage / Transmission | Kuwait | none (rules; synthetic fixture) | `t4d5/loadwindow.py` |
| 12 | TRIAGEDESK | EU hospital imaging group | Medical AI | EU | Kaggle Chest X-Ray Images (Pneumonia), Paul Mooney, 5,856 images (header fields only; NO_DIAGNOSIS band) | `t4d5/triagedesk.py` |

Deployment plans: `day05/piece10_tourguard_deployment_plan.md`, `day05/piece11_loadwindow_deployment_plan.md`, `day05/piece12_triagedesk_deployment_plan.md`.

## What is real and what is not
- No real client is named. Every deployment is labelled simulated and every archetype is sector-only.
- TOURGUARD uses the real Kaggle Hotel Booking Demand dataset; `data/hotel_slice.csv` is the first 30 real rows, all Resort Hotel.
- LOADWINDOW uses no dataset. It is a deterministic rule service; its test input is a synthetic fixture marked `"synthetic": true`.
- TRIAGEDESK uses the real Kaggle Chest X-Ray Images (Pneumonia) dataset, Paul Mooney, 5,856 images. `data/cxr_slice_features.csv` holds header fields of 24 real test-split JPEGs. TRIAGEDESK reads acquisition metadata only; it drops `split_label`, never reads a disease label, never outputs a diagnosis, and carries a NO_DIAGNOSIS refusal band on every response. It is not a medical device.
- ROI is a formula only. Assumptions are named inputs, not claimed client numbers. No client figure appears here.
- Prices are proposed list prices for these deployment plans, not observed market prices.

## Layout
```
t4d5/__init__.py
t4d5/store.py          JSON decision store (atomic append, event ids, UTC time)
t4d5/tourguard.py      TOURGUARD (Bahrain tour operator, real Hotel slice)
t4d5/loadwindow.py     LOADWINDOW (Kuwait transmission operator, rules)
t4d5/triagedesk.py     TRIAGEDESK (EU hospital imaging group, CXR header QC, NO_DIAGNOSIS)
t4d5/cli.py            CLI: tourguard, loadwindow, triagedesk, roi
tests/                 unittest suite (21 tests) + 2 synthetic fixtures
data/                  real dataset slices + MANIFEST.md
scripts/fetch_datasets.py  rebuild slices from public sources
day05/                 one deployment plan per deployment
```

## Run
```
cd t4-day05
python3 -m unittest discover -s tests -t . -v
python3 -m t4d5.cli tourguard --data data/hotel_slice.csv --record '{"booking_ref":"SYN-1","market_segment":"Online TA","deposit_type":"No Deposit","customer_type":"Transient","lead_time":200,"total_of_special_requests":0,"previous_cancellations":0}' --store data/decisions.json
python3 -m t4d5.cli loadwindow --record @tests/fixtures/loadwindow_synthetic.json --store data/decisions.json
python3 -m t4d5.cli triagedesk --data data/cxr_slice_features.csv --record '{"file_name":"SYN-0001.jpeg","width":1500,"height":1200,"components":1,"precision":8,"file_bytes":200000,"bytes_per_pixel":0.10}' --store data/decisions.json
python3 -m t4d5.cli roi tourguard --assumptions '{"flagged_bookings_per_month":30,"share_reconfirmed":0.4,"months_per_year":12,"average_tour_margin_bhd_per_night":45}'
```
Python 3.12, standard library only. No install step.

## Test result (real output, run 2026-12-24)
```
$ python3 -m unittest discover -s tests -t . 
Ran 21 tests in 0.023s

OK
```

## Hosted live link
BLOCKED-TOOL: no hosting provider or deploy credential is available in this run, so no live hosted link exists. The repo is the working artifact: `https://github.com/ashwinsriramoju296/t4-day05`. Each deployment runs as a service module and CLI that takes one client record and writes the decision back to a JSON store.

## Full-data checks run during build (not committed)
- Hotel Booking Demand: 119,390 rows, 44,224 cancelled, 37.0% cancel. Resort Hotel 40,060 rows, 27.8% cancel. Non Refund rows 14,494 of 14,587 cancelled (99.4%, source-file quirk).
- Chest X-Ray Images (Pneumonia): 5,856 images total. Repo slice: header fields of 24 real test-split JPEGs (12 NORMAL folder label, 12 PNEUMONIA folder label; the label is dropped before use). Reference median bytes per pixel and MAD are computed from these 24 real rows.

## BLOCKED-TOOL
- Hosted live link: no hosting provider or deploy credential in this run.
