#!/usr/bin/env python3
"""Independent parser of NIC PDFs (via pdftotext -layout dumps) -> reference tables.
Produces code -> {level, description, section, section_title, division, group, class}.
Mirrors nic_lookup schema so the two can be compared directly.
"""
import re, json, sys

# Real headers always have a COLON + a non-empty title. Requiring both rejects
# wrapped cross-reference fragments ("Section F", "see Division 35") that appear
# inside "This class excludes:" notes and would otherwise corrupt cur_sec/cur_div.
SECTION_RE  = re.compile(r'^\s*SECTION\s+([A-U])\s*:\s*(\S.*?)\s*$', re.I)
# handles "DIVISION 01 :", "DIVISION: 17:", "DIVISION      32:" variants
DIVISION_RE = re.compile(r'^\s*DIVISION\s*:?\s*(\d{2})\s*:\s*(\S.*?)\s*$', re.I)

# max leading-indent for a real code line (groups/classes/subclasses sit in the
# left columns; wrapped description text is indented further right). Per PDF.
INDENT_MAX = {'2004': 22, '2008': 22, '2025': 34}

# noise / structural lines that must never become codes or be appended as description
NOISE_RE = re.compile(
    r'^\s*('
    r'Group\s+Class\b'              # repeated column header
    r'|class\s*$'                   # the "class" wrap of "Sub-/class"
    r'|Sub-?\s*class\b'
    r'|Detailed\s+Structure'
    r'|Broad\s+Structure'
    r'|Part\s*-?\s*I+'
    r'|\{?\s*NIC[- ]?20\d\d\s*\}?\s*$'
    r'|National\s+Industrial\s+Classification'
    r'|Description\s*$'
    r')', re.I)

# lines that CLOSE a title/description (NIC explanatory notes & excludes/includes bullets)
NOTE_RE = re.compile(r'^\s*(-\s|This\s+(class|division|group|sub)|This\s+includes|This\s+excludes)', re.I)

def tokenize_codes(raw, sub_len, indent_max):
    """Return (codes:list[str], desc:str) if line begins with a run of strictly
    increasing-length pure-digit code tokens (len in 3..sub_len). Else (None,None).
    Rejects deep-indented lines (wrapped description text) and lone 3-digit page
    numbers (single short code with no description)."""
    indent = len(raw) - len(raw.lstrip(' '))
    if indent >= indent_max:
        return None, None
    parts = raw.split()
    if not parts:
        return None, None
    codes = []
    i = 0
    prev = 2  # divisions handled separately; codes start at >=3 digits
    while i < len(parts):
        t = parts[i]
        if t.isdigit() and 3 <= len(t) <= sub_len and len(t) > prev:
            codes.append(t)
            prev = len(t)
            i += 1
        else:
            break
    if not codes:
        return None, None
    desc = ' '.join(parts[i:]).strip()
    # lone 3-digit code with no description == page number (pages run 100-322)
    if len(codes) == 1 and not desc and len(codes[0]) == 3:
        return None, None
    return codes, desc

def parse(path, version, sub_len, start_anchor=None, end_anchor=None):
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    # bound region
    s, e = 0, len(lines)
    if start_anchor:
        for idx, ln in enumerate(lines):
            if start_anchor(ln):
                s = idx; break
    if end_anchor:
        for idx in range(s, len(lines)):
            if end_anchor(lines[idx]):
                e = idx; break
    lines = lines[s:e]
    indent_max = INDENT_MAX[version]

    codes = {}            # code -> entry dict
    div2sec = {}          # canonical division -> section (first-wins, from clean header walk)
    sec2title = {}        # canonical section letter -> title (first-wins)
    cur_sec = None; cur_sec_title = None
    cur_div = None
    header_mode = False   # just saw Section/Division, collecting wrapped title
    header_target = None  # ('section'|'division')
    open_group = None     # list of entry dicts sharing current description
    closed = False        # description closed by a NOTE line
    anomalies = []

    def add(code, level, desc):
        div = code[:2]
        grp = code[:3] if len(code) >= 3 else None
        cls = code[:4] if len(code) >= 4 else None
        # prefix consistency vs running division
        if cur_div and div != cur_div:
            anomalies.append((version, code, f'division-prefix {div} != current div {cur_div}'))
        ent = {
            'code': code, 'nic_version': version, 'level': level,
            'description': desc, 'section': cur_sec, 'section_title': cur_sec_title,
            'division': div, 'group': grp, 'class': cls,
        }
        if code in codes:
            # keep the one with the longer description (detail beats broad/summary)
            if len(desc) > len(codes[code]['description']):
                codes[code] = ent
        else:
            codes[code] = ent
        return ent

    for raw in lines:
        line = raw.replace('\x0c', ' ').rstrip()
        if not line.strip():
            continue
        m = SECTION_RE.match(line)
        if m:
            cur_sec = m.group(1).upper()
            cur_sec_title = m.group(2).strip()
            sec2title.setdefault(cur_sec, cur_sec_title)
            header_mode = True; header_target = 'section'
            open_group = None; closed = False
            continue
        m = DIVISION_RE.match(line)
        if m:
            cur_div = m.group(1)
            title = m.group(2).strip()
            if cur_sec:
                div2sec.setdefault(cur_div, cur_sec)
            add(cur_div, 'division', title)
            header_mode = True; header_target = 'division'
            open_group = [codes[cur_div]]
            closed = False
            continue
        if NOISE_RE.match(line):
            continue
        # page numbers / lone short numbers
        if re.match(r'^\s*\d{1,2}\s*$', line):
            continue
        codes_found, desc = tokenize_codes(line, sub_len, indent_max)
        if codes_found:
            header_mode = False; closed = False
            new = []
            for c in codes_found:
                lvl = {3: 'group', 4: 'class', 5: 'subclass', 6: 'subclass'}[len(c)]
                if len(c) == 5 and sub_len == 6:
                    lvl = 'class' if len(c) == 4 else 'subclass'
                new.append(add(c, lvl, desc))
            open_group = new
            continue
        # continuation line
        if NOTE_RE.match(line):
            closed = True
            continue
        if closed:
            continue
        txt = line.strip()
        if header_mode and header_target == 'section':
            if cur_sec_title:
                cur_sec_title = (cur_sec_title + ' ' + txt).strip()
            continue
        if open_group:
            for ent in open_group:
                ent['description'] = (ent['description'] + ' ' + txt).strip()
            # update stored section_title context if division title wrapped
            continue

    # Re-stamp section/section_title structurally from the canonical division->section
    # map (section is a pure function of division; this removes any residual per-code
    # drift caused by cross-reference fragments that survived header filtering).
    for code, ent in codes.items():
        sec = div2sec.get(ent['division'])
        if sec:
            ent['section'] = sec
            ent['section_title'] = sec2title.get(sec, ent['section_title'])
    return codes, anomalies

def norm_title(t):
    return re.sub(r'\s+', ' ', t or '').strip()

def main():
    base = '/Users/shrayashbarnwal/Desktop/S45/nic-industry-mapping'
    out = {}
    # 2004: whole file
    c04, a04 = parse(f'{base}/_work/nic2004.txt', '2004', 5,
                     start_anchor=lambda l: SECTION_RE.match(l) is not None)
    # 2008: detail listing starts after the "Detailed Structure" marker;
    #   anchor on the detail SECTION A header (ALL CAPS with FORESTY typo)
    def s08(l):
        return bool(re.search(r'SECTION\s+A\s*:\s*AGRICULTURE', l, re.I)) and 'FOREST' in l.upper()
    def e08(l):
        return bool(re.match(r'\s*Part\s*-?\s*III\b', l)) or bool(re.match(r'\s*Concordance Tables', l))
    c08, a08 = parse(f'{base}/_work/nic2008.txt', '2008', 5, start_anchor=s08, end_anchor=e08)
    # 2025: detail listing between detail SECTION A header and the concordance table
    def s25(l):
        return bool(re.search(r'SECTION\s+A\s*:\s*Agriculture', l, re.I))
    def e25(l):
        return bool(re.search(r'CONCORDANCE\s+BETWEEN\s+4-?DIGIT', l, re.I))
    c25, a25 = parse(f'{base}/_work/nic2025.txt', '2025', 6, start_anchor=s25, end_anchor=e25)

    for ver, codes, anom in [('2004', c04, a04), ('2008', c08, a08), ('2025', c25, a25)]:
        from collections import Counter
        lvl = Counter(v['level'] for v in codes.values())
        secs = sorted(set(v['section'] for v in codes.values() if v['section']))
        print(f"=== NIC-{ver}: {len(codes)} codes | "
              f"div={lvl['division']} grp={lvl['group']} cls={lvl['class']} sub={lvl['subclass']} "
              f"| sections={len(secs)} {secs} | anomalies={len(anom)}")
        for a in anom[:8]:
            print('     anomaly:', a)
        out[ver] = codes

    # save reference files
    for ver, codes in [('2004', c04), ('2008', c08), ('2025', c25)]:
        ref = {'nic_version': ver, 'count': len(codes),
               'source': {'2004': 'nic_2004 copy.pdf', '2008': 'NIC_Sector copy.pdf',
                          '2025': 'NIC_2025_Final copy.pdf'}[ver],
               'codes': codes}
        with open(f'{base}/nic_{ver}_reference.json', 'w') as f:
            json.dump(ref, f, ensure_ascii=False, indent=1)
        print(f"  wrote nic_{ver}_reference.json")

if __name__ == '__main__':
    main()
