# NIC ↔ CRISIL Industry Mapping

Maps every **NIC** code (India's National Industrial Classification — versions **2004, 2008,
2025**) to the **CRISIL Research** industry taxonomy, plus a browser dashboard to explore it.

The project does two things:

1. **Audits** the existing `nic_lookup.json` against the official NIC PDFs (coverage, orphans,
   description fidelity, section consistency).
2. **Maps** every NIC code to its **most-relevant CRISIL industry** (16 sectors / 78 industries),
   at **99.6% coverage**, with a relevance tier on every assignment.

## Key files

| File | What it is |
|---|---|
| **`nic_to_crisil_industry.json`** | The mapping (source of truth). Keyed by NIC code → per-version rows with `primary_industry`, `primary_sector`, `tier`, `secondary_industries`. |
| **`nic_to_crisil_mapping.csv`** | The same mapping flattened (one row per `code × version`) for spreadsheets. |
| **`dashboard.html`** + `dashboard_data.js` | Self-contained search UI — open in any browser (no server/internet). Search a NIC code or a business activity and get the other + the most-relevant CRISIL industry. |
| **`crisil_industries.json`** | The clean CRISIL taxonomy (16 sectors, 78 industries). |
| `nic_2004_reference.json`, `nic_2008_reference.json`, `nic_2025_reference.json` | Code → official description, re-parsed independently from the NIC PDFs. |
| `verification_report.md`, `issues.json` | Audit of `nic_lookup.json` (verdict + every issue found). |
| `mapping_report.md` | Method, coverage, tier breakdown, caveats for the mapping. |
| `_work/` | Reproducible pipeline scripts (parser, verifier, mapping engine, dashboard generator) and the LLM classification rubric. |

## Relevance tiers

Every mapping is tagged so loose links are transparent:

- **direct** — the activity *is* this industry
- **related** — trade / repair / feedstock / support of it
- **adjacent** — nearest available industry (no exact match)
- **weak** — least-bad nearest (low confidence — review before high-stakes use)
- **rollup** — a group/division taking its dominant child industry

## Method (short)

NIC classes were classified into the CRISIL industries by an LLM multi-agent pass against an
explicit rubric (`_work/taxonomy_for_llm.md`), adversarially verified, then sub-classes inherit
and groups/divisions roll up. Descriptions are taken from `nic_lookup.json` (clean titles).
`nic_lookup.json` itself is **never modified** — the mapping is a separate file.

## Regenerate

```bash
python3 _work/gen_dashboard_data.py   # rebuild dashboard_data.js from the mapping
```

## Caveat

CRISIL's 78 industries don't cover the whole economy, so pushing to ~100% coverage
necessarily creates loose (`weak`/`adjacent`) links in domains CRISIL doesn't track
(agriculture-growing, public administration, professional/personal services). Trust
`direct`/`related`; scrutinise `adjacent`/`weak`. 6 classes (extraterritorial / religious /
political / membership organisations, households-as-employers) have no relevant industry.
