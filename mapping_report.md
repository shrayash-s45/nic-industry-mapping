# NIC → CRISIL Industry Mapping (exhaustive) + Dashboard

**Deliverables:** `nic_to_crisil_industry.json` (mapping), `dashboard.html` + `dashboard_data.js` (search UI).
**Date:** 2026-06-11
**Constraint honoured:** `nic_lookup.json` was **not modified**.

---

## 1. Headline

Every NIC code (NIC-2004, NIC-2008, NIC-2025) is mapped to the **most-relevant CRISIL
industry**. **Coverage = 99.6%** (6,420 / 6,447 code-version rows), comfortably past the 90%
target. Only **27 rows** (6 classes) are genuinely unmappable — extraterritorial bodies,
religious/political/membership organisations, and households-as-employers (no CRISIL industry
is even adjacent).

Each mapping carries a **relevance tier** so weak/forced links are transparent:

| tier | meaning | rows |
|---|---|---:|
| **direct** | the activity *is* this industry | 1,841 |
| **related** | trade / repair / feedstock / support of it | 1,367 |
| **adjacent** | nearest available industry (no exact match) | 979 |
| **weak** | least-bad nearest (low confidence — review) | 1,349 |
| **rollup** | a group/division taking its dominant child industry | 884 |
| *(out of coverage)* | no relevant industry | 27 |

---

## 2. How it was built

This is the result of a **multi-agent classification workflow** (67 agents, adversarially
verified), not just keyword rules:

1. **Seed (keyword rules).** A keyword/structural engine produced high-precision *direct*
   matches for the core industries (cement→2394, coal→0510, banking→6419, …) — used as priors.
2. **Classify (fan-out).** Every one of the **1,192 NIC classes** (all three versions) was
   sent to an LLM classifier in 40 batches. For each class it picked the single **most-relevant**
   CRISIL industry + up to 3 secondaries + a tier + a one-line rationale, following an explicit
   rubric (`_work/taxonomy_for_llm.md`): trade/repair/rental/support → the *product's* industry;
   crop-growing → its downstream food/textile/paper industry; finance → nearest; etc.
3. **Verify (adversarial).** The 574 borderline picks (adjacent / weak / none / rule-disagreement)
   were independently re-judged by a second pass: *"is there a better-fitting industry? is the
   tier honest?"* — corrections were merged back.
4. **Assemble.** Sub-classes **inherit** their class's mapping; groups & divisions **roll up**
   to their dominant child industry. (`_work/assemble_mapping.py`.)

**The four scoping decisions** (from you): all 3 NIC versions · map at **class** level, inherit
down · method = **LLM-assisted + confidence/tier** · and — updated this round — **maximise
coverage** (nearest relevant industry for nearly every code) rather than leaving gaps unmapped.

---

## 3. Output schema

`nic_to_crisil_industry.json` is keyed by NIC code → array of per-version rows (mirrors
`nic_lookup.json`; join on `(code, nic_version)`):

```json
"2910": [{ "nic_version":"2025", "level":"class",
  "description":"Manufacture of motor vehicles",
  "primary_industry":"cars_and_utility_vehicles", "primary_sector":"automobiles",
  "tier":"direct", "secondary_industries":["commercial_vehicles"],
  "crisil_industries":[ …rule-based detail… ], "out_of_coverage":false }]
```

- `primary_industry` / `primary_sector` / `tier` — the headline answer (what the dashboard shows).
- `secondary_industries` — other genuinely-relevant industries.
- `crisil_industries` — the earlier rule-based multi-tag detail (kept for richness/audit).
- `out_of_coverage` — true only for the 27 residual rows.

---

## 4. Coverage by NIC level & by section

| Level | mapped / total |
|---|---|
| division | 234 / 237 (99%) |
| group | 650 / 654 (99%) |
| class | 1,186 / 1,192 (99%) |
| sub-class | 4,350 / 4,364 (100%) |

Now that coverage is near-total, the **tier** is the thing to watch, not the gaps. Sections
that are largely `weak`/`adjacent` (and therefore lower-confidence) are the ones CRISIL doesn't
really track: agriculture-growing (→ downstream food industries), professional services
(→ it_enabled_services / weak), public administration, personal services, membership
organisations. Manufacturing, energy, metals, autos, finance, telecom/IT, construction,
education and trade are mostly `direct`/`related`.

Top industries by # of sub-classes: consumer_foods (527), readymade_garments (232),
household_appliances (222), media_and_entertainment (216), power_equipment (199),
construction (193), it_enabled_services (185), retailing (171), commodity_chemicals (161).

---

## 5. The dashboard

Open **`dashboard.html`** in any browser (it loads `dashboard_data.js` from the same folder —
no server or internet needed). It is fully **bidirectional**:

- **NIC code → activity + industry:** type a code (`2394`, `2910`, `0111`) → see its business
  activity across versions, NIC section, and the most-relevant CRISIL industry (+ tier badge +
  secondaries).
- **Activity → NIC codes:** type words (`cement`, `motor vehicles`, `solar energy`, `banking`)
  → ranked matching NIC codes with their industries.
- **Industry → NIC codes (reverse):** click any industry in the left **sector browser** to list
  every NIC code mapped to it.
- Filters: NIC version (2004/2008/2025) and relevance tier; click any industry chip to pivot.
- Colour-coded tier badges (green=direct … grey=weak … purple=rollup) make confidence visible.

Regenerate the data after any mapping change: `python3 _work/gen_dashboard_data.py`.

---

## 6. Caveats & review priorities

- **`weak` rows (1,349) are least-bad nearest matches** — e.g. tobacco→consumer_foods,
  weapons→steel_products, head-offices/consultancy/R&D→it_enabled_services. They satisfy the
  "map everything" goal but are low-confidence by design; filter to tier=`weak` in the dashboard
  to review them. `adjacent` (979) are nearest-fits (life insurance→banking, glass→packaging).
- **`rollup` rows (884)** assign a group/division to its *dominant* child industry — useful as a
  signal but inherently coarse (a division spans several activities).
- **6 classes / 27 rows remain unmapped** (extraterritorial, religious/political/membership orgs,
  households-as-employers) — no relevant CRISIL industry exists.
- The mapping is auditable: every row keeps its `tier`, and the class-level LLM `rationale`s are
  in `_work/llm_assignments.json`.
- Forcing ≥90% coverage necessarily creates loose links in CRISIL's non-covered domains
  (agriculture, public services, professional/personal services). The tier system is how we keep
  that honest — trust `direct`/`related`, scrutinise `adjacent`/`weak`.
