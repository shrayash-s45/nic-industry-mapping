# Classifying a company into a CRISIL industry — from name, website & description

This explains how to assign a **company** to the most-relevant **CRISIL Research industry** when
the input is **{business name, website, business description}** instead of a NIC code. It uses the
**same target taxonomy and relevance tiers** as the NIC→CRISIL mapping in this repo — only the
*input signal* is different (company metadata, not an official classification code).

- **The industry list (pick from these only):** [`crisil_industries.json`](crisil_industries.json)
  — 16 sectors, 78 industries. Scope of each industry: [`_work/taxonomy_for_llm.md`](_work/taxonomy_for_llm.md).
- **Reference mapping (if a NIC code is also available):** [`nic_to_crisil_industry.json`](nic_to_crisil_industry.json).

---

## 1. Output (what the classifier returns)

For each company:

```json
{
  "primary_industry":   "<one of the 78 slugs, or 'none'>",
  "primary_sector":     "<its parent sector>",
  "secondary_industries": ["<0-3 other relevant slugs>"],
  "relevance_tier":     "direct | related | adjacent | weak",
  "confidence":         "high | medium | low",
  "rationale":          "one line citing the deciding signal"
}
```

`primary_industry` **must** be an exact slug from `crisil_industries.json` (or `"none"`).

---

## 2. The three inputs — what each is worth

Rank the signals; the **description** dominates, the name and website corroborate.

| Input | How to use it | Caution |
|---|---|---|
| **business_description** | **Primary signal.** Find the core revenue activity — the *verb + object*: "**manufactures** cement", "**operates** hospitals", "**develops** enterprise software", "**lends** to homebuyers". | Marketing fluff ("leading", "innovative") is noise — extract the concrete product/service. |
| **business_name** | Corroboration / tie-breaker. Names often encode the line of business: "…Cements Ltd", "…Pharma", "…Steels", "…Motors", "…Hotels", "…Finance". | Never decide on the name alone — generic/holding names ("ABC Enterprises", "XYZ Holdings") reveal nothing; brand names can mislead. |
| **website** | Corroboration. Domain keywords and, if available, product/category pages or tagline ("solar EPC", "logistics", "diagnostics"). TLDs (.bank) are weak hints. | A domain is not proof; use it to confirm, not to decide. |

If two inputs conflict (e.g. name says "Motors" but the description says they run taxi fleets),
**trust the description** (actual activity) over the name.

---

## 3. Decision procedure

1. **Find the primary economic activity** — what the company actually *makes or does* to earn
   revenue. For a diversified group, pick the **dominant segment**; capture other real segments as
   `secondary_industries`.
2. **Map it to the most specific industry** using the scope rubric (`_work/taxonomy_for_llm.md`)
   and the cue table below. Prefer the **maker/operator** of a product over trade/services around
   it — *unless the company itself is the trader/servicer* (then map to that product's industry with
   tier = `related`, or to `retailing` for a general retailer).
3. **Assign the relevance tier** (see §4).
4. **Assign confidence**: `high` = description is explicit and unambiguous; `medium` = inferred from
   name/website, or the activity is a sub-segment of a broad industry; `low` = a guess / thin input.
5. **Handle no-fit:** if the company is in a domain CRISIL doesn't track (law firm, ad agency,
   government body, NGO, staffing, generic consulting), either set `primary_industry: "none"` (honest
   "out of coverage") **or**, if you must always assign something, pick the nearest with
   `tier: "weak"` and say so. Decide this policy up front and apply it consistently.

---

## 4. Relevance tiers (same as the NIC mapping)

| Tier | The company… | Example |
|---|---|---|
| **direct** | *is* this industry (makes/operates the thing) | A cement manufacturer → `cement` |
| **related** | trades / repairs / supplies / finances / feeds the industry | A cement dealer, or a limestone miner → `cement` |
| **adjacent** | nearest available industry (no exact match exists) | A life insurer → `banking` (no insurance industry) |
| **weak** | only a loose fit (domain CRISIL doesn't really cover) | A management-consulting firm → `it_enabled_services` |

Trust `direct`/`related`; treat `adjacent`/`weak` as "best available — review before high-stakes use."

---

## 5. Cue table (description signal → industry)

Representative, not exhaustive — the full scope of all 78 industries is in `_work/taxonomy_for_llm.md`.

| If the company's core activity is… | primary_industry |
|---|---|
| Cement / clinker / RMC | `cement` |
| Passenger cars, SUVs, jeeps | `cars_and_utility_vehicles` |
| Trucks, buses, LCVs, vehicle bodies | `commercial_vehicles` |
| Auto parts / components | `automotive_components` · `tyres` (tyres) |
| Two-wheelers (motorcycles/scooters) | `two_wheelers` |
| Tractors / farm machinery | `tractors` · `farm_equipment` |
| Steel (TMT, HR/CR coil, billets) / pipes | `steel_products` · `steel_intermediates` · `steel_pipes` |
| Aluminium / copper / other non-ferrous | `aluminium` · `copper` |
| Basic / commodity / petrochemicals | `commodity_chemicals` · `petrochemicals` · `chlor_alkalies` |
| Fertilisers | `fertilisers` |
| Paper & packaging | `paper` · `packaging` |
| Ceramic tiles / sanitaryware | `ceramic_tiles` |
| Pharma formulations / APIs / biologics | `pharmaceuticals` · `bulk_drugs` · `biopharmaceuticals` |
| Hospitals / clinics; diagnostic labs | `hospitals` · `diagnostic_centres` |
| Sugar / edible oils / dairy / tea / packaged foods / alcoholic beverages | `sugar` · `edible_oils` · `dairy_and_milk_products` · `tea` · `consumer_foods` · `distillers_and_brewers` |
| Coal / crude oil / natural gas / refining / oilfield services | `coal` · `crude_oil` · `natural_gas` · `refining_and_marketing` · `oilfield_equipments_and_services` |
| Power generation / T&D; solar; wind; solar cells | `power` · `solar_energy` · `wind_energy` · `photovoltaic_cells_and_solar_panels` |
| Power cables / transformers / power equipment / construction equipment | `power_cables` · `power_transformers` · `power_equipment` · `construction_equipment` |
| Bank / NBFC lending; home loans; vehicle loans; microfinance | `banking` · `retail_finance_housing` · `retail_finance_auto` · `microfinance` |
| Software / IT services; BPO / call centre / data centre | `it_services` · `it_enabled_services` |
| Telecom operator | `telecom_services` · `telecom_data_services` |
| Film / TV / music / news / OTT / gaming | `media_and_entertainment` |
| Apparel / garments / footwear; cotton yarn; man-made fibre | `readymade_garments` · `cotton_yarn` · `man_made_fibres` |
| EPC / civil construction; residential real estate; roads | `construction` · `housing` · `roads_and_highways` |
| Hotels; airlines; shipping; road/rail freight & logistics | `hotels` · `airline_services` · `shipping` · `domestic_freight_transportation_services` |
| Ports; warehousing; cold storage; airports; CFS/ICD | `ports` · `warehousing` · `cold_chain` · `airport_infrastructure` · `container_freight_stations_and_inland_container_depots` |
| Online retail / marketplace; appliances; gems & jewellery; general retail; education | `e_commerce` · `household_appliances` · `gems_and_jewellery` · `retailing` · `educational_services` |

---

## 6. Tricky cases

- **Conglomerates / holding companies** → the **dominant** revenue segment is `primary`; list other
  real segments as `secondary_industries`. If no segment dominates, pick the largest and mark
  `confidence: low`.
- **Distributors / dealers / retailers of a product** → that product's industry, `tier: related`
  (e.g. a steel trading house → `steel_products`, related). A general multi-category retailer →
  `retailing`.
- **Pure brand / holding names with an uninformative description** → rely on website; if still
  unclear, `confidence: low` and flag for human review (don't guess a specific industry).
- **New-economy / startups** → map to the nearest: lending fintech → `banking`/`retail_finance_*`;
  edtech → `educational_services`; food-delivery / online marketplace → `e_commerce`; SaaS →
  `it_services`; healthtech diagnostics → `diagnostic_centres`.
- **Insurance / broking / asset management** → `banking` (no dedicated insurance industry), `adjacent`.
- **Services with no CRISIL industry** (legal, accounting, advertising, staffing, generic
  consulting, R&D, government, NGOs) → `none`, or nearest with `tier: weak` under a force-coverage
  policy.

---

## 7. Ready-to-use LLM prompt

Drop this into an LLM with the taxonomy attached:

> **System:** You classify Indian companies into the CRISIL Research industry list. You are given
> the full taxonomy (slug, sector, one-line scope) from `crisil_industries.json` /
> `taxonomy_for_llm.md`. For each company, return JSON with `primary_industry` (exact slug or
> "none"), `secondary_industries` (0–3), `relevance_tier` (direct/related/adjacent/weak),
> `confidence` (high/medium/low), and a one-line `rationale`.
> Rules: decide from the **business_description** first (the actual product/service that earns
> revenue); use **name** and **website** only to corroborate. Map trade/repair/supply/finance of a
> product to that product's industry (`related`). For a diversified group, use the dominant segment
> as primary and others as secondaries. Use the nearest industry with an honest tier when there is no
> exact match; use "none" only when nothing is even adjacent. Never invent a slug outside the list.
>
> **User:** `{ "business_name": "...", "website": "...", "business_description": "..." }`

---

## 8. Worked examples

| Input (name · description) | Output |
|---|---|
| **UltraTech Cement** · "India's largest manufacturer of grey cement, white cement and ready-mix concrete" | `cement` · direct · high |
| **Sun Pharmaceutical Industries** · "manufactures generic & specialty formulations and active pharmaceutical ingredients" | `pharmaceuticals` (primary) · `bulk_drugs` (secondary) · direct · high |
| **HDFC Bank** · "private-sector bank offering retail and corporate banking" | `banking` · direct · high |
| **Zomato** · "online food-delivery and restaurant-discovery platform" | `e_commerce` · adjacent · medium |
| **TVS Motor** · "manufactures motorcycles, scooters and mopeds" | `two_wheelers` · direct · high |
| **Steelco Traders** · "wholesale distributor of TMT bars and structural steel" | `steel_products` · related · medium |
| **LIC** · "life insurance and annuity products" | `banking` · adjacent · medium |
| **Khaitan & Co** · "full-service corporate law firm" | `none` (or `it_enabled_services`/weak under force-coverage) · low |

---

## 9. Relationship to the NIC mapping in this repo

Same 78-industry taxonomy, same tier system. The NIC→CRISIL mapping
(`nic_to_crisil_industry.json`) classifies by **official activity code**; this guide classifies by
**company metadata**. If you have both a NIC code *and* company text, classify with this rubric and
**cross-check** against the code's mapping in `nic_to_crisil_industry.json` — agreement raises
confidence; disagreement is worth a human look.
