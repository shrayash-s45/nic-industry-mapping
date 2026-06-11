#!/usr/bin/env python3
import json, re
from collections import Counter, defaultdict

BASE = '/Users/shrayashbarnwal/Desktop/S45/nic-industry-mapping'
lookup = json.load(open(f'{BASE}/nic_lookup copy.json'))['entries']
refs = {v: json.load(open(f'{BASE}/nic_{v}_reference.json'))['codes'] for v in ('2004','2008','2025')}
comp = json.load(open(f'{BASE}/_work/compare_out.json'))

look_by_ver = defaultdict(dict)
for code, arr in lookup.items():
    for e in arr:
        look_by_ver[e['nic_version']][code] = e

# ---- bucket (section_title) distribution per version ----
print("=== BUCKET (section_title) DISTRIBUTION ===")
bucket_dist = {}
for v in ('2004','2008','2025'):
    c = Counter()
    titles = {}
    for code, e in look_by_ver[v].items():
        c[e['section']] += 1
        titles[e['section']] = e['section_title']
    bucket_dist[v] = {sec: {'count': n, 'title': titles[sec]} for sec, n in sorted(c.items())}
    print(f"\nNIC-{v}: {len(c)} buckets, {sum(c.values())} entries")
    for sec, n in sorted(c.items()):
        print(f"   {sec} ({n:4d}): {titles[sec]}")

# ---- assemble issues.json ----
issues = []
TYPO_FIX = {'88230': '84230', '95494': '85494'}
NEC_RE = re.compile(r'\bn\.?\s*e\.?\s*c\.?', re.I)

for v in ('2004','2008','2025'):
    d = comp['details'][v]
    # coverage gaps
    for c in d['coverage_missing']:
        ref_desc = refs[v][c]['description']
        if c in TYPO_FIX:
            issues.append(dict(code=c, issue_type='source_pdf_typo_excluded', nic_version=v,
                lookup_value=None, pdf_value=ref_desc[:160],
                severity='info',
                suggested_fix=f'No action. Malformed code printed in PDF; correct code is {TYPO_FIX[c]} '
                              f'(wrong division prefix). Lookup correctly omits it.'))
        else:
            issues.append(dict(code=c, issue_type='coverage_gap_missing_from_lookup', nic_version=v,
                lookup_value=None, pdf_value=ref_desc[:160],
                severity='medium',
                suggested_fix='Add entry to lookup. Builder parser skipped it because the description '
                              'is printed on the line BELOW the code (code-alone line).'))
    # description diffs
    for c, ld, rd, kind in d['desc_mismatch']:
        if kind == 'substantive':
            issues.append(dict(code=c, issue_type='desc_diff_substantive_review', nic_version=v,
                lookup_value=ld[:160], pdf_value=rd[:160], severity='low',
                suggested_fix='Review. Independent parse diverges, but lookup text is the coherent/correct '
                              'reading; divergence is a multi-line-wrap artifact in the audit parser.'))
        elif kind == 'lookup_shorter':
            tail = rd[len(ld):] if rd.lower().startswith(ld.lower()) else rd
            is_nec = bool(NEC_RE.search(tail)) and len(tail.strip()) <= 12
            if is_nec:
                issues.append(dict(code=c, issue_type='desc_minor_dropped_nec', nic_version=v,
                    lookup_value=ld[:160], pdf_value=rd[:160], severity='low',
                    suggested_fix='Optional. Lookup omits trailing "n.e.c." present in PDF (lost on line-wrap). '
                                  'Cosmetic; meaning largely preserved.'))
            # else: lookup dropped an explanatory "This class includes/excludes" note -> CORRECT, not an issue

print(f"\n=== ISSUES: {len(issues)} ===")
by_type = Counter(i['issue_type'] for i in issues)
for t, n in by_type.most_common():
    print(f"   {t}: {n}")

# meta / structural issues
issues.append(dict(code=None, issue_type='no_industry_bucket_field', nic_version='all',
    lookup_value='fields: code, nic_version, level, description, section, section_title, division, group, class',
    pdf_value=None, severity='info',
    suggested_fix='Lookup has NO dedicated industry-bucket field. The only grouping is the NIC section '
                  '(section/section_title). CRISIL-industry mapping must be added as a separate file.'))
issues.append(dict(code=None, issue_type='section_title_source_typos', nic_version='2004/2008',
    lookup_value='e.g. "AGRICULTURE, FORESTY AND FISHING", "TRANAPORT AND STORAGE", "ACCOMODATION...", '
                 '"TRANSPORT , STORAG AND COMMUNICATIONS", "AIRCONDITION"',
    pdf_value='same strings appear verbatim in the source PDFs', severity='info',
    suggested_fix='Cosmetic. Typos are faithful to source PDFs; fix only display strings if needed.'))
issues.append(dict(code=None, issue_type='section_title_casing_inconsistent', nic_version='all',
    lookup_value='2004 & 2008 section_title = ALL CAPS; 2025 = Title Case',
    pdf_value='reflects source PDF casing', severity='info',
    suggested_fix='Normalize casing if section_title is shown in UI.'))
issues.append(dict(code=None, issue_type='readme_count_discrepancy', nic_version='2025',
    lookup_value='file: 257 groups / 2693 total',
    pdf_value='NIC_LOOKUP.md prose claims 258 groups / 2,694 total', severity='info',
    suggested_fix='Doc nit. Independent parse confirms 257/2693; update the .md prose.'))

json.dump(issues, open(f'{BASE}/issues.json','w'), ensure_ascii=False, indent=1)
json.dump(bucket_dist, open(f'{BASE}/_work/bucket_dist.json','w'), ensure_ascii=False, indent=1)
print(f"\nWROTE issues.json ({len(issues)} entries) and _work/bucket_dist.json")
