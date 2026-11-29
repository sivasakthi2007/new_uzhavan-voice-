# UZHAVAN360 — Feature–Product–Visual–Action Mapping

This document defines the real-world agricultural context, domain categories, visual strategy, Tamil/English microcopy, backend schema/APIs, and clickable user actions for every UZHAVAN360 feature prior to UI implementation.

> Visual System Rule: Every visual must serve a clear functional role:
> - **Real Product / Crop Photographs**: Used when farmers or FPO staff identify crops, produce lots, farm inputs/equipment, or verified crop symptoms.
> - **Contextual Illustrations / Flow Diagrams**: Used when showing multi-step agricultural processes, crop stages, logistics movement, escalation workflows, and settlement breakdowns.
> - **Zero Decorative Stock / Invented Numbers**: Never fabricate market prices, yields, or product specs; show actual database values or explicit `"Not recorded"` states.
> - **No V-LINK**: Completely excluded across all modules.

---

## 1. Market (`சந்தை & விற்பனை`)

| Aspect | Specification |
| --- | --- |
| **Real-World Objects & People** | Paddy (`நெல்` — ADT 45, CR 1009), Banana (`வாழை` — Poovan), Coconut (`தேங்காய்`), Vegetables (`காய்கறிகள்` — Tomato PKM 1), Harvest Lots (`விளைச்சல் தொகுப்பு`), Rice Mills / Wholesalers, FPO Market Coordinators |
| **Categories & Subcategories** | **Crop Produce Categories**: Paddy (`நெல்`), Banana (`வாழை`), Coconut (`தேங்காய்`), Vegetables (`காய்கறிகள்`)<br>**Operational Views**: Buyer Requirements (`வாங்குபவர் தேவை`), Price Reference (`சந்தை விலை`), FPO Produce Aggregation / Pre-Order Commitment (`அறுவடை முன்பதிவு`) |
| **Visual Mapping** | - Real crop photographs (`/images/crops/paddy.png`, `banana.png`, `coconut.png`, `vegetables.png`) for clickable category filter tiles & listing thumbnails<br>- Contextual flow diagram: `Farmer Expected Harvest → FPO Collective Lot → Buyer Order Confirmation` |
| **Tamil Title & 2–3 Word Description** | - `நெல்` — *தரமான நெல் ரகங்கள்*<br>- `வாழை` — *புத்தம்புது வாழை தார்கள்*<br>- `தேங்காய்` — *முற்றிய தேங்காய் காய்கள்*<br>- `காய்கறிகள்` — *தக்காளி மற்றும் காய்கள்*<br>- Section: `சந்தை இணைப்பு` — *நேரடி வாங்குபவர் இணைப்பு* |
| **Clickable Visual Actions** | Clicking any crop visual tile filters both Buyer Requirements and FPO Harvest Lots to that crop (`All` clears filter); clicking a Harvest Lot's **Commit Produce** (`விளைச்சலை இணை`) submits a pledge to `POST /api/aggregation/{group_id}/pledge`. On FPO view (`FpoBuyersPage`, `FpoAggregationPage`), crop tiles filter requirements and lots and open pre-filled forms. |
| **Database Fields & API** | Tables: `aggregation_groups`, `aggregation_items`, `buyers`, `buyer_requirements` (`crop_name`, `variety`, `quantity_kg`, `reference_market_price_per_kg`, `buyer_offer_price_per_kg`, `confirmed_price_per_kg`, `delivery_location`, `expected_delivery_date`, `connection_status`)<br>APIs: `GET /api/buyer-requirements`, `GET /api/aggregation`, `POST /api/aggregation/{id}/pledge`, `POST /api/buyers`, `POST /api/buyer-requirements`, `POST /api/aggregation`, `PUT /api/aggregation/{id}` |

---

## 2. Farm Management (`என் பண்ணை & அறுவடை`)

| Aspect | Specification |
| --- | --- |
| **Real-World Objects & People** | Cultivated Land Plots (`வயல் நிலம்`), Active Crops (`நெல்`, `வாழை`, `தக்காளி`), Seed Varieties, Soil (`Alluvial Clay Loam`, `Red Loam`), Canal/Drip Irrigation (`நீர்ப்பாசனம்`), Expected Harvest (`எதிர்பார்க்கப்படும் அறுவடை`), Harvest Output (`அறுவடை பதிவுகள்`), Farmers & FPO Field Officers |
| **Categories & Subcategories** | **Plots** (`நில விவரம்`) • **Active Crops & Growth Stages** (`பயிர் வளர்ச்சி நிலை`: Sowing `விதைப்பு`, Tillering/Vegetative `வளர்ச்சி`, Flowering `பூக்கும் நிலை`, Harvest Ready `அறுவடைத் தயார்`) • **Expected Harvest & Harvest Records** (`அறுவடை பதிவு`) |
| **Visual Mapping** | - Real crop photos on each crop card<br>- Interactive clickable **Crop Lifecycle Diagram** (`CropLifecycleDiagram`) showing sowing → vegetative → flowering → harvest stages<br>- Clickable section tabs/tiles on `MyFarmPage` (`Plots & Crops`, `Harvest Records`, `Farm Resources`) |
| **Tamil Title & 2–3 Word Description** | - `வயல் நிலம்` — *நில அளவு, மண்*<br>- `பயிர் நிலை` — *விதைப்பு முதல் அறுவடை*<br>- `அறுவடை பதிவு` — *மகசூல் எடை, தரம்* |
| **Clickable Visual Actions** | Clicking a growth stage in `CropLifecycleDiagram` filters or updates the selected crop's `crop_stage`; clicking **Record Harvest** opens/submits `POST /api/harvest-records` linked to the chosen `crop_id`; clicking **Edit Crop** updates `PUT /api/crops/{id}`. |
| **Database Fields & API** | Tables: `farms`, `crops`, **`harvest_records`** (`id`, `farmer_id`, `farm_id`, `crop_id`, `crop_name`, `variety`, `harvest_date`, `quantity_kg`, `quality_grade`, `storage_location`, `notes`)<br>APIs: `GET/POST/PUT /api/farms`, `GET/POST/PUT /api/crops`, `GET/POST /api/harvest-records` |

---

## 3. Farm Resources (`பண்ணை வளங்கள் & கருவிகள்`)

| Aspect | Specification |
| --- | --- |
| **Real-World Objects & People** | Certified Seeds (`விதைகள்`), Organic/Soil Inputs (`உரங்கள்`), Battery/Knapsack Sprayers (`தெளிப்பான்கள்`), Compact Tractors & Cultivators (`டிராக்டர் & கருவிகள்`), Drip Irrigation Laterals & Borewell Motors (`நீர்ப்பாசன கருவிகள்`) |
| **Categories & Subcategories** | - `inputs` (**Seeds & Fertilizers** / `விதை & உரம்`)<br>- `machinery` (**Tractors & Sprayers** / `டிராக்டர் & தெளிப்பான்`)<br>- `irrigation` (**Irrigation Equipment** / `நீர்ப்பாசன கருவிகள்`) |
| **Visual Mapping** | - Real product photos (`/images/resources/seeds-fertilizer.png`, `sprayer.png`, `tractor.png`, `drip-irrigation.png`) used as interactive category cards with Tamil title + short description |
| **Tamil Title & 2–3 Word Description** | - `விதை & உரம்` — *தரமான விதைகள், உரங்கள்*<br>- `தெளிப்பான்கள்` — *மருந்து தெளிக்கும் கருவி*<br>- `டிராக்டர் கருவிகள்` — *உழவு, அறுவடை இயந்திரம்*<br>- `நீர்ப்பாசன அமைப்பு` — *சொட்டு நீர், மோட்டார்* |
| **Clickable Visual Actions** | Clicking any resource category card filters the resource inventory list (`All`, `Inputs`, `Sprayer & Tools`, `Tractors`, `Irrigation`) AND pre-selects that category in the **Add / Request Resource** form (`POST /api/farm-resources`) and toggles availability (`PUT /api/farm-resources/{id}`). Accessible directly inside `My Farm` and from `More`. |
| **Database Fields & API** | Table: **`farm_resources`** (`id`, `farmer_id`, `farm_id`, `category`, `subcategory`, `item_name`, `item_name_ta`, `ownership_type`, `quantity_label`, `condition_status`, `availability_status`, `notes`, `is_demo`)<br>APIs: `GET /api/farm-resources`, `POST /api/farm-resources`, `PUT /api/farm-resources/{id}` |

---

## 4. Crop Support (`பயிர் பாதுகாப்பு & நிபுணர் உதவி`)

| Aspect | Specification |
| --- | --- |
| **Real-World Objects & People** | Paddy Leaf Yellowing (Nutrient/Drainage), Banana Sigatoka Leaf Spot, Tomato Leaf Curl Virus (Whitefly), Groundnut Tikka Leaf Spot, Farmers, FPO Support Coordinators, TNAU/ICAR Crop Pathologists & Horticulturists |
| **Categories & Subcategories** | **Crop Symptoms** (`பயிர் அறிகுறிகள்`) • **Verified Disease Guides** (`அங்கீகரிக்கப்பட்ட வழிகாட்டி`) • **Expert Escalation Cases** (`நிபுணர் வழக்குகள்`) |
| **Visual Mapping** | - **Verified Crop Symptom Reference Images** (`/images/diseases/paddy-yellowing.png`, `banana-sigatoka.png`, `tomato-leaf-curl.png`, `groundnut-tikka.png`) tied strictly to existing TNAU/ICAR `knowledge_documents`<br>- **Escalation Workflow Diagram**: `Farmer Voice → Follow-up Clarifications → Verified Advisory → FPO Case → Agricultural Expert` |
| **Tamil Title & 2–3 Word Description** | - `நெல் மஞ்சள் நோய்` — *இலை மஞ்சளாதல் ஆய்வு*<br>- `வாழை இலைப்புள்ளி` — *பழுப்பு புள்ளி அறிகுறி*<br>- `தக்காளி இலை சுருட்டு` — *சுருண்ட இலை, வெள்ளை ஈ*<br>- `நிலக்கடலை டிக்கா` — *வட்ட பழுப்பு புள்ளிகள்* |
| **Clickable Visual Actions** | Clicking any verified disease card inside `VivasayiKuralPage` or `MySupportPage` either opens the cited TNAU/ICAR verified guidance modal/panel OR launches Vivasayi Kural pre-populated with that exact crop & symptom query (`POST /api/nlp/conversation`). |
| **Database Fields & API** | Tables: `knowledge_documents`, `support_cases`, `case_updates`, `experts`, `expert_assignments`<br>APIs: `GET /api/knowledge/documents`, `POST /api/knowledge/search`, `POST /api/nlp/conversation`, `GET/POST /api/cases`, `POST /api/cases/{id}/assign` |

---

## 5. Logistics (`போக்குவரத்து & சேமிப்பு`)

| Aspect | Specification |
| --- | --- |
| **Real-World Objects & People** | Collection Hubs & Warehouses (`சேமிப்பு கிடங்கு`), Mini Trucks & Tractors (`சரக்கு வாகனம் & டிராக்டர்`), Produce Crates & Sacks, Loading/Weighing Staff, Drivers, Rice Mill / Market Delivery Hubs |
| **Categories & Subcategories** | **Checkpoints**: `Scheduled` (`திட்டமிடப்பட்டது`) → `Loading` / `In Transit` (`வழியில் உள்ளது`) → `Delivered` (`வந்தடைந்தது`) |
| **Visual Mapping** | - Real warehouse & transport vehicle photo (`/images/logistics/warehouse-truck.png`)<br>- Interactive **Logistics Journey Diagram** (`LogisticsFlowDiagram`) showing: `Farm Gate Pickup → FPO Collection Warehouse → Loading & Weighing → Dispatch Transit → Buyer Delivery` |
| **Tamil Title & 2–3 Word Description** | - `சேமிப்பு கிடங்கு` — *தரம் பிரிப்பு, எடை*<br>- `சரக்கு போக்குவரத்து` — *வாகன கண்காணிப்பு நிலை*<br>- `பொருள் விநியோகம்` — *வாங்குபவர் கிடங்கு சேர்ப்பு* |
| **Clickable Visual Actions** | Clicking transport stage nodes filters visible orders by logistics stage; on `FpoOrdersPage`, coordinators update checkpoint locations, vehicle numbers, and advance transport (`PUT /api/orders/{id}`). |
| **Database Fields & API** | Tables: `orders` (`order_code`, `crop_name`, `quantity_kg`, `delivery_location`, `transport_status`, `order_status`), `logistics_updates` (`location`, `transport_status`, `vehicle_info`, `notes`, `updated_by`)<br>APIs: `GET/POST/PUT /api/orders` |

---

## 6. Payments (`பணம் செலுத்தல் & கணக்கு`)

| Aspect | Specification |
| --- | --- |
| **Real-World Objects & People** | Bank Account NEFT/RTGS Transfers, UPI / Direct Settlement Trackers, Agreed Order Contract Value, Advance & Final Installments, Farmers, FPO Accountants, Buyers |
| **Categories & Subcategories** | **Status Filters**: `All`, `Paid` (`முழுவதும் செலுத்தப்பட்டது`), `Partial` (`பகுதி தொகை`), `Pending` (`நிலுவை`)<br>**Payment Modes**: Bank Transfer (`வங்கி பரிமாற்றம்`), UPI (`UPI பரிவர்த்தனை`) |
| **Visual Mapping** | - Clean **Settlement Flow & Breakdown Diagram** (`PaymentBreakdownDiagram`) showing: `Agreed Order Total = Paid Amount + Pending Balance` with visual progress ratio and mode indicator (plus clear `"Tracking Only — No Live Gateway"` badge when unconfigured) |
| **Tamil Title & 2–3 Word Description** | - `பணம் செலுத்தும் முறை` — *வங்கி / UPI கணக்கு*<br>- `மொத்த தொகை விவரம்` — *செலுத்தியது மற்றும் நிலுவை*<br>- `பரிவர்த்தனை வரலாறு` — *தேதி, UTR எண்* |
| **Clickable Visual Actions** | Clicking status or mode cards filters settlement records; FPO accountants record paid installments and UTR transaction references (`PUT /api/payments/{id}`). |
| **Database Fields & API** | Table: `payments` (`payment_code`, `order_id`, `total_amount`, `paid_amount`, `pending_amount`, `payment_status`, `transaction_reference`, `payment_mode`, `payment_date`, `provider_configured`)<br>APIs: `GET /api/payments`, `PUT /api/payments/{id}` |
