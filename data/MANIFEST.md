# Data manifest: t4-day05

All files in this folder are real data from the named public datasets. No simulated rows in the data slices; the rule-based deployment uses a synthetic fixture under `tests/fixtures/`.

| File | Source dataset | Real rows | Rows in full file | How it was made |
|---|---|---|---|---|
| `hotel_slice.csv` | Kaggle Hotel Booking Demand, Antonio, Almeida, Nunes, Data in Brief 2019, 119,390 rows, 32 columns | 30 | 119,390 | First 30 data rows from the public zip `https://www.kaggle.com/api/v1/datasets/download/jessemostipak/hotel-booking-demand`, read 2026-12-24. All 30 rows are Resort Hotel. |
| `cxr_slice_features.csv` | Kaggle Chest X-Ray Images (Pneumonia), Paul Mooney, 5,856 images | 24 | 5,856 images | Header fields of 24 real test-split JPEGs read from the public zip `https://www.kaggle.com/api/v1/datasets/download/paultimothymooney/chest-xray-pneumonia` by HTTP range requests, read 2026-12-24. Columns: file_name, split_label, width, height, components, precision, file_bytes, bytes_per_pixel. `split_label` is dropped at load time and never used. |

## Notes
- `cxr_slice_features.csv` holds no pixel data and no diagnosis. TRIAGEDESK reads acquisition metadata only and carries a NO_DIAGNOSIS refusal band on every response.
- Full-file checks run during build: Hotel 119,390 rows, 44,224 cancelled (37.0%); CXR 5,856 images.
- `tests/fixtures/loadwindow_synthetic.json` is synthetic test input for a rule-based deployment; all rows are marked `"synthetic": true`.
- Rebuild with `python3 scripts/fetch_datasets.py --out data/full`.
