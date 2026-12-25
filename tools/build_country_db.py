"""Builds countries.bin (peer country lookup for STorrent Pro) from DB-IP "IP to Country Lite".
Data: https://db-ip.com (CC BY 4.0, credit shown in Help > About). Run by the GitHub build:
    python tools/build_country_db.py dbip-country-lite.csv.gz countries.bin
File: zlib( b"STCC1" + <II n4 n6 + n4 x <I start + n4 x 2-byte code + n6 x <Q (top 64 bits) + n6 x code ).
Gaps are filled with "--"; neighbouring ranges of the same country are merged."""
import csv
import gzip
import io
import ipaddress
import struct
import sys
import zlib


def _merge(ranges, top):
    """ranges: [(start, end, cc)] sorted by start -> [(start, cc)] covering 0..top."""
    out, nxt = [], 0
    for a, b, cc in ranges:
        if b < nxt:
            continue
        a = max(a, nxt)
        if a > nxt:
            out.append((nxt, "--"))
        out.append((a, cc))
        nxt = b + 1
    if nxt <= top:
        out.append((nxt, "--"))
    merged = []
    for start, cc in out:
        if merged and merged[-1][1] == cc:
            continue
        merged.append((start, cc))
    return merged


def build(rows):
    """rows: iterable of (first_ip, last_ip, country_code) strings. Returns the file bytes."""
    v4, v6 = [], []
    for first, last, cc in rows:
        a, b = ipaddress.ip_address(first.strip()), ipaddress.ip_address(last.strip())
        cc = (cc.strip().upper() + "--")[:2]
        if cc == "ZZ":
            cc = "--"
        if a.version == 4:
            v4.append((int(a), int(b), cc))
        else:
            v6.append((int(a) >> 64, int(b) >> 64, cc))
    v4 = _merge(sorted(v4), 2 ** 32 - 1)
    v6 = _merge(sorted(v6), 2 ** 64 - 1)
    buf = io.BytesIO()
    buf.write(b"STCC1" + struct.pack("<II", len(v4), len(v6)))
    buf.write(struct.pack(f"<{len(v4)}I", *[s for s, _ in v4]))
    buf.write("".join(c for _, c in v4).encode("ascii"))
    buf.write(struct.pack(f"<{len(v6)}Q", *[s for s, _ in v6]))
    buf.write("".join(c for _, c in v6).encode("ascii"))
    return zlib.compress(buf.getvalue(), 9)


def main(src, dst):
    opener = gzip.open if src.endswith(".gz") else open
    with opener(src, "rt", encoding="utf-8", newline="") as f:
        data = build(r[:3] for r in csv.reader(f) if len(r) >= 3)
    with open(dst, "wb") as f:
        f.write(data)
    print(f"{dst}: {len(data) / 1024:.0f} kB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
