#!/usr/bin/env python3
"""NIC -> CRISIL industry crosswalk.

Method (LLM-authored rules + keyword engine, confidence-scored, auditable):
  * Each CRISIL industry has keyword rules matched against the NIC *class description*.
    Description-matching is version-safe: it works for NIC-2004 (different codes) as well
    as 2008/2025 because the wording is similar.
  * A class may map to several industries (genuine many-to-many) -- all kept, each scored.
  * Classes matching nothing -> out_of_coverage (CRISIL covers only part of the economy).
  * Sub-classes inherit their parent class's mapping, refined by their own description.
Confidence: high = class ~ this industry; medium = class broader/shared; low = weak/partial.
"""
import json, re
from collections import defaultdict, Counter

BASE = '/Users/shrayashbarnwal/Desktop/S45/nic-industry-mapping'
refs = {v: json.load(open(f'{BASE}/nic_{v}_reference.json'))['codes'] for v in ('2004','2008','2025')}
crisil = json.load(open(f'{BASE}/crisil_industries.json'))
SECTOR = {i['industry']: i['sector'] for i in crisil['industries']}

# Map against the LOOKUP's descriptions (clean titles; this is also what the interface
# will read). Supplement the 2 codes missing from the lookup (2920, 45402) from the audit
# reference so coverage is complete.
_lk = json.load(open(f'{BASE}/nic_lookup copy.json'))['entries']
look = {v: {} for v in ('2004','2008','2025')}
for _code, _arr in _lk.items():
    for _e in _arr:
        look[_e['nic_version']][_code] = _e
for _c in ('2920', '45402'):
    look['2008'][_c] = dict(refs['2008'][_c])
# 2920 is a code-alone line in the PDF; supply its canonical NIC-2008 title
look['2008']['2920']['description'] = ('Manufacture of bodies (coachwork) for motor vehicles; '
                                       'manufacture of trailers and semi-trailers')
refs = look  # the build loop below now reads clean lookup descriptions

def R(*p): return [re.compile(x, re.I) for x in p]

# rule = (industry, conf, positive patterns, negative patterns)
RULES = [
 # ---- AUTOMOBILES ----
 ('cars_and_utility_vehicles','medium', R(r'^manufacture of motor vehicles'), R(r'parts|bodies|coachwork|repair|trailer|two and three')),
 ('commercial_vehicles','medium', R(r'^manufacture of motor vehicles', r'bodies \(coachwork\)|bodies for motor vehicles'), R(r'parts and access|repair')),
 ('automotive_components','high', R(r'parts and accessories for motor vehicles|parts and accessories.*motor vehicle'), R(r'wholesale|retail|repair')),
 ('automotive_casting','low', R(r'casting of iron and steel|casting of non-ferrous metals|casting of metals'), R()),
 ('two_wheelers','high', R(r'manufacture of motorcycles|motorcycles, mopeds, scooters|manufacture of.*two wheeler'), R(r'parts|wholesale|retail sale|repair and maintenance of|bicycle')),
 ('tractors','medium', R(r'agricultural and forestry machinery|manufacture of.*tractor'), R(r'wholesale|retail|repair|renting')),
 ('farm_equipment','medium', R(r'agricultural and forestry machinery|agricultural machinery'), R(r'wholesale|retail|repair|renting')),
 ('tyres','high', R(r'rubber tyres and tubes|manufacture of.*tyre|retreading'), R(r'wholesale|retail')),
 # ---- CHEMICALS ----
 ('petrochemicals','medium', R(r'plastics and synthetic rubber in primary forms|petrochemical|manufacture of basic chemical'), R(r'pesticide|paint|soap|pharmaceutic|man-made fibre|plastic products')),
 ('commodity_chemicals','medium', R(r'manufacture of basic chemical|other chemical products|dyes and pigment'), R(r'pharmaceutic')),
 ('chlor_alkalies','low', R(r'manufacture of basic chemical|chlor|alkali|caustic|soda ash'), R(r'pharmaceutic')),
 # ---- CONSTRUCTION & CAPITAL GOODS ----
 ('construction','high', R(r'^construction of|civil engineering|specialized construction|site preparation|building completion|building installation|building of complete|demolition|electrical installation|plumbing, heat|other specialized construction|erection of'), R(r'machinery|wholesale|retail|materials, hardware|renting of construction')),
 ('construction_equipment','high', R(r'machinery for mining, quarrying and construction|earth.?moving'), R(r'renting')),
 ('power_cables','high', R(r'wires and cables|fibre optic cables|insulated wire|electric.*cable|other electronic and electric wires'), R()),
 ('power_equipment','medium', R(r'electric motors, generators, transformers|engines and turbines|steam generator|boiler'), R(r'aircraft|vehicle')),
 ('power_transformers','medium', R(r'transformer'), R()),
 ('power_transmission_towers','low', R(r'structural metal product|transmission tower|fabricated structural'), R()),
 # ---- CONSUMPTION PRODUCTS & SERVICES ----
 ('e_commerce','medium', R(r'retail sale.*via.*internet|mail.?order.*internet|e-?commerce|electronic shopping|intermediation service activities for retail'), R()),
 ('household_appliances','high', R(r'domestic appliances|household appliance'), R(r'repair|retail|wholesale|renting')),
 # ---- ENERGY ----
 ('coal','high', R(r'mining of hard coal|mining of lignite|mining of coal|mining and agglomeration of (hard )?coal|mining and agglomeration of lignite'), R()),
 ('crude_oil','high', R(r'extraction of crude petroleum'), R(r'refin|support|service activities')),
 ('natural_gas','high', R(r'extraction of natural gas|manufacture of gas|distribution of gaseous fuels'), R(r'support|extraction of crude')),
 ('oilfield_equipments_and_services','high', R(r'support activities for petroleum|service activities incidental to.*oil|service activities incidental to.*petroleum'), R()),
 ('photovoltaic_cells_and_solar_panels','high', R(r'solar cell|solar panel|photovoltaic'), R()),
 ('power','high', R(r'electric power generation|electric power transmission|production\s*,?\s*collection and distribution of electric|transmission and distribution of electric|electric power.*distribution|collection and distribution of electricity'), R(r'manufacture|steam and|equipment|machinery|broker')),
 ('refining_and_marketing','high', R(r'refined petroleum|petroleum refin'), R()),
 ('solar_energy','medium', R(r'renewable sources.*solar|solar.*power generation|electric power generation activities from renewable'), R()),
 ('wind_energy','medium', R(r'renewable sources.*wind|wind.*power|electric power generation activities from renewable'), R()),
 # ---- FINANCIALS ----
 ('banking','high', R(r'central banking|monetary intermediation'), R(r'auxiliary|fund|non- ?money')),
 ('microfinance','low', R(r'micro.?finance|micro.?credit|other credit granting'), R()),
 ('retail_finance_auto','low', R(r'financial leasing|other credit granting'), R()),
 ('retail_finance_housing','low', R(r'other credit granting|housing finance'), R()),
 # ---- FOOD & BEVERAGES ----
 ('consumer_foods','medium', R(r'bakery products|cocoa, chocolate and sugar confectionery|macaroni, noodles|prepared meals and dishes|other food products|processing and preserving of fruit|manufacture of.*food products n'), R(r'oils and fats|dairy|^manufacture of sugar|grain mill|animal feed|beverage|tobacco|starch')),
 ('dairy_and_milk_products','high', R(r'dairy product'), R(r'wholesale|retail')),
 ('distillers_and_brewers','high', R(r'distilling, rectifying|manufacture of wines|manufacture of beer|manufacture of malt|spirits|brewer|distiller'), R(r'soft drink|mineral water|wholesale|retail')),
 ('edible_oils','high', R(r'vegetable and animal oils and fats|edible oil|vegetable oil'), R(r'wholesale|retail')),
 ('rice','medium', R(r'grain mill products|rice mill'), R()),
 ('sugar','high', R(r'^manufacture of sugar'), R(r'confectionery')),
 ('tea','high', R(r'processing of coffee and tea|manufacture of.*tea\b|\btea\b'), R(r'retail|wholesale|growing')),
 # ---- HEALTHCARE ----
 ('pharmaceuticals','high', R(r'pharmaceutical|medicinal chemical|botanical products'), R(r'retail|wholesale|growing|crops')),
 ('bulk_drugs','medium', R(r'pharmaceutical|active pharmaceutical|bulk drug'), R(r'retail|wholesale|growing|crops')),
 ('biopharmaceuticals','medium', R(r'pharmaceutical|biological|vaccine'), R(r'retail|wholesale|growing|crops')),
 ('diagnostic_centres','medium', R(r'other human health activities|medical.*laborator|diagnostic|patholog'), R(r'veterinary')),
 ('hospitals','high', R(r'hospital activities'), R(r'veterinary')),
 # ---- INDUSTRIALS ----
 ('cement','high', R(r'manufacture of cement|cement, lime and plaster'), R(r'articles of|wholesale|retail')),
 ('ceramic_tiles','high', R(r'clay building material|ceramic.*tile|porcelain and ceramic|refractory|glazed.*tile'), R()),
 ('fertilisers','high', R(r'fertilizer|fertiliser|nitrogen compound'), R(r'mining of|wholesale|retail')),
 ('packaging','medium', R(r'corrugated paper and paperboard|containers of paper|packaging activities|manufacture of plastic products|manufacture of.*containers of'), R()),
 ('paper','high', R(r'pulp, paper and paperboard|manufacture of paper|articles of paper and paperboard'), R(r'wholesale|retail')),
 # ---- INFRASTRUCTURE ----
 ('airport_infrastructure','high', R(r'incidental to air transport|airport'), R()),
 ('cold_chain','low', R(r'cold storage|refrigerated.*storage|cold chain'), R()),
 ('container_freight_stations_and_inland_container_depots','medium', R(r'cargo handling|container.*depot|inland container'), R()),
 ('housing','medium', R(r'construction of residential|residential.*building|real estate activities with own'), R()),
 ('ports','high', R(r'incidental to water transport|port and harbour|operation of ports'), R()),
 ('roads_and_highways','high', R(r'construction of roads|roads and railways|highway'), R()),
 ('telecom_towers_and_allied_services','low', R(r'other telecommunication activities|telecom.*tower'), R()),
 ('warehousing','high', R(r'warehousing and storage|storage and warehousing|warehous'), R(r'incidental|regulation|manufacture')),
 # ---- METALS ----
 ('aluminium','medium', R(r'manufacture.*aluminium|\baluminium\b|basic precious and.*non-ferrous'), R(r'mining|\bore|wholesale|retail|wire|cable|waste|scrap|recovery')),
 ('copper','medium', R(r'manufacture.*copper|\bcopper\b|basic precious and.*non-ferrous'), R(r'mining|\bore|wholesale|retail|wire|cable|waste|scrap|recovery')),
 ('ferro_alloys','medium', R(r'ferro.?alloy|manufacture of basic iron and steel'), R()),
 ('steel_intermediates','high', R(r'manufacture of basic iron and steel|crude steel|pig iron'), R()),
 ('steel_pipes','medium', R(r'manufacture of basic iron and steel|steel.*tube|steel.*pipe|tubes.*pipes'), R()),
 ('steel_products','medium', R(r'manufacture of basic iron and steel|structural metal product|other fabricated metal product'), R()),
 # ---- RETAIL & OTHER SERVICES ----
 ('educational_services','high', R(r'education|educational support|tutor|driving school|sports and recreation education'), R(r'regulation')),
 ('gems_and_jewellery','high', R(r'manufacture.*jewellery|imitation jewellery|cutting.*gem|working of diamond|jewellery and related'), R(r'retail|wholesale|department')),
 ('retailing','medium', R(r'retail sale|retail trade|non-specialized retail'), R(r'wholesale|automotive fuel|repair')),
 # ---- TECHNOLOGY, MEDIA & TELECOM ----
 ('it_services','high', R(r'computer programming|computer consultancy|software publishing|software consultancy|information technology and computer service|computer facilities management|other computer'), R(r'wholesale|retail|repair|manufacture')),
 ('it_enabled_services','high', R(r'call centre|call center|data processing|computing infrastructure|hosting'), R(r'manufacture')),
 ('media_and_entertainment','high', R(r'motion picture|television programme|sound recording|broadcasting|radio broadcast|news agency|video.*production|programme production'), R(r'manufacture|equipment|telecommunication')),
 ('telecom_services','high', R(r'wired, wireless, and satellite telecommunication|telecommunication activities|telecom'), R(r'manufacture|equipment|reselling')),
 ('telecom_data_services','medium', R(r'telecommunication reselling|data.*telecommunication|telecommunication.*data'), R(r'manufacture')),
 # ---- TEXTILES ----
 ('cotton_yarn','high', R(r'preparation and spinning of textile|spinning of.*fib(re|er)|cotton.*yarn|cotton spinning'), R()),
 ('man_made_fibres','high', R(r'man-made fib(re|er)|synthetic.*fib(re|er)|artificial fib(re|er)'), R()),
 ('readymade_garments','high', R(r'wearing apparel|knitted and crocheted apparel|manufacture of.*garment'), R(r'articles of fur|knitted and crocheted fabric|repair|retail|wholesale')),
 # ---- TRANSPORTATION ----
 ('domestic_freight_transportation_services','high', R(r'freight transport by road|freight rail transport|transport via pipeline|goods transport by road'), R(r'passenger')),
 ('shipping','high', R(r'sea and coastal.*water transport|inland.*water transport|water transport'), R(r'incidental|support|renting')),
 # ---- TRAVEL ----
 ('airline_services','high', R(r'passenger air transport|freight air transport|scheduled air transport|\bair transport'), R(r'incidental|support|manufacture|renting')),
 ('hotels','high', R(r'hotels and similar accommodation|short.?term accommodation|short.?stay accommodation|hotels;|hotels and restaurants|hotels, camps'), R(r'food and beverage serving|camping ground|real estate|regulation')),
]

def match_industries(desc):
    out = []
    for ind, conf, pos, neg in RULES:
        if any(p.search(desc) for p in pos) and not any(n.search(desc) for n in neg):
            out.append((ind, conf))
    return out

# ---- build class-level map, then subclass inheritance+refine ----
mapping = defaultdict(list)  # code -> list of per-version entries
class_ind = {}               # (version, classcode) -> [(ind,conf)]
for v in ('2004','2008','2025'):
    ref = refs[v]
    for code, e in ref.items():
        if e['level'] == 'class':
            class_ind[(v, code)] = match_industries(e['description'])
    for code, e in ref.items():
        lvl = e['level']
        if lvl == 'class':
            inds = [(ind, c, 'class-rule') for ind, c in class_ind[(v, code)]]
        elif lvl == 'subclass':
            own = match_industries(e['description'])
            parent = class_ind.get((v, code[:4]), [])
            merged = {}                                  # industry -> (conf, basis)
            for ind, c in parent: merged[ind] = (c, 'inherited-from-class')
            for ind, c in own:     merged[ind] = (c, 'subclass-rule')   # own desc wins
            inds = [(ind, c, b) for ind, (c, b) in merged.items()]
        else:  # group/division -> roll up the union of descendant class industries
            seen = {}
            for cc, lst in class_ind.items():
                if cc[0] == v and cc[1].startswith(code):
                    for ind, c in lst: seen.setdefault(ind, c)
            inds = [(ind, c, 'rollup-from-children') for ind, c in seen.items()]
        crow = [{'industry': i, 'sector': SECTOR[i], 'confidence': c, 'basis': b}
                for i, c, b in sorted(inds, key=lambda x: ('high','medium','low').index(x[1]))]
        mapping[code].append({'nic_version': v, 'level': lvl,
                              'description': e['description'],
                              'crisil_industries': crow,
                              'out_of_coverage': len(crow) == 0})

# ---- coverage + conflict stats ----
cov = {}
for v in ('2004','2008','2025'):
    lv = Counter(); mp = Counter()
    for rows in mapping.values():
        for r in rows:
            if r['nic_version'] != v: continue
            lv[r['level']] += 1
            if not r['out_of_coverage']: mp[r['level']] += 1
    cov[v] = {l: f"{mp[l]}/{lv[l]}" for l in ('division','group','class','subclass')}
print("=== COVERAGE (mapped/total) ==="); [print(' ',v,cov[v]) for v in cov]

# per-industry footprint (class codes per version) for the report
footprint = defaultdict(lambda: defaultdict(list))
for (v, code), inds in class_ind.items():
    for ind, c in inds:
        footprint[ind][v].append(code)
footprint = {i: {v: sorted(footprint[i].get(v, [])) for v in ('2004','2008','2025')}
             for i in sorted(SECTOR)}

# ---- write final deliverable ----
total_rows = sum(len(r) for r in mapping.values())
mapped_rows = sum(1 for r in mapping.values() for x in r if not x['out_of_coverage'])
out = {
  'meta': {
    'description': 'NIC code -> CRISIL Research industry mapping (all NIC versions 2004/2008/2025).',
    'method': 'LLM-authored keyword rules matched against NIC class descriptions (version-safe), '
              'confidence-scored and auditable. Mapped at CLASS (4-digit) level; sub-classes inherit '
              'their class mapping and are refined by their own description. Descriptions are taken '
              'from nic_lookup (clean titles).',
    'crisil_taxonomy': 'crisil_industries.json (16 sectors, 78 industries; CRISIL NBFC report-tools excluded).',
    'nic_versions': ['2004', '2008', '2025'],
    'granularity': 'class (4-digit); subclass inherits + refines',
    'non_covered_policy': "out_of_coverage=true when no directly-relevant CRISIL industry exists "
                          "(CRISIL covers only part of the economy; codes are NOT force-fit).",
    'confidence_levels': {
        'high': 'NIC class is essentially this industry (1:1, or industry == the class).',
        'medium': 'class belongs to this industry but is broader, or is shared among a few industries.',
        'low': 'weak / partial / sub-segment of a broad class.'},
    'many_to_many': 'A class/subclass may map to several industries (kept, each scored) when NIC does '
                    'not separate them (e.g. basic chemicals -> petrochemicals + commodity_chemicals + '
                    'chlor_alkalies; basic iron & steel -> steel_intermediates + steel_products + steel_pipes).',
    'coverage': cov,
    'rows_total': total_rows, 'rows_mapped': mapped_rows,
    'rows_out_of_coverage': total_rows - mapped_rows,
    'caveats': [
        'Keyword/structural mapping is a strong first pass, not a hand-verified gold standard; '
        'low/medium-confidence and many-to-many rows should be human-reviewed before high-stakes use.',
        'Some narrow CRISIL industries (e.g. chlor_alkalies, bulk_drugs, steel_pipes) are sub-segments '
        'of a broader NIC class and cannot be isolated at class level; they share their parent class.',
        'cold_chain has no dedicated NIC class; it is captured only at sub-class level (refrigerated storage).',
        'Does not modify nic_lookup.json. Includes the 2 codes (2920, 45402) missing from the lookup.'],
  },
  'mapping': dict(mapping),
}
json.dump(out, open(f'{BASE}/nic_to_crisil_industry.json', 'w'), ensure_ascii=False, indent=1)
json.dump(footprint, open(f'{BASE}/_work/footprint.json', 'w'), ensure_ascii=False, indent=1)
print(f"\nwrote nic_to_crisil_industry.json  ({total_rows} rows, {mapped_rows} mapped, "
      f"{total_rows-mapped_rows} out_of_coverage)")
