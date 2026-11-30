"""SQLAlchemy 2.0 ORM entities covering all 21 UZHAVAN360 relational tables."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    supabase_uid: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False).with_variant(String(64), "sqlite"),
        unique=True,
        nullable=True,
    )
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200), unique=True, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="ta", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ivr_pin_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ivr_pin_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ivr_pin_locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sms_consent: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    voice_consent: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    farmer_profile: Mapped[Optional["Farmer"]] = relationship("Farmer", back_populates="user", uselist=False)


class Farmer(Base):
    __tablename__ = "farmers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    tamil_name: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), unique=True, nullable=True)
    village: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    taluk: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    state: Mapped[str] = mapped_column(String(100), default="Tamil Nadu", nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="ta", nullable=False)
    fpo_member_code: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True)
    assigned_fpo_officer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("fpo_officers.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    user: Mapped[Optional[User]] = relationship("User", back_populates="farmer_profile")
    farms: Mapped[list["Farm"]] = relationship("Farm", back_populates="farmer", cascade="all, delete-orphan")
    crops: Mapped[list["Crop"]] = relationship("Crop", back_populates="farmer", cascade="all, delete-orphan")
    conversations: Mapped[list["Conversation"]] = relationship(
        "Conversation", back_populates="farmer", cascade="all, delete-orphan"
    )
    support_cases: Mapped[list["SupportCase"]] = relationship(
        "SupportCase", back_populates="farmer", cascade="all, delete-orphan"
    )


class Farm(Base):
    __tablename__ = "farms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    farm_name: Mapped[str] = mapped_column(String(180), nullable=False)
    village: Mapped[str] = mapped_column(String(150), nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    total_area_acres: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    soil_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    irrigation_source: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    farmer: Mapped[Farmer] = relationship("Farmer", back_populates="farms")
    crops: Mapped[list["Crop"]] = relationship("Crop", back_populates="farm", cascade="all, delete-orphan")


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farm_id: Mapped[int] = mapped_column(ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    crop_name_ta: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    area_acres: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    sowing_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    crop_stage: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    expected_harvest_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    irrigation_method: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    farm: Mapped[Farm] = relationship("Farm", back_populates="crops")
    farmer: Mapped[Farmer] = relationship("Farmer", back_populates="crops")


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    support_case_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    current_intent: Mapped[str] = mapped_column(String(80), default="unknown", nullable=False)
    language_detected: Mapped[str] = mapped_column(String(30), default="ta", nullable=False)
    extracted_entities_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    questions_asked_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    missing_information_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    last_question_field: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    farmer: Mapped[Farmer] = relationship("Farmer", back_populates="conversations")
    messages: Mapped[list["ConversationMessage"]] = relationship(
        "ConversationMessage", back_populates="conversation", cascade="all, delete-orphan"
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    sender: Mapped[str] = mapped_column(String(20), nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    detected_language: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    intent: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, default=0.0, nullable=True)
    entities_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    nlp_provider_used: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    safety_payload_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citations_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    audio_meta_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    conversation: Mapped[Conversation] = relationship("Conversation", back_populates="messages")


class SupportCase(Base):
    __tablename__ = "support_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    farm_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farms.id", ondelete="SET NULL"), nullable=True)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    conversation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True
    )
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    problem_title: Mapped[str] = mapped_column(String(250), nullable=False)
    original_message: Mapped[str] = mapped_column(Text, nullable=False)
    transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    normalized_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_details_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    symptoms_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    follow_up_answers_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    verified_guidance_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    requires_expert: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="New", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    farmer: Mapped[Farmer] = relationship("Farmer", back_populates="support_cases")
    updates: Mapped[list["CaseUpdate"]] = relationship(
        "CaseUpdate", back_populates="support_case", cascade="all, delete-orphan"
    )
    assignments: Mapped[list["ExpertAssignment"]] = relationship(
        "ExpertAssignment", back_populates="support_case", cascade="all, delete-orphan"
    )


class CaseUpdate(Base):
    __tablename__ = "case_updates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    support_case_id: Mapped[int] = mapped_column(ForeignKey("support_cases.id", ondelete="CASCADE"), nullable=False)
    author_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    author_role: Mapped[str] = mapped_column(String(30), nullable=False)
    author_name: Mapped[str] = mapped_column(String(180), nullable=False)
    update_type: Mapped[str] = mapped_column(String(40), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    previous_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    new_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    support_case: Mapped[SupportCase] = relationship("SupportCase", back_populates="updates")


class Expert(Base):
    __tablename__ = "experts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    tamil_name: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    specialization: Mapped[str] = mapped_column(String(200), nullable=False)
    organization: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    district_coverage: Mapped[str] = mapped_column(String(200), nullable=False)
    languages_json: Mapped[str] = mapped_column(Text, default='["ta", "en"]', nullable=False)
    availability_status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    assignments: Mapped[list["ExpertAssignment"]] = relationship(
        "ExpertAssignment", back_populates="expert", cascade="all, delete-orphan"
    )


class ExpertAssignment(Base):
    __tablename__ = "expert_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    support_case_id: Mapped[int] = mapped_column(ForeignKey("support_cases.id", ondelete="CASCADE"), nullable=False)
    expert_id: Mapped[int] = mapped_column(ForeignKey("experts.id", ondelete="CASCADE"), nullable=False)
    assigned_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assignment_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expert_recommendation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="assigned", nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    support_case: Mapped[SupportCase] = relationship("SupportCase", back_populates="assignments")
    expert: Mapped[Expert] = relationship("Expert", back_populates="assignments")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doc_code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    title_ta: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    issuing_organization: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    crop: Mapped[str] = mapped_column(String(100), nullable=False)
    topic: Mapped[str] = mapped_column(String(150), nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="en", nullable=False)
    publication_date: Mapped[str] = mapped_column(String(40), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="verified", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    chunks: Mapped[list["KnowledgeChunk"]] = relationship(
        "KnowledgeChunk", back_populates="document", cascade="all, delete-orphan"
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    keywords_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    embedding_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    document: Mapped[KnowledgeDocument] = relationship("KnowledgeDocument", back_populates="chunks")


class AggregationGroup(Base):
    __tablename__ = "aggregation_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    village: Mapped[str] = mapped_column(String(150), nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    target_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    collected_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    target_harvest_date: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="planning", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    items: Mapped[list["AggregationItem"]] = relationship(
        "AggregationItem", back_populates="group", cascade="all, delete-orphan"
    )


class AggregationItem(Base):
    __tablename__ = "aggregation_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aggregation_group_id: Mapped[int] = mapped_column(
        ForeignKey("aggregation_groups.id", ondelete="CASCADE"), nullable=False
    )
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    expected_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    committed_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    verified_quantity_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    moisture_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    allocated_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    inspector_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    harvest_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    grade: Mapped[str] = mapped_column(String(20), default="A", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pledged", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    group: Mapped[AggregationGroup] = relationship("AggregationGroup", back_populates="items")


class Buyer(Base):
    __tablename__ = "buyers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    organization_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_person: Mapped[str] = mapped_column(String(180), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    buyer_type: Mapped[str] = mapped_column(String(50), default="wholesaler", nullable=False)
    location: Mapped[str] = mapped_column(String(150), nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    verified_status: Mapped[str] = mapped_column(String(30), default="verified", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    requirements: Mapped[list["BuyerRequirement"]] = relationship(
        "BuyerRequirement", back_populates="buyer", cascade="all, delete-orphan"
    )


class BuyerRequirement(Base):
    __tablename__ = "buyer_requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_location: Mapped[str] = mapped_column(String(180), nullable=False)
    buyer_offer_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    reference_market_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    confirmed_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_delivery_date: Mapped[str] = mapped_column(String(30), nullable=False)
    quality_specs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    connection_status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    buyer: Mapped[Buyer] = relationship("Buyer", back_populates="requirements")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    buyer_requirement_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("buyer_requirements.id", ondelete="SET NULL"), nullable=True
    )
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False)
    aggregation_group_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("aggregation_groups.id", ondelete="SET NULL"), nullable=True
    )
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_location: Mapped[str] = mapped_column(String(180), nullable=False)
    transport_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    order_status: Mapped[str] = mapped_column(String(30), default="created", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    logistics_updates: Mapped[list["LogisticsUpdate"]] = relationship(
        "LogisticsUpdate", back_populates="order", cascade="all, delete-orphan"
    )
    payments: Mapped[list["Payment"]] = relationship("Payment", back_populates="order", cascade="all, delete-orphan")


class LogisticsUpdate(Base):
    __tablename__ = "logistics_updates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    location: Mapped[str] = mapped_column(String(180), nullable=False)
    transport_status: Mapped[str] = mapped_column(String(40), nullable=False)
    vehicle_info: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_by: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    order: Mapped[Order] = relationship("Order", back_populates="logistics_updates")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    buyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("buyers.id", ondelete="SET NULL"), nullable=True)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    paid_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    pending_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    payment_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    transaction_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    payment_mode: Mapped[Optional[str]] = mapped_column(String(60), default="bank_transfer_tracked", nullable=True)
    payment_date: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provider_configured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    order: Mapped[Order] = relationship("Order", back_populates="payments")


class SyncRecord(Base):
    __tablename__ = "sync_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    operation: Mapped[str] = mapped_column(String(20), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    sync_status: Mapped[str] = mapped_column(String(30), default="local_only", nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    remote_target: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    conversation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True
    )
    support_case_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("support_cases.id", ondelete="SET NULL"), nullable=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    helpful: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FarmResource(Base):
    __tablename__ = "farm_resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=True)
    farm_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farms.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    subcategory: Mapped[str] = mapped_column(String(60), nullable=False)
    item_name: Mapped[str] = mapped_column(String(160), nullable=False)
    item_name_ta: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    ownership_type: Mapped[str] = mapped_column(String(40), default="farmer_owned", nullable=False)
    quantity_label: Mapped[str] = mapped_column(String(80), default="1 unit", nullable=False)
    condition_status: Mapped[str] = mapped_column(String(40), default="good", nullable=False)
    availability_status: Mapped[str] = mapped_column(String(40), default="available", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)




class HarvestRecord(Base):
    __tablename__ = "harvest_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    farm_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farms.id", ondelete="SET NULL"), nullable=True)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    harvest_date: Mapped[str] = mapped_column(String(30), nullable=False)
    quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    quality_grade: Mapped[str] = mapped_column(String(20), default="A", nullable=False)
    storage_location: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)




class HarvestListing(Base):
    __tablename__ = "harvest_listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    farm_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farms.id", ondelete="SET NULL"), nullable=True)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    crop_name_ta: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    variety: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    quality_grade: Mapped[str] = mapped_column(String(20), default="A", nullable=False)
    expected_harvest_date: Mapped[str] = mapped_column(String(30), nullable=False)
    harvest_location: Mapped[str] = mapped_column(String(180), nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    total_available_kg: Mapped[float] = mapped_column(Float, nullable=False)
    booked_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    remaining_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    reference_market_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    listing_status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    bookings: Mapped[list["PreOrderBooking"]] = relationship(
        "PreOrderBooking", back_populates="harvest_listing", cascade="all, delete-orphan"
    )


class PreOrderBooking(Base):
    __tablename__ = "pre_order_bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    harvest_listing_id: Mapped[int] = mapped_column(
        ForeignKey("harvest_listings.id", ondelete="CASCADE"), nullable=False
    )
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    buyer_requirement_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("buyer_requirements.id", ondelete="SET NULL"), nullable=True
    )
    requested_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    reserved_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    agreed_quantity_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reference_market_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    initial_offer_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    current_offer_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    booking_status: Mapped[str] = mapped_column(String(30), default="requested", nullable=False)
    last_offered_by: Mapped[str] = mapped_column(String(30), default="buyer", nullable=False)
    delivery_location: Mapped[str] = mapped_column(String(180), nullable=False)
    expected_delivery_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    converted_order_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("orders.id", ondelete="SET NULL"), nullable=True
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    harvest_listing: Mapped[HarvestListing] = relationship("HarvestListing", back_populates="bookings")
    offers: Mapped[list["NegotiationOffer"]] = relationship(
        "NegotiationOffer", back_populates="booking", cascade="all, delete-orphan"
    )


class NegotiationOffer(Base):
    __tablename__ = "negotiation_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("pre_order_bookings.id", ondelete="CASCADE"), nullable=False)
    offered_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    offered_by_role: Mapped[str] = mapped_column(String(30), nullable=False)
    offered_by_name: Mapped[str] = mapped_column(String(180), nullable=False)
    offer_type: Mapped[str] = mapped_column(String(30), nullable=False)
    proposed_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    proposed_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    booking: Mapped[PreOrderBooking] = relationship("PreOrderBooking", back_populates="offers")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    actor_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_role: Mapped[str] = mapped_column(String(30), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(180), nullable=False)
    details_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FarmerAllocation(Base):
    __tablename__ = "farmer_allocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    aggregation_group_id: Mapped[int] = mapped_column(
        ForeignKey("aggregation_groups.id", ondelete="CASCADE"), nullable=False
    )
    aggregation_item_id: Mapped[int] = mapped_column(
        ForeignKey("aggregation_items.id", ondelete="CASCADE"), nullable=False
    )
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    allocated_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    gross_amount: Mapped[float] = mapped_column(Float, nullable=False)
    allocation_status: Mapped[str] = mapped_column(String(30), default="allocated", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OrderCostBreakdown(Base):
    __tablename__ = "order_cost_breakdowns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    reference_market_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    buyer_offer_price_per_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    final_agreed_price_per_kg: Mapped[float] = mapped_column(Float, nullable=False)
    billable_quantity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    gross_selling_value: Mapped[float] = mapped_column(Float, nullable=False)

    estimated_transport_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_loading_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_commission_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_storage_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_wastage_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_other_expenses: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_total_expenses: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_net_return: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    actual_transport_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_loading_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_commission_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_storage_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    wastage_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_wastage_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_other_expenses: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_total_expenses: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_net_return: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_finalized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)




class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tx_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id", ondelete="CASCADE"), nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    direction: Mapped[str] = mapped_column(String(30), nullable=False)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    buyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("buyers.id", ondelete="SET NULL"), nullable=True)
    payment_stage: Mapped[str] = mapped_column(String(20), default="partial", nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    payment_mode: Mapped[str] = mapped_column(String(60), default="bank_transfer_tracked", nullable=False)
    transaction_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    payment_date: Mapped[str] = mapped_column(String(40), nullable=False)
    recorded_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    recorded_by_name: Mapped[str] = mapped_column(String(180), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)




class FarmerSettlement(Base):
    __tablename__ = "farmer_settlements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id", ondelete="CASCADE"), nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    allocated_quantity_kg: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    gross_share_amount: Mapped[float] = mapped_column(Float, nullable=False)
    deducted_expenses_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    net_payable_amount: Mapped[float] = mapped_column(Float, nullable=False)
    paid_to_farmer_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    pending_farmer_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    settlement_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PaymentReminder(Base):
    __tablename__ = "payment_reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id", ondelete="CASCADE"), nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    target_role: Mapped[str] = mapped_column(String(30), nullable=False)
    target_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    amount_due: Mapped[float] = mapped_column(Float, nullable=False)
    due_date: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reminder_status: Mapped[str] = mapped_column(String(30), default="sent", nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(180), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Transporter(Base):
    __tablename__ = "transporters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    transporter_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    organization_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    phone: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    license_number: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)



    vehicles: Mapped[list["Vehicle"]] = relationship(
        "Vehicle", back_populates="transporter", cascade="all, delete-orphan"
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transporter_id: Mapped[int] = mapped_column(ForeignKey("transporters.id", ondelete="CASCADE"), nullable=False)
    vehicle_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(40), nullable=False)
    capacity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    availability_status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)



    transporter: Mapped[Transporter] = relationship("Transporter", back_populates="vehicles")


class TransportJob(Base):
    __tablename__ = "transport_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    transporter_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("transporters.id", ondelete="SET NULL"), nullable=True
    )
    vehicle_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    pickup_location: Mapped[str] = mapped_column(String(180), nullable=False)
    drop_location: Mapped[str] = mapped_column(String(180), nullable=False)
    scheduled_pickup_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    cargo_weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_transport_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_transport_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    job_status: Mapped[str] = mapped_column(String(30), default="requested", nullable=False)
    loading_confirmed_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    dispatched_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    delivered_at: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    driver_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)




class TradeMessage(Base):
    __tablename__ = "trade_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    booking_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("pre_order_bookings.id", ondelete="CASCADE"), nullable=True
    )
    harvest_listing_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("harvest_listings.id", ondelete="CASCADE"), nullable=True
    )
    sender_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sender_role: Mapped[str] = mapped_column(String(30), nullable=False)
    sender_name: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CropLedgerEntry(Base):
    __tablename__ = "crop_ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    crop_id: Mapped[Optional[int]] = mapped_column(ForeignKey("crops.id", ondelete="SET NULL"), nullable=True)
    crop_name: Mapped[str] = mapped_column(String(120), nullable=False)
    entry_type: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    entry_date: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class FpoOfficer(Base):
    __tablename__ = "fpo_officers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    fpo_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    fpo_name: Mapped[str] = mapped_column(String(180), nullable=False)
    officer_name: Mapped[str] = mapped_column(String(180), nullable=False)
    role_title: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    taluk: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    availability_status: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LocalSupportContact(Base):
    __tablename__ = "local_support_contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_type: Mapped[str] = mapped_column(String(50), nullable=False)
    service_label_ta: Mapped[str] = mapped_column(String(120), nullable=False)
    service_label_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    organization: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    village: Mapped[str] = mapped_column(String(150), nullable=False)
    taluk: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    district: Mapped[str] = mapped_column(String(150), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    availability_status: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class IvrCallSession(Base):
    __tablename__ = "ivr_call_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    external_call_sid: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    provider_name: Mapped[str] = mapped_column(String(60), default="simulator_local", nullable=False)
    caller_phone_raw: Mapped[str] = mapped_column(String(30), nullable=False)
    caller_phone_normalized: Mapped[str] = mapped_column(String(30), nullable=False)
    called_number: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    channel_mode: Mapped[str] = mapped_column(String(40), default="simulator", nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    buyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("buyers.id", ondelete="SET NULL"), nullable=True)
    fpo_officer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("fpo_officers.id", ondelete="SET NULL"), nullable=True)
    caller_role: Mapped[str] = mapped_column(String(40), default="unknown", nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="ta", nullable=False)
    is_authenticated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pin_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    current_menu: Mapped[str] = mapped_column(String(60), default="welcome", nullable=False)
    current_step: Mapped[str] = mapped_column(String(80), default="root", nullable=False)
    previous_menu: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    state_data_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    session_status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    last_prompt_ta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_prompt_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ended_reason: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class IvrInteractionLog(Base):
    __tablename__ = "ivr_interaction_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("ivr_call_sessions.id", ondelete="CASCADE"), nullable=False)
    turn_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    menu_state: Mapped[str] = mapped_column(String(60), nullable=False)
    step_state: Mapped[str] = mapped_column(String(80), nullable=False)
    dtmf_input: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    speech_transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prompt_ta: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    action_taken: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    linked_entity_type: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    linked_entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    audio_mode: Mapped[str] = mapped_column(String(60), default="text_with_browser_tts_fallback", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TelephonyWebhookEvent(Base):
    __tablename__ = "telephony_webhook_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_name: Mapped[str] = mapped_column(String(60), nullable=False)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    provider_event_id: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    caller_phone_normalized: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    processing_status: Mapped[str] = mapped_column(String(40), default="processed", nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CallbackRequest(Base):
    __tablename__ = "callback_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    source_channel: Mapped[str] = mapped_column(String(40), nullable=False)
    caller_phone_raw: Mapped[str] = mapped_column(String(30), nullable=False)
    caller_phone_normalized: Mapped[str] = mapped_column(String(30), nullable=False)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    buyer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("buyers.id", ondelete="SET NULL"), nullable=True)
    support_case_id: Mapped[Optional[int]] = mapped_column(ForeignKey("support_cases.id", ondelete="SET NULL"), nullable=True)
    assigned_officer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("fpo_officers.id", ondelete="SET NULL"), nullable=True)
    assigned_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="ta", nullable=False)
    reason_category: Mapped[str] = mapped_column(String(80), default="general_support", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    callback_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class CallAttempt(Base):
    __tablename__ = "call_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    callback_request_id: Mapped[int] = mapped_column(ForeignKey("callback_requests.id", ondelete="CASCADE"), nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    staff_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    staff_name: Mapped[str] = mapped_column(String(180), nullable=False)
    call_outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SmsMessageLog(Base):
    __tablename__ = "sms_message_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message_code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    recipient_phone_raw: Mapped[str] = mapped_column(String(30), nullable=False)
    recipient_phone_normalized: Mapped[str] = mapped_column(String(30), nullable=False)
    farmer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("farmers.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    template_key: Mapped[str] = mapped_column(String(80), nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="ta", nullable=False)
    message_body: Mapped[str] = mapped_column(Text, nullable=False)
    provider_name: Mapped[str] = mapped_column(String(60), default="simulator_local", nullable=False)
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    delivery_status: Mapped[str] = mapped_column(String(40), default="simulated_queued", nullable=False)
    related_entity_type: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    related_entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
