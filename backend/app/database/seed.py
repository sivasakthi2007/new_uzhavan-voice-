"""Demo database seeder — all seeded entities are visibly tagged with is_demo=True."""
import json
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.entities import (
    AggregationGroup,
    AggregationItem,
    Buyer,
    BuyerRequirement,
    CallAttempt,
    CallbackRequest,
    CaseUpdate,
    Conversation,
    ConversationMessage,
    Crop,
    Expert,
    ExpertAssignment,
    Farm,
    FarmResource,
    Farmer,
    FpoOfficer,
    HarvestListing,
    HarvestRecord,
    IvrCallSession,
    IvrInteractionLog,
    LocalSupportContact,
    LogisticsUpdate,
    NegotiationOffer,
    Order,
    Payment,
    PreOrderBooking,
    SmsMessageLog,
    SupportCase,
    SyncRecord,
    TransportJob,
    Transporter,
    User,
    Vehicle,
)


def seed_demo_data(db: Session) -> bool:
    """Populate initial realistic Tamil Nadu FPO demo records if the database is empty."""
    if db.query(User).count() > 0:
        return False

    # 1. Users (Demo accounts with explicit demo hashes)
    u_fpo = User(
        username="fpo_coordinator",
        email="fpo@uzhavan360.demo",
        phone="9443011001",
        password_hash=hash_password("demo1234"),
        role="fpo_staff",
        full_name="Karthikeyan R (FPO Coordinator)",
        preferred_language="ta",
        is_demo=True,
    )
    u_expert = User(
        username="expert_tnau",
        email="anitha.agri@uzhavan360.demo",
        phone="9443011002",
        password_hash=hash_password("demo1234"),
        role="expert",
        full_name="Dr. Anitha Subramanian (Crop Pathologist)",
        preferred_language="ta",
        is_demo=True,
    )
    u_farmer1 = User(
        username="farmer_murugan",
        email="murugan@uzhavan360.demo",
        phone="9876543210",
        password_hash=hash_password("demo1234"),
        role="farmer",
        full_name="Murugan Selvam",
        preferred_language="ta",
        is_demo=True,
    )
    u_farmer2 = User(
        username="farmer_lakshmi",
        email="lakshmi@uzhavan360.demo",
        phone="9876543211",
        password_hash=hash_password("demo1234"),
        role="farmer",
        full_name="Lakshmi Narayanan",
        preferred_language="ta",
        is_demo=True,
    )
    u_farmer3 = User(
        username="farmer_senthil",
        email="senthil@uzhavan360.demo",
        phone="9876543212",
        password_hash=hash_password("demo1234"),
        role="farmer",
        full_name="Senthil Kumar",
        preferred_language="ta",
        is_demo=True,
    )
    db.add_all([u_fpo, u_expert, u_farmer1, u_farmer2, u_farmer3])
    db.flush()

    # 2. Farmers
    f1 = Farmer(
        user_id=u_farmer1.id,
        full_name="Murugan Selvam",
        tamil_name="முருகன் செல்வம்",
        phone="9876543210",
        village="Orathanadu",
        taluk="Orathanadu",
        district="Thanjavur",
        preferred_language="ta",
        fpo_member_code="FPO-THJ-001",
        is_demo=True,
    )
    f2 = Farmer(
        user_id=u_farmer2.id,
        full_name="Lakshmi Narayanan",
        tamil_name="லட்சுமி நாராயணன்",
        phone="9876543211",
        village="Gobichettipalayam",
        taluk="Gobichettipalayam",
        district="Erode",
        preferred_language="ta",
        fpo_member_code="FPO-ERD-002",
        is_demo=True,
    )
    f3 = Farmer(
        user_id=u_farmer3.id,
        full_name="Senthil Kumar",
        tamil_name="செந்தில் குமார்",
        phone="9876543212",
        village="Oddanchatram",
        taluk="Oddanchatram",
        district="Dindigul",
        preferred_language="ta",
        fpo_member_code="FPO-DGL-003",
        is_demo=True,
    )
    db.add_all([f1, f2, f3])
    db.flush()

    # 3. Farms & Crops
    farm1 = Farm(
        farmer_id=f1.id,
        farm_name="Cauvery Delta Plot A",
        village="Orathanadu",
        district="Thanjavur",
        total_area_acres=3.5,
        soil_type="Alluvial Clay Loam",
        irrigation_source="Canal + Borewell",
        is_demo=True,
    )
    farm2 = Farm(
        farmer_id=f2.id,
        farm_name="Bhavani Canal Farm",
        village="Gobichettipalayam",
        district="Erode",
        total_area_acres=2.5,
        soil_type="Red Loam",
        irrigation_source="Drip + Well",
        is_demo=True,
    )
    farm3 = Farm(
        farmer_id=f3.id,
        farm_name="Palani Foothill Garden",
        village="Oddanchatram",
        district="Dindigul",
        total_area_acres=2.0,
        soil_type="Sandy Loam",
        irrigation_source="Drip Irrigation",
        is_demo=True,
    )
    db.add_all([farm1, farm2, farm3])
    db.flush()

    crop1 = Crop(
        farm_id=farm1.id,
        farmer_id=f1.id,
        crop_name="Paddy",
        crop_name_ta="நெல்",
        variety="ADT 45",
        area_acres=3.0,
        sowing_date="2026-10-18",
        crop_stage="Tillering (38 days)",
        expected_harvest_date="2027-02-05",
        irrigation_method="Alternate Wetting and Drying",
        status="active",
        is_demo=True,
    )
    crop2 = Crop(
        farm_id=farm2.id,
        farmer_id=f2.id,
        crop_name="Banana",
        crop_name_ta="வாழை",
        variety="Poovan",
        area_acres=2.0,
        sowing_date="2026-06-10",
        crop_stage="Vegetative / Bunch Initiation",
        expected_harvest_date="2027-03-15",
        irrigation_method="Drip",
        status="active",
        is_demo=True,
    )
    crop3 = Crop(
        farm_id=farm3.id,
        farmer_id=f3.id,
        crop_name="Tomato",
        crop_name_ta="தக்காளி",
        variety="PKM 1",
        area_acres=1.5,
        sowing_date="2026-10-25",
        crop_stage="Flowering",
        expected_harvest_date="2027-01-12",
        irrigation_method="Drip",
        status="active",
        is_demo=True,
    )
    db.add_all([crop1, crop2, crop3])
    db.flush()

    # 4. Experts
    exp1 = Expert(
        user_id=u_expert.id,
        full_name="Dr. Anitha Subramanian",
        tamil_name="முனைவர் அனிதா சுப்பிரமணியன்",
        specialization="Paddy Pathology & Nutrient Management",
        organization="TNAU Krishi Vigyan Kendra, Thanjavur",
        phone="9443011002",
        email="anitha.agri@uzhavan360.demo",
        district_coverage="Thanjavur, Thiruvarur, Nagapattinam",
        languages_json=json.dumps(["ta", "en"]),
        availability_status="available",
        is_demo=True,
    )
    exp2 = Expert(
        full_name="Dr. Aravindhan Natarajan",
        tamil_name="முனைவர் அரவிந்தன் நடராஜன்",
        specialization="Horticulture — Banana & Vegetable IPM",
        organization="Tamil Nadu Horticulture Extension",
        phone="9443011003",
        email="aravindhan.horti@uzhavan360.demo",
        district_coverage="Erode, Dindigul, Coimbatore",
        languages_json=json.dumps(["ta", "en"]),
        availability_status="available",
        is_demo=True,
    )
    db.add_all([exp1, exp2])
    db.flush()

    # 5. Demo Conversations & Cases
    conv2 = Conversation(
        farmer_id=f2.id,
        crop_id=crop2.id,
        title="வாழை இலை புள்ளி நோய் — Banana Leaf Spot",
        current_intent="disease_symptoms",
        language_detected="ta",
        extracted_entities_json=json.dumps(
            {
                "crop_name": "banana",
                "reported_symptoms": ["leaf spots", "yellow margins"],
                "affected_plant_parts": ["leaves"],
            }
        ),
        questions_asked_json=json.dumps(["crop_age", "symptom_distribution"]),
        missing_information_json=json.dumps([]),
        status="escalated",
        is_demo=True,
    )
    db.add(conv2)
    db.flush()

    db.add_all(
        [
            ConversationMessage(
                conversation_id=conv2.id,
                sender="farmer",
                original_text="என் வாழை இலையில் பழுப்பு புள்ளிகள் வருகிறது.",
                normalized_text="என் வாழை இலையில் பழுப்பு புள்ளிகள் வருகிறது.",
                detected_language="ta",
                intent="disease_symptoms",
                confidence=0.88,
                entities_json=json.dumps({"crop_name": "banana", "reported_symptoms": ["brown leaf spots"]}),
                nlp_provider_used="demo_seed",
            ),
            ConversationMessage(
                conversation_id=conv2.id,
                sender="assistant",
                original_text="இந்தப் புள்ளிகள் கீழ் இலைகளில் தொடங்கி பரவுகிறதா? FPO நிபுணர் ஆலோசனைக்கு வழக்கு பதிவு செய்யப்பட்டுள்ளது.",
                normalized_text="Verified TNAU Sigatoka leaf spot observation guidance shared.",
                detected_language="ta",
                intent="disease_symptoms",
                confidence=0.88,
                nlp_provider_used="demo_seed",
            ),
        ]
    )

    case_demo1 = SupportCase(
        case_code="UZH-2026-0001",
        farmer_id=f2.id,
        farm_id=farm2.id,
        crop_id=crop2.id,
        conversation_id=conv2.id,
        crop_name="Banana",
        problem_title="Brown leaf spots spreading on lower Poovan banana leaves",
        original_message="என் வாழை இலையில் பழுப்பு புள்ளிகள் வருகிறது.",
        transcript="என் வாழை இலையில் பழுப்பு புள்ளிகள் வருகிறது.",
        normalized_summary="Banana crop showing brown spots with yellow margins on lower leaves.",
        extracted_details_json=json.dumps({"crop_name": "banana", "variety": "Poovan", "stage": "Vegetative"}),
        symptoms_json=json.dumps(["brown leaf spots", "yellowing leaf margin"]),
        follow_up_answers_json=json.dumps({"symptom_distribution": "Lower 3 leaves across 15 plants"}),
        verified_guidance_summary="TNAU Banana Sigatoka management: remove severely infected lower leaves and maintain field drainage before consulting extension officer for approved spray schedule.",
        requires_expert=True,
        priority="high",
        status="Assigned",
        is_demo=True,
    )
    db.add(case_demo1)
    db.flush()
    conv2.support_case_id = case_demo1.id

    db.add(
        ExpertAssignment(
            support_case_id=case_demo1.id,
            expert_id=exp2.id,
            assigned_by_user_id=u_fpo.id,
            assignment_notes="High priority Sigatoka check in Gobichettipalayam cluster.",
            status="assigned",
        )
    )
    db.add_all(
        [
            CaseUpdate(
                support_case_id=case_demo1.id,
                author_user_id=u_farmer2.id,
                author_role="farmer",
                author_name="Lakshmi Narayanan",
                update_type="guidance",
                message="Case created from Vivasayi Kural voice/text consultation.",
                is_internal=False,
                new_status="New",
            ),
            CaseUpdate(
                support_case_id=case_demo1.id,
                author_user_id=u_fpo.id,
                author_role="fpo_staff",
                author_name="Karthikeyan R",
                update_type="assignment",
                message="Assigned to Dr. Aravindhan Natarajan for field inspection.",
                is_internal=False,
                previous_status="New",
                new_status="Assigned",
            ),
        ]
    )

    # 6. Ecosystem: Aggregation, Buyers, Orders, Payments, Sync
    agg = AggregationGroup(
        group_code="AGG-THJ-PADDY-01",
        crop_name="Paddy",
        variety="ADT 45",
        village="Orathanadu",
        district="Thanjavur",
        target_quantity_kg=5000.0,
        collected_quantity_kg=1800.0,
        target_harvest_date="2027-02-10",
        status="collecting",
        notes="Rabi Samba paddy FPO collective lot",
        is_demo=True,
    )
    db.add(agg)
    db.flush()

    db.add(
        AggregationItem(
            aggregation_group_id=agg.id,
            farmer_id=f1.id,
            crop_id=crop1.id,
            expected_quantity_kg=2400.0,
            committed_quantity_kg=1800.0,
            harvest_date="2027-02-05",
            grade="A",
            status="pledged",
        )
    )

    buyer = Buyer(
        organization_name="Cauvery Delta Agro Mills Pvt Ltd",
        contact_person="Sundaramoorthy V",
        phone="9442099881",
        email="procurement@cauverymills.demo",
        buyer_type="processor",
        location="Kumbakonam",
        district="Thanjavur",
        verified_status="verified",
        is_demo=True,
    )
    db.add(buyer)
    db.flush()

    req = BuyerRequirement(
        buyer_id=buyer.id,
        crop_name="Paddy",
        variety="ADT 45",
        quantity_kg=5000.0,
        delivery_location="Kumbakonam Rice Mill Hub",
        buyer_offer_price_per_kg=24.5,
        reference_market_price_per_kg=23.2,
        confirmed_price_per_kg=24.5,
        expected_delivery_date="2027-02-15",
        quality_specs="Moisture below 14%, Grade A clean grain",
        connection_status="matched",
        is_demo=True,
    )
    db.add(req)
    db.flush()

    order = Order(
        order_code="ORD-2026-0001",
        buyer_requirement_id=req.id,
        buyer_id=buyer.id,
        aggregation_group_id=agg.id,
        farmer_id=f1.id,
        crop_name="Paddy",
        quantity_kg=1800.0,
        agreed_price_per_kg=24.5,
        total_amount=44100.0,
        delivery_location="Kumbakonam Rice Mill Hub",
        transport_status="scheduled",
        order_status="confirmed",
        is_demo=True,
    )
    db.add(order)
    db.flush()

    db.add(
        LogisticsUpdate(
            order_id=order.id,
            location="Orathanadu FPO Collection Center",
            transport_status="scheduled",
            vehicle_info="TN-49-BZ-4412 (Mini Truck)",
            notes="Scheduled pickup post-harvest moisture verification.",
            updated_by="Karthikeyan R (FPO)",
        )
    )

    db.add(
        Payment(
            payment_code="PAY-2026-0001",
            order_id=order.id,
            farmer_id=f1.id,
            buyer_id=buyer.id,
            total_amount=44100.0,
            paid_amount=15000.0,
            pending_amount=29100.0,
            payment_status="partial",
            transaction_reference="DEMO-NEFT-88412",
            payment_mode="bank_transfer_tracked",
            payment_date="2026-11-25",
            notes="Advance mobilization tracked by FPO (no live payment gateway configured).",
            provider_configured=False,
            is_demo=True,
        )
    )

    db.add(
        SyncRecord(
            entity_type="support_case",
            entity_id=case_demo1.id,
            operation="create",
            payload_json=json.dumps({"case_code": case_demo1.case_code, "note": "Local SQLite seed record"}),
            sync_status="local_only",
        )
    )

    db.commit()
    return True

def seed_ecosystem_roles(db: Session) -> bool:
    """Idempotently link demo Buyer & create demo Transporter/Vehicle/TransportJob."""
    changed = False

    buyer = db.query(Buyer).filter(Buyer.is_demo == True).first()  # noqa: E712
    if buyer and not buyer.user_id:
        existing_bu = db.query(User).filter(User.role == "buyer", User.is_demo == True).first()  # noqa: E712
        if not existing_bu:
            existing_bu = User(
                username="buyer_cauvery",
                email="procurement@cauverymills.demo",
                phone="9442099881",
                password_hash=hash_password("demo1234"),
                role="buyer",
                full_name="Sundaramoorthy V (Cauvery Agro Mills)",
                preferred_language="en",
                is_demo=True,
            )
            db.add(existing_bu)
            db.flush()
        buyer.user_id = existing_bu.id
        changed = True

    if db.query(Transporter).count() == 0:
        tr_user = db.query(User).filter(User.role == "transporter", User.is_demo == True).first()  # noqa: E712
        if not tr_user:
            tr_user = User(
                username="transporter_murugesan",
                email="transport@cauverycarriers.demo",
                phone="9443055001",
                password_hash=hash_password("demo1234"),
                role="transporter",
                full_name="Murugesan Carriers (Mini Truck)",
                preferred_language="ta",
                is_demo=True,
            )
            db.add(tr_user)
            db.flush()

        tr = Transporter(
            user_id=tr_user.id,
            transporter_code="TRN-THJ-001",
            full_name="Murugesan R",
            organization_name="Cauvery Delta Agri Transport",
            phone="9443055001",
            district="Thanjavur",
            license_number="TN49-2019-004128",
            verification_status="verified",
            is_demo=True,
        )
        db.add(tr)
        db.flush()

        vh = Vehicle(
            transporter_id=tr.id,
            vehicle_number="TN-49-BZ-4412",
            vehicle_type="mini_truck",
            capacity_kg=3500.0,
            availability_status="assigned",
            notes="Covered grain & produce mini truck",
            is_demo=True,
        )
        db.add(vh)
        db.flush()

        order = db.query(Order).filter(Order.is_demo == True).first()  # noqa: E712
        if order:
            db.add(
                TransportJob(
                    job_code="TRJ-2026-0001",
                    order_id=order.id,
                    transporter_id=tr.id,
                    vehicle_id=vh.id,
                    pickup_location="Orathanadu FPO Collection Center",
                    drop_location=order.delivery_location,
                    scheduled_pickup_at="2027-02-12 08:30",
                    cargo_weight_kg=order.quantity_kg,
                    estimated_transport_cost=1800.0,
                    actual_transport_cost=0.0,
                    job_status="pickup_scheduled",
                    driver_notes="Moisture test & weighing prior to loading.",
                    is_demo=True,
                )
            )
        changed = True

    if changed:
        db.commit()
    return changed


def seed_supplemental_resources_and_harvests(db: Session) -> bool:
    """Idempotently populate realistic FarmResource & HarvestRecord demo items alongside existing demo farmers."""
    demo_farmers = db.query(Farmer).filter(Farmer.is_demo == True).order_by(Farmer.id.asc()).all()  # noqa: E712
    if not demo_farmers:
        return False

    changed = False
    f1 = demo_farmers[0]
    f2 = demo_farmers[1] if len(demo_farmers) > 1 else f1
    farm1 = db.query(Farm).filter(Farm.farmer_id == f1.id).first()
    farm2 = db.query(Farm).filter(Farm.farmer_id == f2.id).first()
    crop1 = db.query(Crop).filter(Crop.farmer_id == f1.id).first()

    if db.query(FarmResource).count() == 0:
        db.add_all(
            [
                FarmResource(
                    farmer_id=f1.id,
                    farm_id=farm1.id if farm1 else None,
                    category="inputs",
                    subcategory="seeds",
                    item_name="ADT 45 Certified Paddy Seed",
                    item_name_ta="ADT 45 தரமான நெல் விதை",
                    ownership_type="farmer_owned",
                    quantity_label="60 kg sack",
                    condition_status="good",
                    availability_status="available",
                    notes="Sown for Samba season nursery.",
                    is_demo=True,
                ),
                FarmResource(
                    farmer_id=f1.id,
                    farm_id=farm1.id if farm1 else None,
                    category="inputs",
                    subcategory="fertilizer",
                    item_name="Enriched Vermicompost & Zinc Mix",
                    item_name_ta="மண்புழு உரம் & துத்தநாக சத்து",
                    ownership_type="farmer_owned",
                    quantity_label="150 kg stored",
                    condition_status="good",
                    availability_status="available",
                    notes="Prepared per Soil Health Card recommendation.",
                    is_demo=True,
                ),
                FarmResource(
                    farmer_id=f1.id,
                    farm_id=farm1.id if farm1 else None,
                    category="machinery",
                    subcategory="sprayer",
                    item_name="16L Battery Knapsack Sprayer",
                    item_name_ta="பேட்டரி முதுகுத் தெளிப்பான்",
                    ownership_type="farmer_owned",
                    quantity_label="1 unit",
                    condition_status="good",
                    availability_status="available",
                    notes="Clean brass nozzle for foliar spray.",
                    is_demo=True,
                ),
                FarmResource(
                    farmer_id=None,
                    farm_id=None,
                    category="machinery",
                    subcategory="tractor",
                    item_name="FPO Shared 45HP Tractor & Rotavator",
                    item_name_ta="FPO கூட்டு டிராக்டர் & ரொட்டவேட்டர்",
                    ownership_type="fpo_shared",
                    quantity_label="Orathanadu Cluster Pool",
                    condition_status="good",
                    availability_status="available",
                    notes="Available for FPO member land preparation.",
                    is_demo=True,
                ),
                FarmResource(
                    farmer_id=f2.id,
                    farm_id=farm2.id if farm2 else None,
                    category="irrigation",
                    subcategory="drip",
                    item_name="Drip Irrigation Lateral Kit (2 Acres)",
                    item_name_ta="சொட்டு நீர்ப்பாசன குழாய் அமைப்பு",
                    ownership_type="farmer_owned",
                    quantity_label="16 mm inline set",
                    condition_status="good",
                    availability_status="in_use",
                    notes="Active on Poovan banana plot.",
                    is_demo=True,
                ),
            ]
        )
        changed = True

    if db.query(HarvestRecord).count() == 0:
        db.add(
            HarvestRecord(
                farmer_id=f1.id,
                farm_id=farm1.id if farm1 else None,
                crop_id=crop1.id if crop1 else None,
                crop_name="Paddy",
                variety="ADT 45 (Previous Cycle)",
                harvest_date="2026-08-18",
                quantity_kg=1850.0,
                quality_grade="A",
                storage_location="Orathanadu FPO Collection Hub",
                notes="Cleaned grain below 14% moisture.",
                is_demo=True,
            )
        )
        changed = True

    if changed:
        db.commit()
    return changed


def seed_preorder_demo_data(db: Session) -> bool:
    """Idempotently populate upcoming harvest listings & sample buyer pre-order if empty."""
    demo_farmers = db.query(Farmer).filter(Farmer.is_demo == True).order_by(Farmer.id.asc()).all()  # noqa: E712
    buyer = db.query(Buyer).filter(Buyer.is_demo == True).first()  # noqa: E712
    if not demo_farmers or not buyer or db.query(HarvestListing).count() > 0:
        return False

    f1 = demo_farmers[0]
    f2 = demo_farmers[1] if len(demo_farmers) > 1 else f1
    farm1 = db.query(Farm).filter(Farm.farmer_id == f1.id).first()
    farm2 = db.query(Farm).filter(Farm.farmer_id == f2.id).first()
    crop1 = db.query(Crop).filter(Crop.farmer_id == f1.id).first()
    crop2 = db.query(Crop).filter(Crop.farmer_id == f2.id).first()

    l1 = HarvestListing(
        listing_code="HST-2026-THJ01",
        farmer_id=f1.id,
        farm_id=farm1.id if farm1 else None,
        crop_id=crop1.id if crop1 else None,
        crop_name="Paddy",
        crop_name_ta="நெல்",
        variety="ADT 45",
        quality_grade="A",
        expected_harvest_date="2027-02-05",
        harvest_location="Orathanadu",
        district="Thanjavur",
        total_available_kg=3000.0,
        booked_quantity_kg=1000.0,
        remaining_quantity_kg=2000.0,
        reference_market_price_per_kg=23.2,
        expected_price_per_kg=25.0,
        listing_status="partially_booked",
        notes="Rabi Samba paddy field lot open for pre-order",
        is_demo=True,
    )
    l2 = HarvestListing(
        listing_code="HST-2026-ERD02",
        farmer_id=f2.id,
        farm_id=farm2.id if farm2 else None,
        crop_id=crop2.id if crop2 else None,
        crop_name="Banana",
        crop_name_ta="வாழை",
        variety="Poovan",
        quality_grade="A",
        expected_harvest_date="2027-03-15",
        harvest_location="Gobichettipalayam",
        district="Erode",
        total_available_kg=2500.0,
        booked_quantity_kg=0.0,
        remaining_quantity_kg=2500.0,
        reference_market_price_per_kg=28.0,
        expected_price_per_kg=31.0,
        listing_status="open",
        notes="Drip-irrigated Poovan banana bunches",
        is_demo=True,
    )
    db.add_all([l1, l2])
    db.flush()

    b1 = PreOrderBooking(
        booking_code="PRE-2026-0001",
        harvest_listing_id=l1.id,
        buyer_id=buyer.id,
        farmer_id=f1.id,
        requested_quantity_kg=1000.0,
        reserved_quantity_kg=1000.0,
        reference_market_price_per_kg=23.2,
        initial_offer_price_per_kg=24.0,
        current_offer_price_per_kg=24.5,
        booking_status="negotiating",
        last_offered_by="fpo_staff",
        delivery_location="Kumbakonam Rice Mill Hub",
        expected_delivery_date="2027-02-12",
        notes="Partial 1000 kg booking under negotiation.",
        is_demo=True,
    )
    db.add(b1)
    db.flush()

    db.add_all(
        [
            NegotiationOffer(
                booking_id=b1.id,
                offered_by_role="buyer",
                offered_by_name=buyer.organization_name,
                offer_type="initial_offer",
                proposed_quantity_kg=1000.0,
                proposed_price_per_kg=24.0,
                message="Initial pre-order offer for 1000 kg Grade A ADT 45 paddy.",
            ),
            NegotiationOffer(
                booking_id=b1.id,
                offered_by_role="fpo_staff",
                offered_by_name="Karthikeyan R (FPO)",
                offer_type="counter_offer",
                proposed_quantity_kg=1000.0,
                proposed_price_per_kg=24.5,
                message="FPO counter-offer at ₹24.5/kg matching mill gate moisture grade.",
            ),
        ]
    )
    db.commit()
    return True


def seed_support_contacts(db: Session) -> bool:
    """Populate demo FPO Officers and verified Local Support Network contacts in the DB."""
    changed = False

    if db.query(FpoOfficer).count() == 0:
        u_fpo = db.query(User).filter(User.role == "fpo_staff").order_by(User.id.asc()).first()
        o_thj = FpoOfficer(
            user_id=u_fpo.id if u_fpo else None,
            fpo_code="FPO-THJ",
            fpo_name="Orathanadu Cauvery Delta FPO",
            officer_name="Karthikeyan R",
            role_title="FPO Coordinator",
            phone="9443011001",
            district="Thanjavur",
            taluk="Orathanadu",
            verification_status="verified",
            availability_status="Available Today (9 AM – 6 PM)",
            is_active=True,
            is_demo=True,
        )
        o_erd = FpoOfficer(
            fpo_code="FPO-ERD",
            fpo_name="Bhavani Sagar Banana Producers FPO",
            officer_name="Muthukumar S",
            role_title="Field Support Officer",
            phone="9443011015",
            district="Erode",
            taluk="Gobichettipalayam",
            verification_status="verified",
            availability_status=None,  # Deliberately null to verify UI only shows availability when present
            is_active=True,
            is_demo=True,
        )
        o_dgl = FpoOfficer(
            fpo_code="FPO-DGL",
            fpo_name="Palani Foothill Vegetable FPO",
            officer_name="Sivakumar V",
            role_title="FPO Operations Officer",
            phone="9443011016",
            district="Dindigul",
            taluk="Oddanchatram",
            verification_status="verified",
            availability_status="Available on Field Calls",
            is_active=True,
            is_demo=True,
        )
        db.add_all([o_thj, o_erd, o_dgl])
        db.flush()

        for farmer in db.query(Farmer).all():
            code = farmer.fpo_member_code or ""
            if code.startswith("FPO-THJ") or farmer.district.lower() == "thanjavur":
                farmer.assigned_fpo_officer_id = o_thj.id
            elif code.startswith("FPO-ERD") or farmer.district.lower() == "erode":
                farmer.assigned_fpo_officer_id = o_erd.id
            elif code.startswith("FPO-DGL") or farmer.district.lower() == "dindigul":
                farmer.assigned_fpo_officer_id = o_dgl.id
            else:
                farmer.assigned_fpo_officer_id = o_thj.id
        changed = True

    if db.query(LocalSupportContact).count() == 0:
        contacts = [
            LocalSupportContact(
                service_type="tractor_operator",
                service_label_ta="டிராக்டர் சேவை",
                service_label_en="Tractor Operator",
                name="Palanivel Murugan",
                organization="Orathanadu Custom Hiring Hub",
                phone="9842211201",
                village="Orathanadu",
                taluk="Orathanadu",
                district="Thanjavur",
                verification_status="verified",
                availability_status="Available",
                notes="Rotavator, paddy trailer & ploughing service",
                is_active=True,
                is_demo=True,
            ),
            LocalSupportContact(
                service_type="equipment_provider",
                service_label_ta="கருவி & தெளிப்பான்",
                service_label_en="Equipment Provider",
                name="Selvaraj Agri Tools",
                organization="Delta Farm Equipment Depot",
                phone="9842211202",
                village="Pattukkottai Road, Orathanadu",
                taluk="Orathanadu",
                district="Thanjavur",
                verification_status="verified",
                availability_status=None,
                notes="Battery knapsack sprayers & irrigation pumps",
                is_active=True,
                is_demo=True,
            ),
            LocalSupportContact(
                service_type="farm_worker",
                service_label_ta="பண்ணை வேலை குழு",
                service_label_en="Farm Workers",
                name="Kaveri Transplanting Team (Saroja)",
                organization="Orathanadu Women Farm Guild",
                phone="9842211203",
                village="Orathanadu",
                taluk="Orathanadu",
                district="Thanjavur",
                verification_status="verified",
                availability_status="Morning Slots Open",
                notes="Transplanting, weeding & paddy harvest crew",
                is_active=True,
                is_demo=True,
            ),
            LocalSupportContact(
                service_type="agri_support",
                service_label_ta="வேளாண் கள உதவி",
                service_label_en="Local Agri Support",
                name="Ramesh K (FPO Field Assistant)",
                organization="KVK Soil & Field Desk",
                phone="9842211204",
                village="Orathanadu",
                taluk="Orathanadu",
                district="Thanjavur",
                verification_status="verified",
                availability_status="Available",
                notes="Soil sample pickup & Leaf Colour Chart demo",
                is_active=True,
                is_demo=True,
            ),
            LocalSupportContact(
                service_type="tractor_operator",
                service_label_ta="டிராக்டர் சேவை",
                service_label_en="Tractor Operator",
                name="Velusamy Tractors",
                organization="Bhavani Agri Machinery",
                phone="9842211301",
                village="Gobichettipalayam",
                taluk="Gobichettipalayam",
                district="Erode",
                verification_status="verified",
                availability_status="Available",
                notes="Banana transport trailer & ridge maker",
                is_active=True,
                is_demo=True,
            ),
            LocalSupportContact(
                service_type="equipment_provider",
                service_label_ta="கருவி & சொட்டு நீர்",
                service_label_en="Equipment Provider",
                name="Kongu Drip & Sprayer Works",
                organization="Gobi Irrigation Care",
                phone="9842211302",
                village="Gobichettipalayam",
                taluk="Gobichettipalayam",
                district="Erode",
                verification_status="verified",
                availability_status=None,
                notes="Drip lateral repairs & sprayer rental",
                is_active=True,
                is_demo=True,
            ),
            LocalSupportContact(
                service_type="agri_support",
                service_label_ta="வேளாண் கள உதவி",
                service_label_en="Local Agri Support",
                name="Nataraj Field Coordinator",
                organization="Oddanchatram Vegetable Cluster",
                phone="9842211401",
                village="Oddanchatram",
                taluk="Oddanchatram",
                district="Dindigul",
                verification_status="verified",
                availability_status="Available",
                notes="Tomato stake setup & sticky trap supply",
                is_active=True,
                is_demo=True,
            ),
            # Unverified pending entry for privacy & verification filter validation
            LocalSupportContact(
                service_type="farm_worker",
                service_label_ta="பண்ணை வேலை",
                service_label_en="Farm Workers",
                name="Unverified Pending Contact",
                organization=None,
                phone="9999900000",
                village="Orathanadu",
                taluk="Orathanadu",
                district="Thanjavur",
                verification_status="pending",
                availability_status=None,
                notes="Awaiting FPO identity verification — must never be exposed to farmers",
                is_active=True,
                is_demo=True,
            ),
        ]
        db.add_all(contacts)
        changed = True

    if changed:
        db.commit()
    return changed


def seed_ivr_multichannel_demo(db: Session) -> bool:
    """Seed demo IVR PINs ('1234' for demo evaluation only) and sample multi-channel logs."""
    changed = False

    # 1. Assign default demo 4-digit IVR PIN '1234' to demo users who do not yet have one
    demo_users = db.query(User).filter(User.is_demo == True).all()  # noqa: E712
    for u in demo_users:
        if not u.ivr_pin_hash:
            u.ivr_pin_hash = hash_password("1234")
            changed = True

    # 2. Sample IVR call session + interaction log for FPO Multi-Channel Desk preview
    if db.query(IvrCallSession).count() == 0:
        f1 = db.query(Farmer).filter(Farmer.fpo_member_code == "FPO-TNJ-001").first()
        off1 = db.query(FpoOfficer).filter(FpoOfficer.fpo_code == "FPO-OFF-TNJ-01").first()
        sess = IvrCallSession(
            session_code="IVR-DEMO-001",
            external_call_sid="SIM-DEMO-001",
            provider_name="simulator_local",
            caller_phone_raw=f1.phone if f1 else "9876543210",
            caller_phone_normalized=f"+91{f1.phone}" if f1 and len(f1.phone) == 10 else "+919876543210",
            called_number="+91-4362-200360",
            channel_mode="simulator",
            user_id=f1.user_id if f1 else None,
            farmer_id=f1.id if f1 else None,
            fpo_officer_id=off1.id if off1 else None,
            caller_role="farmer",
            language="ta",
            is_authenticated=True,
            pin_verified=True,
            current_menu="main_menu",
            current_step="root",
            session_status="completed",
            last_prompt_ta="நெல் சந்தை விலை தகவல் வழங்கப்பட்டது.",
            last_prompt_en="Provided paddy market reference info via keypad.",
            ended_reason="caller_completed",
            is_demo=True,
        )
        db.add(sess)
        db.flush()
        db.add(
            IvrInteractionLog(
                session_id=sess.id,
                turn_number=1,
                menu_state="main_menu",
                step_state="root",
                dtmf_input="7",
                prompt_ta="நெல் சந்தை குறிப்பு விலை கிலோ ₹23 முதல் ₹25 வரை உள்ளது.",
                prompt_en="Paddy Agmarknet reference price is Rs 23 to Rs 25/kg.",
                action_taken="market_reference_checked",
            )
        )
        changed = True

    # 3. Sample Missed-Call / Callback request for FPO Communications Desk
    if db.query(CallbackRequest).count() == 0:
        f2 = db.query(Farmer).filter(Farmer.fpo_member_code == "FPO-ERD-002").first()
        off2 = db.query(FpoOfficer).filter(FpoOfficer.fpo_code == "FPO-OFF-ERD-01").first()
        cb = CallbackRequest(
            request_code="CB-DEMO-001",
            source_channel="missed_call",
            caller_phone_raw=f2.phone if f2 else "9876543211",
            caller_phone_normalized=f"+91{f2.phone}" if f2 and len(f2.phone) == 10 else "+919876543211",
            farmer_id=f2.id if f2 else None,
            assigned_officer_id=off2.id if off2 else None,
            district=f2.district if f2 else "Erode",
            preferred_language="ta",
            reason_category="missed_call_support",
            notes="Button phone missed call received for harvest pickup slot query.",
            priority="high",
            callback_status="pending",
            attempt_count=0,
            max_attempts=3,
            idempotency_key="demo-missed-call-cb-001",
            is_demo=True,
        )
        db.add(cb)
        changed = True

    # 4. Sample SMS confirmation log
    if db.query(SmsMessageLog).count() == 0:
        f1 = db.query(Farmer).filter(Farmer.fpo_member_code == "FPO-TNJ-001").first()
        sms = SmsMessageLog(
            message_code="SMS-DEMO-001",
            recipient_phone_raw=f1.phone if f1 else "9876543210",
            recipient_phone_normalized=f"+91{f1.phone}" if f1 and len(f1.phone) == 10 else "+919876543210",
            farmer_id=f1.id if f1 else None,
            user_id=f1.user_id if f1 else None,
            template_key="missed_call_ack",
            language="ta",
            message_body="UZHAVAN360: உங்கள் மிஸ்டு கால் பதிவானது (CB-DEMO-001). FPO அதிகாரி விரைவில் அழைப்பார்.",
            provider_name="simulator_local",
            provider_message_id="SIM-SMS-DEMO-001",
            delivery_status="simulated_queued",
            related_entity_type="callback_request",
            related_entity_id=1,
            is_demo=True,
        )
        db.add(sms)
        changed = True

    if changed:
        db.commit()
    return changed


