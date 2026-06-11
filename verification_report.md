# NIC Lookup Verification Report

**Subject:** `nic_lookup copy.json` (referred to below as `nic_lookup.json`)
**Audited against:** the three official NIC PDFs in this directory
**Date:** 2026-06-11
**Constraint honoured:** `nic_lookup.json` was **not modified**. This is a read-only audit.

---

## 1. Verdict (read this first)

**`nic_lookup.json` is reliable enough to build an interface on.** It is structurally
clean, internally consistent, and faithful to the source PDFs. Independent re-parsing of
all three PDFs reproduced the lookup's contents almost exactly.

The only **substantive** defect is **2 NIC-2008 codes missing** from the lookup. Everything
else is cosmetic or optional. Fixes in priority order:

| # | Priority | Fix | Scope |
|---|---|---|---|
| 1 | **Medium** | Add 2 missing NIC-2008 codes (`2920`, `45402`) | 2 entries |
| 2 | Low | Restore dropped trailing `n.e.c.` on ~39 descriptions | cosmetic fidelity |
| 3 | Low | Normalise `section_title` casing + source typos (if shown in UI) | display only |
| 4 | Doc | Fix `NIC_LOOKUP.md` prose: NIC-2025 has **257** groups / **2,693** total (not 258 / 2,694) | docs |
| 5 | Scope | The CRISIL-industry mapping is **not** in this file — must be added separately (next task) | new file |

A full machine-readable list of every finding is in **`issues.json`** (50 entries).
Clean re-extracted reference tables are in **`nic_2004_reference.json`**,
**`nic_2008_reference.json`**, **`nic_2025_reference.json`**.

---

## 2. Method & assumptions

- **PDF → version mapping** (confirmed via `NIC_LOOKUP.md` + page content):
  | PDF file | NIC version | Sub-class digits | Pages |
  |---|---|---|---|
  | `nic_2004 copy.pdf` (MCA detail list) | NIC-2004 | 5 | 58 |
  | `NIC_Sector copy.pdf` | **NIC-2008** | 5 | 193 |
  | `…NIC_2025_Final copy.pdf` | NIC-2025 | 6 | 322 |

  There is **no separate "NIC-2008" file** — `NIC_Sector.pdf` *is* NIC-2008.
- **PDFs are text-based, not scanned.** No OCR was needed. (Only cover/intro pages are
  image-only; all classification tables extract as real text.)
- **Tool:** `pdftotext -layout` (poppler) — already installed; this is the same tool the
  lookup's own builder used, so the audit reproduces its inputs. No libraries were installed.
- **Independent parser:** `_work/parse_nic.py` rebuilds each version's full hierarchy
  (division → group → class → sub-class) directly from the PDFs, with hierarchy/indent
  validation. Its per-level counts were reconciled against the lookup before being trusted
  (see §4). Comparison logic: `_work/verify.py`.
- **Assumption:** The lookup is intended to cover NIC-2004, NIC-2008 and NIC-2025
  simultaneously, keyed by code with one entry per version (confirmed by the data and the
  accompanying `NIC_LOOKUP.md`). Whitespace/case/punctuation differences in descriptions
  were treated as trivial and excluded from "substantive" mismatch counts.

---

## 3. Lookup structure

Top-level keys: `schema_version` (=1), `entries`, `concordance_2025_to_2008`.

- **`entries`**: `5,394` distinct code keys → each maps to an **array** of per-version
  entry objects (`6,445` objects total). `859` codes carry more than one version.
- **`concordance_2025_to_2008`**: `375` pairs (`nic2025`, `nic2008`, `note`).
- **Per-entry fields** (every object): `code, nic_version, level, description, section,
  section_title, division, group, class`. `group`/`class` are correctly absent on
  higher-level entries.
- **There is NO industry-bucket field.** The only grouping dimension is the NIC
  `section` / `section_title`. (See §4e and §6.)

Per-version / per-level counts (lookup):

| Version | division | group | class | sub-class | total |
|---|---:|---:|---:|---:|---:|
| NIC-2004 | 62 | 161 | 310 | 1,184 | **1,717** |
| NIC-2008 | 88 | 236 | 418 | 1,293 | **2,035** |
| NIC-2025 | 87 | 257 | 463 | 1,886 | **2,693** |

---

## 4. Findings

### Reconciliation summary (lookup vs. independent PDF parse)

| Version | codes in common | (a) coverage gaps | (b) orphans | (c) substantive desc diffs | (d) section mismatches |
|---|---:|---:|---:|---:|---:|
| NIC-2004 | 1,717 | **0** | **0** | **0** | **0** |
| NIC-2008 | 2,035 | **2** (+2 typo) | **0** | 0¹ | **0** |
| NIC-2025 | 2,693 | **0** | **0** | 0¹ | **0** |

¹ 3 diffs flagged "substantive" were confirmed to be artifacts of the *audit* parser's
multi-line wrapping, not lookup errors — see §4c.

### (a) Coverage — codes in the PDF missing from the lookup

Only **NIC-2008** has gaps. **2 genuine**, **2 are source typos correctly excluded**:

| Code | In PDF (description) | Why missing | Verdict |
|---|---|---|---|
| `2920` | Manufacture of bodies (coachwork) for motor vehicles… | printed as a **code-alone line** (description on the line *below*) — builder's parser skipped it | **Add it** |
| `45402` | Wholesale or retail sale of parts and accessories of motorcycles, mopeds, scooters and three wheelers | same code-alone pattern | **Add it** |
| `88230` | (printed in the div-84 region) | **source-PDF typo**; correct code is `84230` | Lookup correctly omits |
| `95494` | (printed in the div-85 region) | **source-PDF typo**; correct code is `85494` | Lookup correctly omits |

Root cause of the 2 real gaps: the builder's parser required the description on the *same*
line as the code. Only these 2 codes are affected (NIC-2004 and NIC-2025 had **zero** gaps).

### (b) Orphans — codes in the lookup not found in any PDF

**Zero across all three versions.** Every code key in the lookup exists in its source PDF.

### (c) Description mismatches

Of ~280 raw differences, after excluding trivial whitespace/case/punctuation:

| Category | 2004 | 2008 | 2025 | Meaning |
|---|---:|---:|---:|---|
| Lookup is a clean prefix (dropped an explanatory "This class includes/excludes" note) | ~33 | ~27 | ~100 | **Correct** — note is not part of the title |
| Lookup dropped trailing `n.e.c.` | 4 | 2 | 33 | Minor fidelity loss (lost on line-wrap) |
| Audit-parser truncated/scrambled (lookup is more complete) | 3 | 4 | 5 | **Not a lookup defect** |
| **Substantive (neither is a clean prefix)** | **0** | **1** | **2** | investigated below |

The 3 "substantive" cases were checked against the raw PDF — in **every** case the lookup
holds the **correct, coherent** reading and the audit parser had garbled a 3-line wrap:

- `43302` (2008): lookup *"…movable partitions etc.; Laying of tiles…"* ✓ vs audit parser's scrambled fragment.
- `551002` (2025): lookup *"…members of a particular organisation such as govt…"* ✓.
- `941299` (2025): lookup *"…chiefly focus on a particular scholarly discipline…"* ✓.

**Net: zero confirmed wrong descriptions in the lookup.** Sample `n.e.c.` drops (low
severity): `104099`, `143099`, `170199`, `28249`, `28269`, `10109`, `15129`, `15319`,
`23109` — all `…<title>` where the PDF adds a trailing `n.e.c.`.

A handful of NIC-2008 descriptions also contain **glued words** from the PDF text layer
(e.g. `16` → `"Manufactureofwoodandofproductsofwoodandcor"`). Faithful to source; cosmetic.

### (d) Version conflicts — same code, different meaning across versions

The lookup is **explicitly version-aware** and handles this **correctly**. The same digits
genuinely mean different things across versions, and all versions are stored side by side:

| Code | NIC-2004 | NIC-2008 / 2025 |
|---|---|---|
| `15` (division) | Manufacture of food products & beverages (sec D) | Manufacture of leather & related products (sec C) |
| `17` (division) | Manufacture of textiles | Manufacture of paper & paper products |
| `67120` | Security dealing activities (sec J) | *not present* (division 67 dropped in 2008) |
| `92131` | Radio activities (sec O) | *not present* (resolves by prefix to gambling 92xx) |

`859` codes carry 2–3 version entries with version-specific descriptions and sections. No
case was found where a code was mapped to the **wrong** version's description. The design
(one entry per version + longest-prefix + era selection) directly solves the divergence
problem the project set out to fix.

### (e) Industry-bucket sanity

**There is no dedicated industry-bucket field.** The de-facto bucket is the NIC
`section` / `section_title`: 17 sections in NIC-2004, 21 in NIC-2008 and NIC-2025.

- **0** entries with empty/null/unknown section. **0** suspicious cross-section mappings
  (e.g. no agriculture code sits in a finance section) — section is structurally derived,
  was verified against the PDFs (0 mismatches), and is **internally consistent** (every
  division maps to exactly one section in all three versions).
- Bucket distribution is sensible and manufacturing-heavy, as expected:

  | | NIC-2004 (top) | NIC-2008 (top) | NIC-2025 (top) |
  |---|---|---|---|
  | Largest | D Manufacturing 924 | C Manufacturing 836 | C Manufacturing 979 |
  | 2nd | G Trade 175 | G Trade 199 | G Trade 294 |
  | 3rd | K Real estate/business 111 | A Agriculture 176 | A Agriculture 171 |

  (Full per-section counts: `_work/bucket_dist.json`.)
- **Cosmetic issues in `section_title`** (faithful to the source PDFs, *not* lookup bugs):
  typos — `"AGRICULTURE, FORESTY AND FISHING"`, `"TRANAPORT AND STORAGE"`,
  `"ACCOMODATION AND FOOD SERVICE…"`, `"TRANSPORT , STORAG AND COMMUNICATIONS"`,
  `"…AIRCONDITION SUPPLY"`; and **casing varies by version** (2004 & 2008 ALL-CAPS, 2025
  Title-Case; even within 2008, sections Q and R are Title-Case while the rest are CAPS).

### (f) Structural issues

All clean:

- **Code formats:** pure digits, perfectly consistent lengths per level — division 2,
  group 3, class 4, sub-class 5 (2004/2008) or 6 (2025). **No** dropped leading zeros,
  **no** 4-vs-5-digit inconsistency.
- **Duplicates:** 0 — no `(code, version)` pair appears twice within an array.
- **Keys:** every array key equals its objects' `code` field (0 mismatches).
- **Field names:** uniform across all 6,445 objects; parent fields correctly omitted at
  higher levels.
- **Nulls:** 0 empty/blank descriptions, 0 empty sections.

---

## 5. Prioritised fix list

1. **(Medium) Add `2920` and `45402` to NIC-2008.** Descriptions available in
   `nic_2008_reference.json`. Optionally harden the builder to handle code-alone lines.
2. **(Low) Restore dropped `n.e.c.` suffixes** (39 entries; see `issues.json`
   `issue_type=desc_minor_dropped_nec`) for description fidelity.
3. **(Low / cosmetic) Normalise `section_title`** casing and fix display typos *if*
   `section_title` is surfaced in any UI. Underlying section letters are correct.
4. **(Docs) Correct `NIC_LOOKUP.md`** — NIC-2025 has 257 groups / 2,693 entries (the built
   file is right; the prose is off by one).
5. **(Scope) Build the CRISIL-industry mapping separately.** The lookup contains no
   industry-bucket field; the NIC→CRISIL mapping (the follow-on task) will be delivered as
   a new file and will **not** modify `nic_lookup.json`.

## 6. Note on "industry buckets"

The original brief described the lookup as mapping NIC codes "to a predefined list of
industry buckets." **That mapping does not exist in `nic_lookup.json`** — its only grouping
is the NIC section. Per your follow-up, the predefined buckets are the **CRISIL industries**
in `crisil-data-structure copy.yaml` (17 sectors → ~72 industries), and the NIC→CRISIL
mapping is being built as the next deliverable.
