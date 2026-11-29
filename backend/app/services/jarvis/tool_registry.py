"""Allowlisted Global JARVIS Tool Registry with Category A/B/C/D Safety & RBAC (Phase 9 & 10)."""
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ToolSpec:
    name: str
    category: str  # A=Read-only, B=Reversible form, C=Important business (requires confirm), D=Sensitive (blocked)
    allowed_roles: tuple
    description: str
    requires_confirmation: bool = False


TOOL_REGISTRY: Dict[str, ToolSpec] = {
    "navigate_to_page": ToolSpec(
        name="navigate_to_page",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "buyer", "transporter", "admin"),
        description="Navigate the authorized frontend router to a verified application page.",
    ),
    "open_tab": ToolSpec(
        name="open_tab",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "buyer", "transporter", "admin"),
        description="Switch to a verified horizontal tab on the target page.",
    ),
    "go_back": ToolSpec(
        name="go_back",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "buyer", "transporter", "admin"),
        description="Navigate back to the previous page or tab.",
    ),
    "get_farmer_profile": ToolSpec(
        name="get_farmer_profile",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "admin"),
        description="Retrieve authenticated farmer profile summary.",
    ),
    "get_farm_details": ToolSpec(
        name="get_farm_details",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "admin"),
        description="Retrieve farmer's registered farms and land details.",
    ),
    "get_crop_records": ToolSpec(
        name="get_crop_records",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "admin"),
        description="Retrieve crop records for the authenticated farmer.",
    ),
    "get_expected_harvest": ToolSpec(
        name="get_expected_harvest",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "admin"),
        description="Retrieve expected harvest dates and crop stages.",
    ),
    "search_harvest_listings": ToolSpec(
        name="search_harvest_listings",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "admin"),
        description="Search live harvest listings in the shared database.",
    ),
    "search_buyer_requirements": ToolSpec(
        name="search_buyer_requirements",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "admin"),
        description="Search open buyer requirements by crop or district.",
    ),
    "get_prebookings": ToolSpec(
        name="get_prebookings",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "admin"),
        description="Retrieve pre-booking requests.",
    ),
    "get_orders": ToolSpec(
        name="get_orders",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "transporter", "admin"),
        description="Retrieve orders visible to the authenticated user.",
    ),
    "get_order_status": ToolSpec(
        name="get_order_status",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "transporter", "admin"),
        description="Retrieve status and logistics details of a selected order.",
    ),
    "get_payment_status": ToolSpec(
        name="get_payment_status",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "admin"),
        description="Retrieve tracking-only payment summary (paid vs pending).",
    ),
    "get_transaction_history": ToolSpec(
        name="get_transaction_history",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "admin"),
        description="Retrieve recorded payment transactions.",
    ),
    "retrieve_farm_memory": ToolSpec(
        name="retrieve_farm_memory",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "expert", "admin"),
        description="Retrieve verified permanent Farm Memory notes and prior crop conversations.",
    ),
    "get_market_prices": ToolSpec(
        name="get_market_prices",
        category="A",
        allowed_roles=("farmer", "fpo_staff", "buyer", "admin"),
        description="Retrieve Agmarknet reference vs Farmer Expected vs Buyer Offer prices.",
    ),
    "start_form_flow": ToolSpec(
        name="start_form_flow",
        category="B",
        allowed_roles=("farmer", "fpo_staff", "buyer"),
        description="Start a reversible multi-turn form-filling flow.",
    ),
    "update_form_field": ToolSpec(
        name="update_form_field",
        category="B",
        allowed_roles=("farmer", "fpo_staff", "buyer"),
        description="Populate or update a field in the active form draft.",
    ),
    "create_harvest_listing": ToolSpec(
        name="create_harvest_listing",
        category="C",
        allowed_roles=("farmer", "fpo_staff"),
        description="Create a real HarvestListing in the shared backend after explicit confirmation.",
        requires_confirmation=True,
    ),
    "create_buyer_requirement": ToolSpec(
        name="create_buyer_requirement",
        category="C",
        allowed_roles=("buyer", "fpo_staff"),
        description="Create a BuyerRequirement after explicit confirmation.",
        requires_confirmation=True,
    ),
    "create_prebooking_request": ToolSpec(
        name="create_prebooking_request",
        category="C",
        allowed_roles=("buyer", "fpo_staff"),
        description="Initiate a pre-booking request after explicit confirmation.",
        requires_confirmation=True,
    ),
    "create_support_request": ToolSpec(
        name="create_support_request",
        category="C",
        allowed_roles=("farmer", "fpo_staff", "expert"),
        description="Create a real SupportCase visible in Farmer and FPO dashboards.",
        requires_confirmation=True,
    ),
    "request_fpo_callback": ToolSpec(
        name="request_fpo_callback",
        category="C",
        allowed_roles=("farmer", "fpo_staff", "buyer", "transporter"),
        description="Create a CallbackRequest in the FPO Multi-Channel queue.",
        requires_confirmation=True,
    ),
    "sensitive_financial_change": ToolSpec(
        name="sensitive_financial_change",
        category="D",
        allowed_roles=("fpo_staff", "admin"),
        description="Sensitive financial/security action; blocked from voice-only execution.",
        requires_confirmation=True,
    ),
}


# Authorized frontend route & tab registry (matches frontend/src/App.jsx strictly)
ROUTE_REGISTRY: Dict[str, Dict] = {
    "home": {"path": "/farmer/home", "roles": ("farmer",), "ta": "முகப்பு", "en": "Home"},
    "farm": {"path": "/farmer/farm", "roles": ("farmer",), "ta": "என் நிலம்", "en": "My Farm"},
    "crops": {"path": "/farmer/farm?tab=crops", "tab": "crops", "roles": ("farmer",), "ta": "பயிர்கள்", "en": "Crops"},
    "expected_harvest": {"path": "/farmer/farm?tab=expected", "tab": "expected", "roles": ("farmer",), "ta": "எதிர்பார்க்கும் அறுவடை", "en": "Expected Harvest"},
    "harvest_records": {"path": "/farmer/farm?tab=harvests", "tab": "harvests", "roles": ("farmer",), "ta": "அறுவடை பதிவுகள்", "en": "Harvest Records"},
    "market": {"path": "/farmer/market", "roles": ("farmer",), "ta": "சந்தை (Buy & Sell)", "en": "Market Connect"},
    "available_crops": {"path": "/farmer/market?tab=available", "tab": "available", "roles": ("farmer",), "ta": "கிடைக்கும் பயிர்கள்", "en": "Crops Available"},
    "buyer_requirements": {"path": "/farmer/market?tab=requirements", "tab": "requirements", "roles": ("farmer",), "ta": "வாங்குபவர் தேவைகள்", "en": "Buyer Requirements"},
    "prebookings": {"path": "/farmer/market?tab=preorders", "tab": "preorders", "roles": ("farmer",), "ta": "முன்பதிவுகள்", "en": "Pre-Bookings"},
    "orders": {"path": "/farmer/orders", "roles": ("farmer",), "ta": "ஆர்டர்கள்", "en": "Orders"},
    "payments": {"path": "/farmer/payments", "roles": ("farmer",), "ta": "பணம் & கட்டணம்", "en": "Payments"},
    "support": {"path": "/farmer/support", "roles": ("farmer",), "ta": "உதவி & தொடர்பு", "en": "Support"},
    "memory": {"path": "/farmer/memory", "roles": ("farmer",), "ta": "பண்ணை நினைவகம்", "en": "Farm Memory"},
    "profile": {"path": "/farmer/profile", "roles": ("farmer",), "ta": "சுயவிவரம்", "en": "Profile"},
    "voice": {"path": "/farmer/voice", "roles": ("farmer",), "ta": "விவசாயி குரல்", "en": "Vivasayi Kural"},
    "ivr_simulator": {"path": "/farmer/ivr-simulator", "roles": ("farmer",), "ta": "பட்டன் போன் IVR", "en": "Button Phone IVR"},
    "fpo_overview": {"path": "/fpo/overview", "roles": ("fpo_staff", "expert", "admin"), "ta": "FPO மேற்பார்வை", "en": "FPO Overview"},
    "fpo_farmers": {"path": "/fpo/farmers", "roles": ("fpo_staff", "expert", "admin"), "ta": "விவசாயிகள்", "en": "FPO Farmers"},
    "fpo_cases": {"path": "/fpo/cases", "roles": ("fpo_staff", "expert", "admin"), "ta": "உதவி வழக்குகள்", "en": "FPO Cases"},
    "fpo_communications": {"path": "/fpo/communications", "roles": ("fpo_staff", "expert", "admin"), "ta": "பல்தட தொடர்பு மையம்", "en": "FPO Communications"},
    "fpo_orders": {"path": "/fpo/orders", "roles": ("fpo_staff", "expert", "admin"), "ta": "FPO ஆர்டர்கள்", "en": "FPO Orders"},
    "fpo_payments": {"path": "/fpo/payments", "roles": ("fpo_staff", "expert", "admin"), "ta": "FPO பணம்", "en": "FPO Payments"},
    "fpo_settings": {"path": "/fpo/settings", "roles": ("fpo_staff", "expert", "admin"), "ta": "அமைப்புகள்", "en": "Settings"},
    "buyer_portal": {"path": "/buyer/portal", "roles": ("buyer",), "ta": "வாங்குபவர் தளம்", "en": "Buyer Portal"},
    "transporter_portal": {"path": "/transporter/jobs", "roles": ("transporter",), "ta": "போக்குவரத்து தளம்", "en": "Transporter Portal"},
}


def check_tool_permission(tool_name: str, user_role: str) -> ToolSpec:
    spec = TOOL_REGISTRY.get(tool_name)
    if not spec:
        raise PermissionError(f"Tool '{tool_name}' is not in the allowlist.")
    if user_role not in spec.allowed_roles:
        raise PermissionError(f"Role '{user_role}' is not authorized to invoke '{tool_name}'.")
    return spec


def get_public_tool_catalog(user_role: str) -> List[Dict]:
    return [
        {
            "name": spec.name,
            "category": spec.category,
            "requires_confirmation": spec.requires_confirmation,
            "description": spec.description,
        }
        for spec in TOOL_REGISTRY.values()
        if user_role in spec.allowed_roles
    ]
