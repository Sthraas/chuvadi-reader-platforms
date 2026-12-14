"""Summary of mark_position.py's JSON lines (M-27): cases, worst on-screen offset/size in px, worst saved offset/size in %.
Pass bar (as used since Nov): 16 cases, worst screen ≤ 1.5 px, worst saved ≤ 1 %. Text rows have no saved size, by design.
A row with "drawn": null is a case the browser didn't finish (Firefox OBS-1); it is counted as incomplete, not a fault.
Usage: python3 mpsum.py <mp-*.txt>"""
import json, sys

allrows = [json.loads(l) for l in open(sys.argv[1]) if l.startswith("{")]
rows = [r for r in allrows if "screen_offset_px" in r and "saved_offset_pct_of_page" in r]
bad = [r for r in allrows if r not in rows]
px = max((abs(v) for r in rows for v in r["screen_offset_px"] + r["screen_size_diff_px"]), default=None)
pct = max((abs(v) for r in rows for v in r["saved_offset_pct_of_page"] + r.get("saved_size_diff_pct", [])), default=None)
ok = len(rows) == 16 and px is not None and px <= 1.5 and pct <= 1.0
print(f"{'PASS' if ok else 'FAIL'} mark_position {allrows[0]['engine'] if allrows else '?'}: {len(rows)} of {len(allrows)} cases, "
      f"worst {px} px, {pct} %"
      + (f"; incomplete: {[{k: r.get(k) for k in ('zoom', 'page', 'tool')} for r in bad]}" if bad else ""))
