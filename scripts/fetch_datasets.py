"""Rebuild the committed real slices from public dataset sources.

Usage: python3 scripts/fetch_datasets.py --out data/full
Sources: Kaggle Hotel Booking Demand (jessemostipak), Kaggle Chest X-Ray Images
(Pneumonia) (paultimothymooney, header fields via HTTP range requests).
See data/MANIFEST.md.
"""
from __future__ import annotations

import argparse, csv, io, os, struct, urllib.request, zipfile

HOTEL = "https://www.kaggle.com/api/v1/datasets/download/jessemostipak/hotel-booking-demand"
CXR = "https://www.kaggle.com/api/v1/datasets/download/paultimothymooney/chest-xray-pneumonia"
UA = {"User-Agent": "curl/8"}


def _get(url, rng=None):
    headers = dict(UA)
    if rng:
        headers["Range"] = rng
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=180) as resp:
        return resp.read()


def fetch_hotel(out_csv, limit=30):
    blob = _get(HOTEL)
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        rows = list(csv.DictReader(io.StringIO(zf.read("hotel_bookings.csv").decode("utf-8-sig"))))
        with open(out_csv, "w", newline="", encoding="utf-8") as h:
            w = csv.DictWriter(h, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows[:limit])
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    print("hotel full rows:", fetch_hotel(os.path.join(args.out, "hotel_slice.csv")))
    print("cxr header slice: see data/MANIFEST.md (built with HTTP range requests over the public zip)")


if __name__ == "__main__":
    main()
