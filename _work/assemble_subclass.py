#!/usr/bin/env python3
"""Apply the sub-class refinement workflow output to the mapping.
Sub-class rows get their OWN LLM industry (overriding inheritance); class/group/division
rows are unchanged. Refinement never reduces coverage: if a refined primary is 'none' but the
parent class had an industry, fall back to the class industry."""
import json, re
from collections import Counter, defaultdict

BASE = '/Users/shrayashbarnwal/Desktop/S45/nic-industry-mapping'
ref_asn = json.load(open(f'{BASE}/_work/subclass_assignments.json'))   # [{id,primary,secondaries,tier,rationale}]
uniq = json.load(open(f'{BASE}/_work/subclass_unique.json'))           # [{id,key,...}]
crisil = json.load(open(f'{BASE}/crisil_industries.json'))
SECTOR = {i['industry']: i['sector'] for i in crisil['industries']}
VALID = set(SECTOR)
cls_asn = {(a['version'], a['code']): a for a in json.load(open(f'{BASE}/_work/llm_assignments.json'))}
d = json.load(open(f'{BASE}/nic_to_crisil_industry.json'))
mp = d['mapping']

def norm(s): return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', (s or '').lower())).strip()
def clean(x): return x if x in VALID else None

id2asn = {a['id']: a for a in ref_asn if a and 'id' in a}
key2id = {u['key']: u['id'] for u in uniq}

changed = 0; fellback = 0; total_sub = 0
delta = Counter()  # (old->new) industry transitions
for code, rows in mp.items():
    for r in rows:
        if r['level'] != 'subclass':
            continue
        total_sub += 1
        key = norm(r['description']) or ('__' + code)
        a = id2asn.get(key2id.get(key))
        old = r['primary_industry']
        if not a:
            continue
        p = clean(a.get('primary'))
        tier = a.get('tier', 'weak')
        secs = [s for s in (a.get('secondaries') or []) if clean(s) and s != p][:3]
        # never reduce coverage: fall back to the inherited class industry
        if p is None:
            ca = cls_asn.get((r['nic_version'], code[:4]), {})
            cp = clean(ca.get('primary'))
            if cp:
                p, tier, secs, fb = cp, 'inherited', [s for s in (ca.get('secondaries') or []) if clean(s)][:3], True
                fellback += 1
            else:
                p, tier, secs = None, 'none', []
        if p != old:
            changed += 1
            delta[(old, p or 'none')] += 1
        r['primary_industry'] = p or 'none'
        r['primary_sector'] = SECTOR.get(p, '') if p else ''
        r['tier'] = tier if p else 'none'
        r['secondary_industries'] = secs
        r['out_of_coverage'] = p is None
        r['basis'] = 'subclass-rule'

# recompute coverage
total = sum(len(r) for r in mp.values())
mapped = sum(1 for r in mp.values() for x in r if not x['out_of_coverage'])
cov = {v: {} for v in ('2004','2008','2025')}
agg = defaultdict(lambda: [0, 0])
for rows in mp.values():
    for r in rows:
        agg[(r['nic_version'], r['level'])][1] += 1
        if not r['out_of_coverage']: agg[(r['nic_version'], r['level'])][0] += 1
for (v, l), (m, t) in agg.items(): cov[v][l] = f"{m}/{t}"
d['meta']['coverage'] = cov
d['meta']['coverage_pct'] = round(100 * mapped / total, 1)
d['meta']['rows_mapped'] = mapped
d['meta']['rows_out_of_coverage'] = total - mapped
d['meta']['subclass_refinement'] = (f"Sub-classes classified directly by LLM (not inherited): "
    f"{changed} of {total_sub} sub-classes changed from their class default; {fellback} kept the "
    f"class industry where the direct pick was 'none'.")
json.dump(d, open(f'{BASE}/nic_to_crisil_industry.json', 'w'), ensure_ascii=False, indent=1)

print(f"sub-classes: {total_sub} | changed: {changed} | coverage-fallbacks: {fellback}")
print(f"COVERAGE: {mapped}/{total} = {100*mapped/total:.1f}%")
print("top refinement transitions (old -> new : count):")
for (o, n), c in delta.most_common(20):
    print(f"  {o:28s} -> {n:28s} {c}")
