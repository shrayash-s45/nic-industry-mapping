#!/usr/bin/env python3
"""Compare nic_lookup against the independently-parsed reference tables."""
import json, re
from collections import defaultdict

BASE = '/Users/shrayashbarnwal/Desktop/S45/nic-industry-mapping'
lookup = json.load(open(f'{BASE}/nic_lookup copy.json'))['entries']
refs = {v: json.load(open(f'{BASE}/nic_{v}_reference.json'))['codes'] for v in ('2004','2008','2025')}

# index lookup by (version, code) -> entry
look_by_ver = defaultdict(dict)
for code, arr in lookup.items():
    for e in arr:
        look_by_ver[e['nic_version']][code] = e

def norm(s):
    s = (s or '').lower()
    s = re.sub(r'[^a-z0-9 ]', ' ', s)   # drop punctuation
    s = re.sub(r'\s+', ' ', s).strip()
    return s

summary = {}
details = {}
for v in ('2004','2008','2025'):
    ref = refs[v]; look = look_by_ver[v]
    ref_codes = set(ref); look_codes = set(look)
    coverage_missing = sorted(ref_codes - look_codes)      # in PDF, not in lookup
    orphans          = sorted(look_codes - ref_codes)      # in lookup, not in PDF
    common = ref_codes & look_codes
    desc_mismatch = []
    sec_mismatch = []
    cat = {'lookup_shorter': 0, 'ref_shorter': 0, 'ref_artifact': 0, 'substantive': 0}
    for c in sorted(common):
        rd, ld = ref[c]['description'], look[c]['description']
        nrd, nld = norm(rd), norm(ld)
        if nrd != nld:
            # classify
            if rd.strip().startswith('-') or re.search(r'\d{4,6}[A-Za-z]', rd) or 'see ' in rd[:6]:
                kind = 'ref_artifact'           # my parser captured a note / glued code
            elif nld and (nld in nrd) and nrd.startswith(nld):
                kind = 'lookup_shorter'         # lookup is a clean prefix (dropped n.e.c./notes)
            elif nrd and (nrd in nld) and nld.startswith(nrd):
                kind = 'ref_shorter'            # my parse truncated; lookup more complete
            else:
                kind = 'substantive'
            cat[kind] += 1
            desc_mismatch.append((c, ld, rd, kind))
        if (ref[c]['section'] or '') != (look[c]['section'] or ''):
            sec_mismatch.append((c, look[c]['section'], ref[c]['section'], look[c]['description']))
    summary[v] = dict(ref=len(ref_codes), lookup=len(look_codes), common=len(common),
                      coverage_missing=len(coverage_missing), orphans=len(orphans),
                      desc_mismatch=len(desc_mismatch), section_mismatch=len(sec_mismatch),
                      desc_cat=cat)
    details[v] = dict(coverage_missing=coverage_missing, orphans=orphans,
                      desc_mismatch=desc_mismatch, section_mismatch=sec_mismatch)

# lookup-internal consistency: does any division map to >1 section letter in the lookup?
print("=== LOOKUP-INTERNAL: divisions mapping to >1 section (per version) ===")
for v in ('2004','2008','2025'):
    d2s = defaultdict(set)
    for c, e in look_by_ver[v].items():
        d2s[e['division']].add(e['section'])
    bad = {d: sorted(s) for d, s in d2s.items() if len(s) > 1}
    print(f"  {v}: {bad if bad else 'all divisions single-section (consistent)'}")

print("\nVERSION |  ref  lookup common | cov_missing orphans | sec_mismat | desc: total (lookup_shorter/ref_artifact/ref_shorter/SUBSTANTIVE)")
for v in ('2004','2008','2025'):
    s = summary[v]; cz = s['desc_cat']
    print(f"  {v}   | {s['ref']:5d} {s['lookup']:5d} {s['common']:6d} | "
          f"{s['coverage_missing']:10d} {s['orphans']:7d} | {s['section_mismatch']:9d} | "
          f"{s['desc_mismatch']:4d} ({cz['lookup_shorter']}/{cz['ref_artifact']}/{cz['ref_shorter']}/{cz['substantive']})")

for v in ('2004','2008','2025'):
    d = details[v]
    print(f"\n========== NIC-{v} detail ==========")
    print("COVERAGE-MISSING (in PDF, not in lookup):", d['coverage_missing'][:20])
    print("ORPHANS (in lookup, not in PDF):", d['orphans'][:20])
    print("SECTION-MISMATCH (count {}):".format(len(d['section_mismatch'])))
    for c, ls, rs, ld in d['section_mismatch'][:12]:
        print(f"   {c}: lookup_sec={ls} ref_sec={rs}  | {ld[:50]}")
    subs = [x for x in d['desc_mismatch'] if x[3] == 'substantive']
    print("DESC-MISMATCH total {} | SUBSTANTIVE {} (samples):".format(len(d['desc_mismatch']), len(subs)))
    for c, ld, rd, kind in subs[:12]:
        print(f"   {c}:\n      lookup: {ld[:95]}\n      pdf   : {rd[:95]}")

json.dump({'summary': summary, 'details': details}, open(f'{BASE}/_work/compare_out.json','w'),
          ensure_ascii=False, indent=1)
