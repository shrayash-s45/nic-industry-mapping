# CRISIL Industry taxonomy (78 industries, 16 sectors) — classification rubric

You assign each NIC activity to the **most relevant** CRISIL industry below. Use the exact
`industry` slug. Pick ONE `primary` and 0–3 `secondary` industries. Also give a relevance
`tier` and a one-line `rationale`.

## Relevance tiers
- **direct** — the activity IS this industry (manufacture/operation of the thing itself).
- **related** — strongly tied: wholesale/retail/repair/rental of the product; growing the crop
  that feeds the industry; support/auxiliary services to the industry.
- **adjacent** — same broad domain, nearest available industry (no exact match exists).
- **weak** — no good fit anywhere; least-bad nearest industry chosen only to give coverage.
- Use **primary="none"** ONLY if truly nothing is even adjacent (avoid it; prefer "weak").

## Mapping policy (important — we want ≥90% of codes mapped)
- Trade/repair/rental/support of a product → that PRODUCT's industry (tier related).
  e.g. "Wholesale of pharmaceuticals" → pharmaceuticals; "Repair of motor vehicles" →
  cars_and_utility_vehicles; "Retail sale of footwear" → readymade_garments (related).
- Growing a crop → its downstream industry: sugarcane→sugar; cotton/jute fibre→cotton_yarn;
  oilseeds/groundnut/soyabean→edible_oils; tea/coffee→tea; rice/paddy→rice; cereals/pulses/
  vegetables/fruits/spices→consumer_foods; livestock/dairy cattle→dairy_and_milk_products;
  poultry/other animals/fishing/aquaculture→consumer_foods; forestry/logging→paper.
- Finance/insurance/auxiliary → nearest: deposits/lending banks→banking; vehicle loans→
  retail_finance_auto; home loans→retail_finance_housing; microcredit→microfinance; insurance
  & market infra & broking → banking (adjacent, no insurance industry exists).
- Real estate → housing. Arts/sport/recreation/gambling/cultural → media_and_entertainment.
- Education → educational_services. Hospitals/clinics→hospitals; labs/diagnostics→diagnostic_centres;
  residential care/social work→hospitals (adjacent).
- Professional services (legal, accounting, architecture, advertising, consulting, R&D, design,
  veterinary) usually have NO CRISIL industry → choose nearest with tier weak/adjacent
  (e.g. IT/data-heavy→it_enabled_services; otherwise weak).
- Public admin/defence/membership orgs/personal services (hair, funeral, laundry)/households/
  extraterritorial → usually weak. Pick the least-bad nearest; prefer weak over "none".

## The 78 industries

### automobiles
- automotive_casting — castings (iron/steel/non-ferrous) used in vehicles
- automotive_components — auto parts & accessories
- cars_and_utility_vehicles — passenger cars, UVs, jeeps
- commercial_vehicles — trucks, buses, LCVs, vehicle bodies/coachwork, trailers
- farm_equipment — agricultural machinery & implements (non-tractor)
- tractors — agricultural tractors
- two_wheelers — motorcycles, scooters, mopeds
- tyres — tyres, tubes, retreading

### chemicals
- chlor_alkalies — caustic soda, chlorine, soda ash
- commodity_chemicals — bulk/basic industrial chemicals, dyes, other chemical products
- petrochemicals — petrochemicals, plastics & synthetic rubber in primary form

### construction_and_capital_goods
- construction — buildings, civil engineering, specialised construction trades
- construction_equipment — construction/mining/earthmoving machinery
- power_cables — electric wires & cables, fibre-optic cables
- power_equipment — power generation/T&D equipment: turbines, generators, motors, boilers, switchgear
- power_transformers — transformers
- power_transmission_towers — fabricated structural steel towers/masts

### consumption_products_and_services
- e_commerce — internet/online retail, retail intermediation platforms
- household_appliances — white goods & domestic appliances (fridge, washing machine, AC, fans)

### energy
- coal — coal & lignite mining
- crude_oil — crude petroleum extraction
- natural_gas — natural gas extraction, city-gas/gas distribution
- oilfield_equipments_and_services — oil & gas field support services and equipment
- photovoltaic_cells_and_solar_panels — solar cells, modules, PV inverters
- power — electricity generation, transmission & distribution (conventional)
- refining_and_marketing — petroleum refining & fuel marketing
- solar_energy — solar power generation
- wind_energy — wind power generation

### financials
- banking — banks, monetary intermediation, insurance, market infra, broking (nearest financial)
- microfinance — microcredit/microfinance lending
- retail_finance_auto — vehicle/auto finance
- retail_finance_housing — housing finance

### food_and_beverages
- consumer_foods — packaged/processed foods: bakery, confectionery, snacks, prepared meals, processed fruit/veg/meat
- dairy_and_milk_products — milk & dairy products
- distillers_and_brewers — spirits, wine, beer, malt (alcoholic beverages)
- edible_oils — vegetable & animal oils and fats
- rice — rice milling/processing; grain milling
- sugar — sugar manufacture (and sugarcane)
- tea — tea (and coffee) processing/growing

### healthcare
- biopharmaceuticals — biologics/vaccines (subset of pharma)
- bulk_drugs — active pharmaceutical ingredients/APIs (subset of pharma)
- diagnostic_centres — medical labs, pathology, diagnostic imaging
- hospitals — hospitals, clinics, medical practice, nursing/residential care, social work
- pharmaceuticals — formulations/medicines manufacture (default pharma)

### industrials
- cement — cement, lime, plaster
- ceramic_tiles — ceramic/clay tiles, sanitaryware, porcelain, refractories
- fertilisers — fertilisers & nitrogen compounds
- packaging — packaging: paper/board cartons, plastic packaging, metal cans, glass containers
- paper — pulp, paper & paperboard, paper articles

### infrastructure
- airport_infrastructure — airport operation & air-transport support
- cold_chain — refrigerated/cold storage warehousing
- container_freight_stations_and_inland_container_depots — CFS/ICD, cargo & container handling
- housing — residential real estate, real estate activities
- ports — port & harbour operation, water-transport support
- roads_and_highways — road & highway construction/operation
- telecom_towers_and_allied_services — telecom passive infra (towers)
- warehousing — warehousing & storage (general)

### metals
- aluminium — aluminium smelting/products
- copper — copper smelting/products
- ferro_alloys — ferro alloys
- steel_intermediates — crude/basic iron & steel, pig iron, sponge iron, billets
- steel_pipes — steel tubes & pipes
- steel_products — finished steel: bars, rods, sheets, structural steel, fabricated metal

### retail_and_other_services
- educational_services — education at all levels, coaching, training, ed-support
- gems_and_jewellery — jewellery, gem cutting, diamonds (manufacture)
- retailing — retail trade (stores/markets) of any goods (general retail proxy)

### technology_media_and_telecomunication
- it_enabled_services — BPO/call centres, data processing, hosting, computing infrastructure
- it_services — software development, IT consultancy, software publishing
- media_and_entertainment — film, TV, radio, music, news, broadcasting, arts, sports, recreation, gaming
- telecom_data_services — telecom data services, reselling
- telecom_services — telecom operators (wired/wireless/satellite)

### textiles
- cotton_yarn — spinning of cotton/textile fibres into yarn
- man_made_fibres — man-made/synthetic/artificial fibres
- readymade_garments — apparel/garments; also textile articles, footwear, leather goods (nearest)

### transportation
- domestic_freight_transportation_services — road/rail/pipeline freight, logistics
- shipping — sea/coastal/inland water transport

### travel
- airline_services — passenger & freight air transport
- hotels — hotels & accommodation (and restaurants/food service, nearest)
