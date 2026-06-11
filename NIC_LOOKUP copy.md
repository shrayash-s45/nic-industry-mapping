# NIC lookup (`nic_lookup.json`)

A version-aware lookup that maps the numeric NIC activity code embedded in an
Indian **CIN** (characters 2–6) to its description and full hierarchy. It holds
**multiple NIC versions at once**, because the same digits can mean different
things across versions — at runtime we pick the version by the company's
incorporation year (CIN characters 9–12).

Built from the official PDFs by [`scripts/extract-nic.mjs`](scripts/extract-nic.mjs):

| Source PDF | Version | Subclass digits |
|---|---|---|
| `nic_2004.pdf` | NIC-2004 | 5 |
| `NIC_Sector.pdf` | NIC-2008 | 5 |
| `…NIC_2025_Final.pdf` | NIC-2025 | 6 |

`nic_2004.pdf` is MCA's own NIC-2004 detail list (`NIC-2004_detail_19jan2009.pdf`)
— the exact classification MCA uses to assign CIN industry codes. It's the
authoritative match for pre-2008 CINs. (MCA's live URL is access-blocked; the
copy here was retrieved via the Wayback Machine.)

## Rebuild

```bash
node scripts/extract-nic.mjs      # needs poppler's pdftotext on PATH
```

It writes `nic_lookup.json` and three review logs (`unparsed_2008.txt`,
`unparsed_2025.txt`, `unparsed_concordance.txt`), and runs self-validation
against known anchor facts before finishing (non-zero exit if any fail).

## Counts

| Version | Divisions | Groups | Classes | Subclasses | Total |
|---|---:|---:|---:|---:|---:|
| NIC-2004 | 62 | 161 | 310 | 1,184 | 1,717 |
| NIC-2008 | 88 | 236 | 418 | 1,293 | 2,035 |
| NIC-2025 | 87 | 258 | 463 | 1,886 | 2,694 |

- **5,394** distinct code keys, **375** clean `concordance_2025_to_2008` pairs.
- **103** concordance rows skipped (aggregations / `+` / wrapped — logged, not guessed).
- **4** listing lines unparsed: two NIC-2008 PDF typos (`88230`→should be `84230`,
  `95494`→`85494`; the division-anchored check correctly rejects mis-numbered
  codes) and two cross-reference fragments (one each in NIC-2025 / NIC-2004). All
  logged for review.
- NIC-2004 single-child entries are printed combined on one line
  (`990 9900 99000 …`); the parser splits these into one entry per level.

## Schema

Keyed by code string → **array** of per-version entries (one element per version
the code appears in). At runtime: one element → use it; more than one →
disambiguate by incorporation year.

```jsonc
{
  "schema_version": 1,
  "entries": {
    "60100": [{ "code": "60100", "nic_version": "2008", "level": "subclass",
                "description": "Radio broadcasting", "section": "J",
                "section_title": "INFORMATION AND COMMUNICATION",
                "division": "60", "group": "601", "class": "6010" }],
    "601001": [{ "code": "601001", "nic_version": "2025", "level": "subclass",
                 "description": "Broadcasting audio signals…", "section": "J",
                 "division": "60", "group": "601", "class": "6010" }]
  },
  "concordance_2025_to_2008": [{ "nic2025": "0311", "nic2008": "0311", "note": "part" }]
}
```

## How the app uses it

[`src/nic.js`](src/nic.js) resolves a CIN:

1. **Code** = CIN chars 2–6 (5 digits). **Year** = CIN chars 9–12.
2. **Version by year:** `≥2025 → NIC-2025`, `2008–2024 → NIC-2008`, `<2008 → NIC-2004`.
3. **Longest-prefix match** (5→4→3→2 digits) within that version; if a code is
   missing there it falls back to the other versions (closest era first).
4. Returns the description, level, parent chain, the matched `version`, and a
   `generic` flag (division-99 / `n.e.c.` catch-alls are withheld from the LLM).

NIC stays an explicitly **weak** signal in classification — the P42 sections and
website do the real work.

## Why three versions matter (the version-divergence problem)

The same digits mean different things across NIC versions, so resolving a CIN
against the **wrong** version produces confidently-wrong sectors. Concrete cases
that bundling NIC-2004 fixed:

| CIN code | NIC-2004 (correct for pre-2008) | NIC-2008 (what we wrongly returned) |
|---|---|---|
| `51100` (1999) | Wholesale on a fee/contract basis | Passenger air transport |
| `92131` (1999) | Radio activities | Gambling & betting |
| `67120` (2004) | Security dealing activities | *NOT FOUND* (div 67 dropped) |
| `72200` (2002) | Software publishing / consultancy | R&D on social sciences |

The official NIC-2008 PDF even spells the shift out in its concordance
(`5110 → 6210(p)+6220(p)`: air transport was division 62 in NIC-2004).

## Remaining caveats

- **Era selection is by incorporation year**, not a per-CIN version flag (none
  exists). The 2008 cutoff is approximate; a company incorporated right around a
  transition, or one re-using an old registration code, can still be off. NIC
  stays a **weak** signal for exactly this reason.
- **Stale/generic registration codes** — a company can be registered under a code
  unrelated to what it actually does (e.g. a tech firm under a generic code). No
  version fixes a wrong-at-source code; `n.e.c.` / division-99 codes are flagged
  `generic` and withheld from the LLM.

## Adding a future NIC version (no schema change)

1. Drop the PDF in the repo; add a `parseListing(..., { version: 'XXXX',
   subclassLen: N })` pass and `addEntries(entries, rXXXX.entries)`.
2. Extend `versionForYear` / `versionOrder` in `src/nic.js`.

Entries simply gain another `nic_version` element in the same arrays.

## Legacy files

The original NIC pipeline — `nic_codes.json` (flat `{code: description}`,
NIC-2025 only) and its generator `scripts/build-nic-map.mjs`, plus the duplicate
`nic_codes.pdf` and the partial `56-annexure-…pdf` — is **superseded** by
`nic_lookup.json` + `extract-nic.mjs` and has been moved to `trash/`. Nothing in
the app reads it.
