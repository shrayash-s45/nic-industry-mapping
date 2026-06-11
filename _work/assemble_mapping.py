#!/usr/bin/env python3
"""Assemble the exhaustive NIC->CRISIL mapping from the workflow's LLM class assignments.
- class rows: LLM primary/tier/secondaries
- subclass rows: inherit their class
- group/division rows: roll up the dominant child-class industry
Writes nic_to_crisil_industry.json (adds primary_industry/tier/secondary_industries, keeps
rule-based crisil_industries for detail) and prints coverage."""
import json, re
from collections import Counter, defaultdict

BASE = '/Users/shrayashbarnwal/Desktop/S45/nic-industry-mapping'
asn = json.load(open(f'{BASE}/_work/llm_assignments.json'))      # [{version,code,primary,secondaries,tier,rationale}]
crisil = json.load(open(f'{BASE}/crisil_industries.json'))
SECTOR = {i['industry']: i['sector'] for i in crisil['industries']}
VALID = set(SECTOR)
cur = json.load(open(f'{BASE}/nic_to_crisil_industry.json'))['mapping']   # rule-based (for crisil_industries detail)
refs = {v: json.load(open(f'{BASE}/nic_{v}_reference.json'))['codes'] for v in ('2004','2008','2025')}

def clean_ind(x):
    return x if x in VALID else None

# class-level LLM assignments keyed (version, code)
ca = {}
for a in asn:
    if not a or 'version' not in a or 'code' not in a: continue
    p = clean_ind(a.get('primary'))
    secs = [s for s in (a.get('secondaries') or []) if clean_ind(s) and s != p]
    ca[(a['version'], a['code'])] = {
        'primary': p, 'tier': (a.get('tier') if p else 'none'),
        'secondaries': secs[:3], 'rationale': a.get('rationale', '')}

# rule-based crisil_industries detail keyed (version, code)
rule_ci = {}
for code, rows in cur.items():
    for r in rows:
        rule_ci[(r['nic_version'], code)] = r.get('crisil_industries', [])

# rebuild mapping from the lookup structure (+ supplements), reusing levels/descriptions
lk = json.load(open(f'{BASE}/nic_lookup copy.json'))['entries']
src = {v: {} for v in ('2004','2008','2025')}
for code, arr in lk.items():
    for e in arr: src[e['nic_version']][code] = e
for c in ('2920','45402'):
    src['2008'][c] = refs['2008'][c]
src['2008']['2920'] = dict(src['2008']['2920'])
src['2008']['2920']['description'] = ('Manufacture of bodies (coachwork) for motor vehicles; '
                                      'manufacture of trailers and semi-trailers')
src['2008']['2920']['level'] = 'class'

# child class primaries per (version, parent-code) for rollups
children = defaultdict(list)  # (v, prefix) -> [primary,...]
for (v, code), a in ca.items():
    if a['primary']:
        children[(v, code[:3])].append(a['primary'])   # group
        children[(v, code[:2])].append(a['primary'])   # division

def rollup(v, code):
    kids = children.get((v, code), [])
    if not kids: return None, [], 'none'
    cnt = Counter(kids); primary, _ = cnt.most_common(1)[0]
    secs = [i for i, _ in cnt.most_common(4) if i != primary][:3]
    return primary, secs, 'rollup'

mapping = defaultdict(list)
for v in ('2004','2008','2025'):
    for code, e in src[v].items():
        lvl = e['level']
        if lvl == 'class':
            a = ca.get((v, code)) or {'primary': None, 'tier': 'none', 'secondaries': [], 'rationale': ''}
            primary, tier, secs = a['primary'], a['tier'], a['secondaries']
        elif lvl == 'subclass':
            a = ca.get((v, code[:4]))
            if a: primary, tier, secs = a['primary'], (a['tier'] if a['tier'] != 'none' else 'inherited'), a['secondaries']
            else: primary, tier, secs = None, 'none', []
        else:  # group / division -> rollup
            primary, secs, tier = rollup(v, code)
        mapping[code].append({
            'nic_version': v, 'level': lvl, 'description': e['description'],
            'primary_industry': primary or 'none',
            'primary_sector': SECTOR.get(primary, '') if primary else '',
            'tier': tier if primary else 'none',
            'secondary_industries': secs,
            'crisil_industries': rule_ci.get((v, code), []),   # rule-based detail (may be richer)
            'out_of_coverage': primary is None,
        })

# coverage
total = sum(len(r) for r in mapping.values())
mapped = sum(1 for r in mapping.values() for x in r if not x['out_of_coverage'])
by_lvl = defaultdict(lambda: [0, 0])
tiers = Counter()
for rows in mapping.values():
    for x in rows:
        by_lvl[x['level']][1] += 1
        if not x['out_of_coverage']:
            by_lvl[x['level']][0] += 1
            tiers[x['tier']] += 1
print(f"COVERAGE: {mapped}/{total} = {100*mapped/total:.1f}%")
for l in ('division','group','class','subclass'):
    m, t = by_lvl[l]; print(f"  {l:9s} {m}/{t} = {100*m/t:.0f}%")
print("tiers:", dict(tiers))
# still-uncovered by section (to target a force pass if <90%)
unc = Counter()
look = {(e['nic_version'], c): e for c, arr in lk.items() for e in arr}
for code, rows in mapping.items():
    for x in rows:
        if x['out_of_coverage']:
            sec = look.get((x['nic_version'], code), {}).get('section', '?')
            unc[sec] += 1
print("uncovered by section:", dict(unc.most_common()))

out = json.load(open(f'{BASE}/nic_to_crisil_industry.json'))   # reuse meta, replace mapping
out['meta']['coverage_pct'] = round(100*mapped/total, 1)
out['meta']['rows_total'] = total
out['meta']['rows_mapped'] = mapped
out['meta']['rows_out_of_coverage'] = total - mapped
out['meta']['method'] = ('LLM multi-agent classification of every NIC class into the most-relevant '
    'CRISIL industry (adversarially verified), then sub-class inheritance and group/division roll-up. '
    'primary_industry+tier are the headline; crisil_industries keeps the earlier rule-based detail.')
out['meta']['tiers'] = {'direct':'is this industry','related':'trade/repair/feedstock/support of it',
    'adjacent':'nearest available industry','weak':'least-bad nearest (low confidence)',
    'inherited':'sub-class inheriting its class','rollup':'group/division dominant child industry'}
out['mapping'] = dict(mapping)
json.dump(out, open(f'{BASE}/nic_to_crisil_industry.json', 'w'), ensure_ascii=False, indent=1)
print("\nwrote nic_to_crisil_industry.json")
