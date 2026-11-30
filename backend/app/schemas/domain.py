"""Pydantic v2 request and response schemas for UZHAVAN360."""
import re
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# --- Auth ---
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=180)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)
    preferred_language: str = Field(default="ta", max_length=10)

    @field_validator("full_name")
    @classmethod
    def _clean_full_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def _validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not _EMAIL_RE.match(cleaned):
            raise ValueError("Please enter a valid email address")
        return cleaned


class LoginRequest(BaseModel):
    username: Optional[str] = Field(default=None, min_length=2, max_length=200)
    email: Optional[str] = Field(default=None, min_length=3, max_length=200)
    password: str = Field(..., min_length=3, max_length=128)

    @model_validator(mode="after")
    def _require_identifier(self):
        if not ((self.email and self.email.strip()) or (self.username and self.username.strip())):
            raise ValueError("Email or username is required")
        return self


class DemoLoginRequest(BaseModel):
    role: Literal["farmer", "fpo_staff", "expert", "buyer", "transporter"]
    farmer_id: Optional[int] = None


class UserOut(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: str
    full_name: str
    preferred_language: str
    is_demo: bool
    farmer_id: Optional[int] = None
    buyer_id: Optional[int] = None
    transporter_id: Optional[int] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    auth_mode: Literal["password_auth", "demo_role_selector", "supabase_auth"]
    user: UserOut


# --- Farmers, Farms, Crops ---
class FarmerCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=180)
    tamil_name: Optional[str] = Field(default=None, max_length=180)
    phone: str = Field(..., min_length=8, max_length=30)
    village: str = Field(..., min_length=2, max_length=150)
    taluk: Optional[str] = Field(default=None, max_length=150)
    district: str = Field(..., min_length=2, max_length=150)
    state: str = Field(default="Tamil Nadu", max_length=100)
    preferred_language: str = Field(default="ta", max_length=10)
    password: Optional[str] = Field(default=None, min_length=4, max_length=128)


class FarmerUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    tamil_name: Optional[str] = Field(default=None, max_length=180)
    phone: Optional[str] = Field(default=None, min_length=8, max_length=30)
    village: Optional[str] = Field(default=None, min_length=2, max_length=150)
    taluk: Optional[str] = Field(default=None, max_length=150)
    district: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[str] = Field(default=None, max_length=10)


class FarmerOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    full_name: str
    tamil_name: Optional[str] = None
    phone: str
    village: str
    taluk: Optional[str] = None
    district: str
    state: str
    preferred_language: str
    fpo_member_code: Optional[str] = None
    is_active: bool
    is_demo: bool
    created_at: datetime


class FarmCreate(BaseModel):
    farmer_id: Optional[int] = None
    farm_name: str = Field(..., min_length=2, max_length=180)
    village: str = Field(..., min_length=2, max_length=150)
    district: str = Field(..., min_length=2, max_length=150)
    total_area_acres: float = Field(..., gt=0, le=10000)
    soil_type: Optional[str] = None
    irrigation_source: Optional[str] = None


class FarmUpdate(BaseModel):
    farm_name: Optional[str] = None
    village: Optional[str] = None
    district: Optional[str] = None
    total_area_acres: Optional[float] = Field(default=None, gt=0, le=10000)
    soil_type: Optional[str] = None
    irrigation_source: Optional[str] = None


class FarmOut(BaseModel):
    id: int
    farmer_id: int
    farm_name: str
    village: str
    district: str
    total_area_acres: float
    soil_type: Optional[str] = None
    irrigation_source: Optional[str] = None
    is_demo: bool
    created_at: datetime


class CropCreate(BaseModel):
    farm_id: int
    farmer_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=120)
    crop_name_ta: Optional[str] = None
    variety: Optional[str] = None
    area_acres: float = Field(default=1.0, gt=0, le=10000)
    sowing_date: Optional[str] = None
    crop_stage: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    irrigation_method: Optional[str] = None
    notes: Optional[str] = None


class CropUpdate(BaseModel):
    crop_name: Optional[str] = None
    crop_name_ta: Optional[str] = None
    variety: Optional[str] = None
    area_acres: Optional[float] = Field(default=None, gt=0, le=10000)
    sowing_date: Optional[str] = None
    crop_stage: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    irrigation_method: Optional[str] = None
    status: Optional[Literal["active", "harvested", "archived"]] = None
    notes: Optional[str] = None


class CropOut(BaseModel):
    id: int
    farm_id: int
    farmer_id: int
    crop_name: str
    crop_name_ta: Optional[str] = None
    variety: Optional[str] = None
    area_acres: float
    sowing_date: Optional[str] = None
    crop_stage: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    irrigation_method: Optional[str] = None
    status: str
    notes: Optional[str] = None
    is_demo: bool
    created_at: datetime


# --- NLP & Conversation ---
SemanticIntent = Literal[
    "CROP_HEALTH_ISSUE",
    "CROP_INFORMATION",
    "FARM_ADVISORY",
    "WEATHER_QUERY",
    "MARKET_PRICE_QUERY",
    "BUYER_REQUIREMENT",
    "SELL_PRODUCE",
    "HARVEST_UPDATE",
    "FARMER_REGISTRATION",
    "EXPERT_SUPPORT",
    "ORDER_STATUS",
    "PAYMENT_STATUS",
    "LOGISTICS_SUPPORT",
    "FOLLOW_UP",
    "GENERAL_GREETING",
    "UNKNOWN_INTENT",
]

NLPIntent = Literal[
    "crop_problem",
    "pest_problem",
    "disease_symptoms",
    "irrigation_question",
    "fertilizer_question",
    "weather_question",
    "market_information",
    "harvest_planning",
    "buyer_support",
    "expert_support",
    "farm_information",
    "previous_case_status",
    "follow_up",
    "general_agriculture_question",
    "greeting",
    "unknown",
]


class ASRProcessInput(BaseModel):
    hypotheses: List[Dict[str, Any]] = Field(default_factory=list)
    word_confidences: List[Dict[str, Any]] = Field(default_factory=list)
    detected_language: Optional[str] = None


class ExtractedEntities(BaseModel):
    crop_name: Optional[str] = None
    crop_variety: Optional[str] = None
    crop_age: Optional[str] = None
    growth_stage: Optional[str] = None
    village: Optional[str] = None
    district: Optional[str] = None
    land_area: Optional[str] = None
    sowing_date: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    reported_symptoms: List[str] = Field(default_factory=list)
    affected_plant_parts: List[str] = Field(default_factory=list)
    symptom_distribution: Optional[str] = None
    symptom_duration: Optional[str] = None
    water_condition: Optional[str] = None
    irrigation_info: Optional[str] = None
    soil_info: Optional[str] = None
    pest_observation: Optional[str] = None
    previous_treatment: Optional[str] = None
    fertilizer_used: Optional[str] = None
    pesticide_used: Optional[str] = None
    urgency_indicators: List[str] = Field(default_factory=list)
    uncertain_entities: Dict[str, Any] = Field(default_factory=dict)


class NLPAnalyzeRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    farmer_id: Optional[int] = None
    conversation_id: Optional[int] = None
    expected_field: Optional[str] = None
    known_entities: Optional[Dict[str, Any]] = None
    asr_result: Optional[ASRProcessInput] = None


class NLPAnalysisResult(BaseModel):
    intent: NLPIntent = "unknown"
    semantic_intent: SemanticIntent = "UNKNOWN_INTENT"
    intent_confidence: float = 0.0
    decision_tier: Literal["high", "medium", "low"] = "low"
    language: str = "ta"
    original_message: str
    original_transcript: str = ""
    corrected_transcript: Optional[str] = None
    normalized_message: str
    normalized_meaning: str = ""
    confidence: float = 0.0
    entities: ExtractedEntities = Field(default_factory=ExtractedEntities)
    missing_information: List[str] = Field(default_factory=list)
    next_action: Literal[
        "ask_clarification",
        "provide_guidance",
        "offer_expert_support",
        "retrieve_case_status",
        "acknowledge_memory",
        "greet_and_listen",
    ] = "ask_clarification"
    clarification_required: bool = False
    clarification_field: Optional[str] = None
    clarification_question: Optional[str] = None
    requires_expert: bool = False
    safety_flags: List[str] = Field(default_factory=list)
    uncertain_words: List[Dict[str, Any]] = Field(default_factory=list)
    confidence_breakdown: Dict[str, Any] = Field(default_factory=dict)
    provider_mode: str = "demo_rule_fallback"
    model_name: str = "local-tamil-agri-rule-engine"
    provider_notice: str = ""


class ConversationTurnRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    farmer_id: Optional[int] = None
    conversation_id: Optional[int] = None
    crop_id: Optional[int] = None
    transcript_corrected_from: Optional[str] = None
    input_mode: Literal["text", "voice"] = "text"
    audio_meta: Optional[Dict[str, Any]] = None
    asr_result: Optional[ASRProcessInput] = None


class KnowledgeCitation(BaseModel):
    document_id: int
    doc_code: str
    title: str
    title_ta: Optional[str] = None
    issuing_organization: str
    source_url: str
    crop: str
    topic: str
    publication_date: str
    verification_status: str
    relevance_score: float
    excerpt: str


class SafetyStructuredResponse(BaseModel):
    farmer_reported_symptoms: List[str] = Field(default_factory=list)
    possible_explanations: List[str] = Field(default_factory=list)
    verified_guidance: List[str] = Field(default_factory=list)
    expert_confirmed_advice: str = "Pending agricultural expert review."
    safety_disclaimer: str
    requires_expert: bool = False


class ConversationTurnResponse(BaseModel):
    conversation_id: int
    farmer_id: int
    nlp: NLPAnalysisResult
    reply_text: str
    reply_text_ta: str
    reply_text_en: str
    safety_structure: SafetyStructuredResponse
    citations: List[KnowledgeCitation] = Field(default_factory=list)
    offer_expert_support: bool = False
    related_open_cases: List[Dict[str, Any]] = Field(default_factory=list)
    extracted_entities: Dict[str, Any] = Field(default_factory=dict)
    questions_asked: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)


# --- Support Cases & Experts ---
class SupportCaseCreate(BaseModel):
    farmer_id: Optional[int] = None
    farm_id: Optional[int] = None
    crop_id: Optional[int] = None
    conversation_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=120)
    problem_title: str = Field(..., min_length=3, max_length=250)
    original_message: str = Field(..., min_length=2, max_length=4000)
    transcript: Optional[str] = None
    normalized_summary: Optional[str] = None
    extracted_details: Dict[str, Any] = Field(default_factory=dict)
    symptoms: List[str] = Field(default_factory=list)
    follow_up_answers: Dict[str, Any] = Field(default_factory=dict)
    verified_guidance_summary: Optional[str] = None
    requires_expert: bool = True
    priority: Literal["low", "medium", "high", "critical"] = "medium"


class SupportCaseUpdate(BaseModel):
    status: Optional[Literal["New", "Under Review", "Assigned", "Waiting for Farmer", "Resolved"]] = None
    priority: Optional[Literal["low", "medium", "high", "critical"]] = None
    verified_guidance_summary: Optional[str] = None


class CaseUpdateCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000)
    update_type: Literal[
        "status_change",
        "internal_note",
        "farmer_followup",
        "expert_advice",
        "assignment",
        "guidance",
    ] = "farmer_followup"
    is_internal: bool = False
    new_status: Optional[Literal["New", "Under Review", "Assigned", "Waiting for Farmer", "Resolved"]] = None


class AssignExpertRequest(BaseModel):
    expert_id: int
    assignment_notes: Optional[str] = None
    update_status_to: Literal["Assigned", "Under Review"] = "Assigned"


class ExpertCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=180)
    tamil_name: Optional[str] = None
    specialization: str = Field(..., min_length=2, max_length=200)
    organization: str = Field(..., min_length=2, max_length=200)
    phone: str = Field(..., min_length=8, max_length=30)
    email: Optional[str] = None
    district_coverage: str = Field(..., min_length=2, max_length=200)
    languages: List[str] = Field(default_factory=lambda: ["ta", "en"])
    availability_status: Literal["available", "busy", "offline"] = "available"


class ExpertUpdate(BaseModel):
    full_name: Optional[str] = None
    tamil_name: Optional[str] = None
    specialization: Optional[str] = None
    organization: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    district_coverage: Optional[str] = None
    availability_status: Optional[Literal["available", "busy", "offline"]] = None


# --- Memory ---
class MemorySaveRequest(BaseModel):
    farmer_id: int
    entity_type: Literal["farmer_note", "crop_observation", "correction"]
    crop_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=200)
    details: Dict[str, Any] = Field(default_factory=dict)


class MemoryRetrieveRequest(BaseModel):
    farmer_id: int
    query: Optional[str] = None
    crop_name: Optional[str] = None


# --- Knowledge ---
class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    crop: Optional[str] = None
    top_k: int = Field(default=3, ge=1, le=10)


# --- Ecosystem: Aggregation, Buyers, Orders, Payments ---
class AggregationItemInput(BaseModel):
    farmer_id: int
    crop_id: Optional[int] = None
    expected_quantity_kg: float = Field(..., gt=0)
    committed_quantity_kg: float = Field(..., gt=0)
    harvest_date: Optional[str] = None
    grade: str = "A"


class AggregationCreate(BaseModel):
    crop_name: str
    variety: Optional[str] = None
    village: str
    district: str
    target_quantity_kg: float = Field(..., gt=0)
    target_harvest_date: str
    notes: Optional[str] = None
    items: List[AggregationItemInput] = Field(default_factory=list)


class AggregationStatusUpdate(BaseModel):
    status: Literal["planning", "collecting", "ready", "dispatched", "completed"]
    collected_quantity_kg: Optional[float] = None


class BuyerCreate(BaseModel):
    organization_name: str
    contact_person: str
    phone: str
    email: Optional[str] = None
    buyer_type: Literal["wholesaler", "processor", "exporter", "retail_chain", "institutional"] = "wholesaler"
    location: str
    district: str


class BuyerRequirementCreate(BaseModel):
    buyer_id: int
    crop_name: str
    variety: Optional[str] = None
    quantity_kg: float = Field(..., gt=0)
    delivery_location: str
    buyer_offer_price_per_kg: float = Field(..., gt=0)
    reference_market_price_per_kg: Optional[float] = Field(default=None, gt=0)
    confirmed_price_per_kg: Optional[float] = Field(default=None, gt=0)
    expected_delivery_date: str
    quality_specs: Optional[str] = None


class OrderCreate(BaseModel):
    buyer_requirement_id: Optional[int] = None
    buyer_id: int
    aggregation_group_id: Optional[int] = None
    farmer_id: Optional[int] = None
    crop_name: str
    quantity_kg: float = Field(..., gt=0)
    agreed_price_per_kg: float = Field(..., gt=0)
    delivery_location: str


class OrderUpdate(BaseModel):
    transport_status: Optional[Literal["pending", "scheduled", "in_transit", "delivered"]] = None
    order_status: Optional[Literal["created", "confirmed", "dispatched", "delivered", "completed", "cancelled"]] = None
    location: Optional[str] = None
    vehicle_info: Optional[str] = None
    notes: Optional[str] = None


class PaymentUpdate(BaseModel):
    paid_amount: Optional[float] = Field(default=None, ge=0)
    payment_status: Optional[Literal["pending", "partial", "paid", "on_hold"]] = None
    transaction_reference: Optional[str] = None
    payment_date: Optional[str] = None
    notes: Optional[str] = None


class FeedbackCreate(BaseModel):
    conversation_id: Optional[int] = None
    support_case_id: Optional[int] = None
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None
    helpful: bool = True


# --- Farm Resources & Harvest Records ---
class FarmResourceCreate(BaseModel):
    farmer_id: Optional[int] = None
    farm_id: Optional[int] = None
    category: Literal["inputs", "machinery", "irrigation"]
    subcategory: str = Field(..., min_length=2, max_length=60)
    item_name: str = Field(..., min_length=2, max_length=160)
    item_name_ta: Optional[str] = Field(default=None, max_length=160)
    ownership_type: Literal["farmer_owned", "fpo_shared", "rented"] = "farmer_owned"
    quantity_label: str = Field(default="1 unit", max_length=80)
    condition_status: Literal["good", "needs_service", "in_use"] = "good"
    availability_status: Literal["available", "in_use", "requested"] = "available"
    notes: Optional[str] = None


class FarmResourceUpdate(BaseModel):
    availability_status: Optional[Literal["available", "in_use", "requested"]] = None
    condition_status: Optional[Literal["good", "needs_service", "in_use"]] = None
    quantity_label: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = None


class FarmResourceOut(BaseModel):
    id: int
    farmer_id: Optional[int] = None
    farm_id: Optional[int] = None
    category: str
    subcategory: str
    item_name: str
    item_name_ta: Optional[str] = None
    ownership_type: str
    quantity_label: str
    condition_status: str
    availability_status: str
    notes: Optional[str] = None
    is_demo: bool
    created_at: datetime


class HarvestRecordCreate(BaseModel):
    farmer_id: Optional[int] = None
    farm_id: Optional[int] = None
    crop_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=120)
    variety: Optional[str] = None
    harvest_date: str = Field(..., min_length=4, max_length=30)
    quantity_kg: float = Field(..., gt=0)
    quality_grade: str = Field(default="A", max_length=20)
    storage_location: Optional[str] = Field(default=None, max_length=180)
    notes: Optional[str] = None


class HarvestRecordOut(BaseModel):
    id: int
    farmer_id: int
    farm_id: Optional[int] = None
    crop_id: Optional[int] = None
    crop_name: str
    variety: Optional[str] = None
    harvest_date: str
    quantity_kg: float
    quality_grade: str
    storage_location: Optional[str] = None
    notes: Optional[str] = None
    is_demo: bool
    created_at: datetime


# --- P0-A: Pre-Order Lifecycle (Harvest Listings, Bookings, Counter-Offers) ---
class HarvestListingCreate(BaseModel):
    farmer_id: Optional[int] = None
    farm_id: Optional[int] = None
    crop_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=120)
    crop_name_ta: Optional[str] = Field(default=None, max_length=120)
    variety: Optional[str] = Field(default=None, max_length=120)
    quality_grade: str = Field(default="A", max_length=20)
    expected_harvest_date: str = Field(..., min_length=4, max_length=30)
    harvest_location: str = Field(..., min_length=2, max_length=180)
    district: str = Field(..., min_length=2, max_length=150)
    total_available_kg: float = Field(..., gt=0, le=500000)
    reference_market_price_per_kg: Optional[float] = Field(default=None, gt=0)
    expected_price_per_kg: float = Field(..., gt=0, le=10000)
    notes: Optional[str] = None


class PreOrderBookingCreate(BaseModel):
    harvest_listing_id: int
    buyer_id: Optional[int] = None
    buyer_requirement_id: Optional[int] = None
    requested_quantity_kg: float = Field(..., gt=0, le=500000)
    offer_price_per_kg: float = Field(..., gt=0, le=10000)
    delivery_location: str = Field(..., min_length=2, max_length=180)
    expected_delivery_date: Optional[str] = None
    idempotency_key: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = None


class CounterOfferCreate(BaseModel):
    proposed_quantity_kg: float = Field(..., gt=0, le=500000)
    proposed_price_per_kg: float = Field(..., gt=0, le=10000)
    message: Optional[str] = None


class BookingActionRequest(BaseModel):
    reason: Optional[str] = None
    agreed_quantity_kg: Optional[float] = Field(default=None, gt=0, le=500000)
    agreed_price_per_kg: Optional[float] = Field(default=None, gt=0, le=10000)


# --- P0-B: Aggregation Quality Verification & Farmer-Wise Order Allocation ---
class AggregationQualityVerify(BaseModel):
    verified_quantity_kg: float = Field(..., ge=0, le=500000)
    grade: str = Field(default="A", max_length=20)
    moisture_pct: Optional[float] = Field(default=None, ge=0, le=100)
    verification_status: Literal["pending", "verified", "rejected"] = "verified"
    inspector_notes: Optional[str] = None


class AllocationLineInput(BaseModel):
    aggregation_item_id: int
    allocated_quantity_kg: float = Field(..., gt=0, le=500000)
    notes: Optional[str] = None


class OrderAllocationRequest(BaseModel):
    order_id: int
    allocations: List[AllocationLineInput] = Field(..., min_length=1)


# --- P0-C: Actual Net Return Calculator ---
class NetReturnUpdate(BaseModel):
    estimated_transport_cost: float = Field(default=0.0, ge=0)
    estimated_loading_cost: float = Field(default=0.0, ge=0)
    estimated_commission_cost: float = Field(default=0.0, ge=0)
    estimated_storage_cost: float = Field(default=0.0, ge=0)
    estimated_wastage_cost: float = Field(default=0.0, ge=0)
    estimated_other_expenses: float = Field(default=0.0, ge=0)

    actual_transport_cost: float = Field(default=0.0, ge=0)
    actual_loading_cost: float = Field(default=0.0, ge=0)
    actual_commission_cost: float = Field(default=0.0, ge=0)
    actual_storage_cost: float = Field(default=0.0, ge=0)
    wastage_kg: float = Field(default=0.0, ge=0)
    actual_wastage_cost: Optional[float] = Field(default=None, ge=0)
    actual_other_expenses: float = Field(default=0.0, ge=0)
    is_finalized: bool = False
    notes: Optional[str] = None


# --- P0-D: Payment Settlement Reconciliation ---
class PaymentTransactionCreate(BaseModel):
    direction: Literal["buyer_to_fpo", "fpo_to_farmer"]
    payment_stage: Literal["advance", "partial", "final"] = "partial"
    farmer_id: Optional[int] = None
    amount: float = Field(..., gt=0)
    payment_mode: Literal["bank_transfer_tracked", "neft_rtgs", "upi", "cheque", "cash_receipt"] = "bank_transfer_tracked"
    transaction_reference: Optional[str] = Field(default=None, max_length=120)
    payment_date: Optional[str] = None
    notes: Optional[str] = None


class FarmerSettlementItemInput(BaseModel):
    farmer_id: int
    allocated_quantity_kg: float = Field(default=0.0, ge=0)
    gross_share_amount: float = Field(..., ge=0)
    deducted_expenses_amount: float = Field(default=0.0, ge=0)
    notes: Optional[str] = None


class FarmerSettlementPlanRequest(BaseModel):
    settlements: List[FarmerSettlementItemInput] = Field(..., min_length=1)


class PaymentReminderCreate(BaseModel):
    target_role: Literal["buyer", "farmer"]
    target_id: Optional[int] = None
    amount_due: float = Field(..., gt=0)
    due_date: Optional[str] = None
    message: str = Field(..., min_length=3, max_length=500)


class NetReturnPreviewRequest(BaseModel):
    quantity_kg: float = Field(..., gt=0)
    final_agreed_price_per_kg: float = Field(..., gt=0)
    reference_market_price_per_kg: Optional[float] = Field(default=None, gt=0)
    buyer_offer_price_per_kg: Optional[float] = Field(default=None, gt=0)
    estimated_transport_cost: float = Field(default=0.0, ge=0)
    estimated_loading_cost: float = Field(default=0.0, ge=0)
    estimated_commission_cost: float = Field(default=0.0, ge=0)
    estimated_storage_cost: float = Field(default=0.0, ge=0)
    estimated_wastage_cost: float = Field(default=0.0, ge=0)
    estimated_other_expenses: float = Field(default=0.0, ge=0)
    actual_transport_cost: float = Field(default=0.0, ge=0)
    actual_loading_cost: float = Field(default=0.0, ge=0)
    actual_commission_cost: float = Field(default=0.0, ge=0)
    actual_storage_cost: float = Field(default=0.0, ge=0)
    wastage_kg: float = Field(default=0.0, ge=0)
    actual_wastage_cost: Optional[float] = Field(default=None, ge=0)
    actual_other_expenses: float = Field(default=0.0, ge=0)


# --- P0-E: Transporter Operations ---
class TransporterCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=180)
    organization_name: Optional[str] = Field(default=None, max_length=200)
    phone: str = Field(..., min_length=8, max_length=30)
    district: str = Field(..., min_length=2, max_length=150)
    license_number: Optional[str] = Field(default=None, max_length=80)
    password: Optional[str] = Field(default=None, min_length=4, max_length=128)


class TransporterVerifyRequest(BaseModel):
    verification_status: Literal["pending", "verified", "rejected"]


class VehicleCreate(BaseModel):
    transporter_id: Optional[int] = None
    vehicle_number: str = Field(..., min_length=4, max_length=40)
    vehicle_type: Literal["tractor", "mini_truck", "lorry", "tempo"]
    capacity_kg: float = Field(..., gt=0, le=100000)
    notes: Optional[str] = None


class TransportJobCreate(BaseModel):
    order_id: int
    pickup_location: str = Field(..., min_length=2, max_length=180)
    drop_location: str = Field(..., min_length=2, max_length=180)
    scheduled_pickup_at: Optional[str] = None
    cargo_weight_kg: float = Field(..., gt=0)
    estimated_transport_cost: float = Field(default=0.0, ge=0)
    driver_notes: Optional[str] = None


class TransportJobAssignRequest(BaseModel):
    transporter_id: Optional[int] = None
    vehicle_id: int
    scheduled_pickup_at: Optional[str] = None
    estimated_transport_cost: Optional[float] = Field(default=None, ge=0)


class TransportJobStatusUpdate(BaseModel):
    job_status: Literal["pickup_scheduled", "loading_confirmed", "in_transit", "delivered", "cancelled"]
    actual_transport_cost: Optional[float] = Field(default=None, ge=0)
    location: Optional[str] = None
    driver_notes: Optional[str] = None


# --- P0-F: Buyer-Side Portal ---
class BuyerRegisterRequest(BaseModel):
    organization_name: str = Field(..., min_length=2, max_length=200)
    contact_person: str = Field(..., min_length=2, max_length=180)
    phone: str = Field(..., min_length=8, max_length=30)
    email: Optional[str] = Field(default=None, max_length=200)
    buyer_type: Literal["wholesaler", "processor", "exporter", "retail_chain", "institutional"] = "wholesaler"
    location: str = Field(..., min_length=2, max_length=150)
    district: str = Field(..., min_length=2, max_length=150)
    password: Optional[str] = Field(default=None, min_length=4, max_length=128)


class BuyerVerifyRequest(BaseModel):
    verified_status: Literal["pending", "verified", "rejected"]


class BuyerPortalRequirementCreate(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=120)
    variety: Optional[str] = Field(default=None, max_length=120)
    quantity_kg: float = Field(..., gt=0, le=500000)
    delivery_location: str = Field(..., min_length=2, max_length=180)
    buyer_offer_price_per_kg: float = Field(..., gt=0, le=10000)
    reference_market_price_per_kg: Optional[float] = Field(default=None, gt=0)
    expected_delivery_date: str = Field(..., min_length=4, max_length=30)
    quality_specs: Optional[str] = None


# --- P1: Trade Communication & Crop-Wise Income/Expense Ledger ---
class TradeMessageCreate(BaseModel):
    booking_id: Optional[int] = None
    harvest_listing_id: Optional[int] = None
    message: str = Field(..., min_length=1, max_length=2000)


class CropLedgerCreate(BaseModel):
    farmer_id: Optional[int] = None
    crop_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=120)
    entry_type: Literal["income", "expense"]
    category: str = Field(..., min_length=2, max_length=80)
    amount: float = Field(..., gt=0)
    entry_date: str = Field(..., min_length=4, max_length=30)
    notes: Optional[str] = None


# --- Swipe to Call: Verified FPO Officer & Local Support Network ---
class FpoOfficerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fpo_code: str
    fpo_name: str
    officer_name: str
    role_title: str
    phone: str
    district: str
    taluk: Optional[str] = None
    verification_status: str
    availability_status: Optional[str] = None
    is_demo: bool = False


class LocalSupportContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    service_type: str
    service_label_ta: str
    service_label_en: str
    name: str
    organization: Optional[str] = None
    phone: str
    village: str
    taluk: Optional[str] = None
    district: str
    verification_status: str
    availability_status: Optional[str] = None
    notes: Optional[str] = None
    is_demo: bool = False


class LocalSupportContactCreate(BaseModel):
    service_type: Literal["tractor_operator", "farm_worker", "equipment_provider", "agri_support"]
    service_label_ta: str = Field(..., min_length=2, max_length=120)
    service_label_en: str = Field(..., min_length=2, max_length=120)
    name: str = Field(..., min_length=2, max_length=180)
    organization: Optional[str] = Field(default=None, max_length=180)
    phone: str = Field(..., min_length=8, max_length=20)
    village: str = Field(..., min_length=2, max_length=150)
    taluk: Optional[str] = Field(default=None, max_length=150)
    district: str = Field(..., min_length=2, max_length=150)
    availability_status: Optional[str] = Field(default=None, max_length=60)
    notes: Optional[str] = None
    verification_status: Literal["pending", "verified"] = "pending"


class LocalSupportContactVerifyRequest(BaseModel):
    verification_status: Literal["pending", "verified", "suspended"]


class SupportContactsBundleOut(BaseModel):
    farmer_location: dict
    fpo_officer: Optional[FpoOfficerOut] = None
    local_contacts: list[LocalSupportContactOut] = []


class CallIntentLogRequest(BaseModel):
    contact_category: Literal["fpo_officer", "local_support"]
    contact_id: int
    farmer_id: Optional[int] = None


# --- Unified Voice IVR & Inclusive Multi-Channel Support Schemas ---
class TelephonyConfigOut(BaseModel):
    telephony_provider: str
    telephony_mode: Literal["SIMULATOR_MODE", "LIVE_PROVIDER"]
    is_live_telephony_configured: bool
    helpline_number: str
    missed_call_number: str
    sms_provider: str
    sms_mode: Literal["SIMULATOR_MODE", "LIVE_PROVIDER"]
    is_live_sms_configured: bool
    sms_sender_id: str
    note: str


class CallerLookupRequest(BaseModel):
    phone: str = Field(..., min_length=8, max_length=25)


class SetIvrPinRequest(BaseModel):
    pin: str = Field(..., min_length=4, max_length=6, pattern=r"^\d{4,6}$")


class VerifyIvrPinRequest(BaseModel):
    session_code: Optional[str] = None
    phone: Optional[str] = None
    pin: str = Field(..., min_length=4, max_length=6, pattern=r"^\d{4,6}$")


class IvrStartCallRequest(BaseModel):
    caller_phone: str = Field(..., min_length=8, max_length=25)
    called_number: Optional[str] = None
    channel_mode: Literal["simulator", "pstn_webhook", "missed_call_callback"] = "simulator"
    language: str = "ta"
    external_call_sid: Optional[str] = None


class IvrInputRequest(BaseModel):
    session_code: str
    digit: Optional[str] = Field(default=None, max_length=16)
    speech_text: Optional[str] = Field(default=None, max_length=500)


class IvrEndCallRequest(BaseModel):
    session_code: str
    reason: str = "caller_hangup"


class MissedCallWebhookRequest(BaseModel):
    caller_phone: str = Field(..., min_length=8, max_length=25)
    called_number: Optional[str] = None
    provider_name: str = "simulator_local"
    provider_event_id: Optional[str] = None
    notes: Optional[str] = None
    preferred_language: str = "ta"


class CallbackRequestCreate(BaseModel):
    caller_phone: str = Field(..., min_length=8, max_length=25)
    source_channel: Literal["missed_call", "ivr_menu", "web_support", "swipe_to_call", "sms"] = "web_support"
    reason_category: str = "general_support"
    notes: Optional[str] = None
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    preferred_language: str = "ta"
    idempotency_key: Optional[str] = None


class CallbackAssignRequest(BaseModel):
    officer_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    notes: Optional[str] = None


class CallbackStatusUpdateRequest(BaseModel):
    callback_status: Literal["pending", "assigned", "calling", "completed", "retry_scheduled", "escalated", "cancelled"]
    notes: Optional[str] = None
    priority: Optional[Literal["low", "medium", "high", "urgent"]] = None


class CallAttemptCreateRequest(BaseModel):
    call_outcome: Literal["initiated", "connected", "no_answer", "busy", "switched_off", "wrong_number", "resolved"]
    duration_seconds: Optional[int] = Field(default=None, ge=0)
    summary: Optional[str] = None
    escalate_to_case: bool = False


class SmsSendRequest(BaseModel):
    recipient_phone: str = Field(..., min_length=8, max_length=25)
    template_key: str = Field(..., min_length=2, max_length=80)
    language: str = "ta"
    message_body: Optional[str] = None
    variables: dict = {}
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[int] = None


class SmsDeliveryWebhookRequest(BaseModel):
    provider_name: str = "simulator_local"
    provider_message_id: str
    delivery_status: Literal["queued_with_provider", "sent", "delivered", "failed"]
    error_message: Optional[str] = None
    provider_event_id: Optional[str] = None


class NearbyCropOut(BaseModel):
    crop_id: int
    crop_name: str
    crop_name_ta: Optional[str] = None
    variety: Optional[str] = None
    crop_stage: Optional[str] = None
    expected_harvest_date: Optional[str] = None
    status: str
    locality: str
    district: str
    distance_km: Optional[float] = None
    approximate_area_acres: Optional[float] = None
    farmer_display_name: str


class NearbyCropsListOut(BaseModel):
    items: List[NearbyCropOut]
    total: int
    limit: int
    offset: int
    sharing_schema_ready: bool = True


class NearbySharingOut(BaseModel):
    share_cultivation_nearby: bool = False
    share_area_nearby: bool = False
    nearby_locality_label: Optional[str] = None
    sharing_schema_ready: bool = True


class NearbySharingUpdate(BaseModel):
    share_cultivation_nearby: bool
    share_area_nearby: bool = False
    nearby_locality_label: Optional[str] = Field(default=None, max_length=150)

