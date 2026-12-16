"""Daftar saham dari log whale (whale + antrean terserap), satu per baris."""
import json, sys, re
s = set()
for line in open(sys.argv[1]):
    try: e = json.loads(line)
    except ValueError: continue
    if e.get("type") == "alert" and e.get("kind") in ("whale", "absorption"):
        sym = e.get("symbol", "")
        if re.fullmatch(r"[A-Z]{4}", sym): s.add(sym)
    elif e.get("type") == "whale-follow":
        sym = e.get("symbol") or ""
        if re.fullmatch(r"[A-Z]{4}", sym): s.add(sym)
print("\n".join(sorted(s)))
