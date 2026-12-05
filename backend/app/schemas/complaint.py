from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

ComplaintCategory = Literal[
    "expired_product",
    "suspected_adulteration",
    "contaminated_packaged_food",
    "poor_hygiene",
    "food_delivery_issue",
    "mislabeling_or_missing_fssai",
    "other_food_safety_issue",
]


class ExtractedComplaintDetails(BaseModel):
    """Structured fields extracted from a consumer's complaint description."""

    product_name: Optional[str] = None
    brand_or_manufacturer: Optional[str] = None
    purchase_date: Optional[str] = None
    location: Optional[str] = None
    nature_of_issue: Optional[str] = None
    incident_description: str
    batch_or_fssai_number: Optional[str] = None
    vendor_or_platform: Optional[str] = None


class FSSAIPortalGuidance(BaseModel):
    """Official submission instructions (no fake submission claim)."""

    submitted_to_fssai: bool = False
    notice: str = (
        "IMPORTANT: NIRVIKAR only helps prepare your complaint draft. "
        "This complaint has NOT been submitted to FSSAI. Please review all details "
        "carefully and submit it yourself via the official FSSAI Food Safety Connect portal."
    )
    official_portal_url: str = "https://foscos.fssai.gov.in"
    consumer_grievance_portal: str = "https://foscos.fssai.gov.in/consumergrievance/"
    helpline_number: str = "1800-11-2100"
    mobile_app: str = "Food Safety Connect (Android / iOS)"
    steps: List[str] = Field(
        default_factory=lambda: [
            "Review the generated complaint draft and verify product name, brand, batch number, purchase date, and location.",
            "Keep clear photos of the product front/back label, expiry date, FSSAI license number, defect/contamination, and purchase bill ready.",
            "Open the official FSSAI FoSCoS Consumer Grievance portal (https://foscos.fssai.gov.in/consumergrievance/) or the 'Food Safety Connect' mobile app.",
            "Select the appropriate complaint category, paste/enter the reviewed complaint details, upload your supporting photos/bill, and submit.",
            "Save the official FSSAI complaint reference number for tracking.",
        ]
    )


class ComplaintAnalyzeRequest(BaseModel):
    """Request schema for POST /api/complaints/analyze."""

    description: str = Field(..., min_length=10, max_length=5000)
    preferred_language: str = Field(default="en-IN")
    purchase_date: Optional[str] = None
    location: Optional[str] = None
    product_name: Optional[str] = None
    brand_or_manufacturer: Optional[str] = None


class ComplaintAnalyzeResponse(BaseModel):
    """Response schema for POST /api/complaints/analyze."""

    complaint_id: Optional[str] = None
    persisted: bool = False
    category: ComplaintCategory
    category_display: str
    extracted_details: ExtractedComplaintDetails
    missing_fields: List[str] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
    language_used: str
    fssai_portal_guidance: FSSAIPortalGuidance = Field(default_factory=FSSAIPortalGuidance)
    mock_mode: bool = False


class ComplaintDraftRequest(BaseModel):
    """Request schema for POST /api/complaints/draft."""

    complaint_id: Optional[str] = None
    description: str = Field(..., min_length=10, max_length=5000)
    category: Optional[ComplaintCategory] = None
    product_name: Optional[str] = None
    brand_or_manufacturer: Optional[str] = None
    purchase_date: Optional[str] = None
    location: Optional[str] = None
    nature_of_issue: Optional[str] = None
    batch_or_fssai_number: Optional[str] = None
    vendor_or_platform: Optional[str] = None
    additional_details: Optional[str] = None
    preferred_language: str = Field(default="en-IN")


class ComplaintDraftResponse(BaseModel):
    """Response schema for POST /api/complaints/draft."""

    complaint_id: Optional[str] = None
    persisted: bool = False
    status: str = "draft_ready_for_user_review"
    category: ComplaintCategory
    category_display: str
    extracted_details: ExtractedComplaintDetails
    subject_line: str
    complaint_draft: str
    missing_fields: List[str] = Field(default_factory=list)
    user_review_checklist: List[str] = Field(default_factory=list)
    fssai_portal_guidance: FSSAIPortalGuidance = Field(default_factory=FSSAIPortalGuidance)
    language_used: str
    mock_mode: bool = False


class UploadedEvidenceFile(BaseModel):
    """Metadata for a single uploaded evidence image or bill."""

    file_id: str
    original_filename: str
    stored_filename: str
    content_type: str
    size_bytes: int
    relative_path: str


class ComplaintUploadResponse(BaseModel):
    """Response schema for POST /api/complaints/upload."""

    complaint_id: Optional[str] = None
    uploaded_count: int
    files: List[UploadedEvidenceFile]
    attached_to_complaint_record: bool = False
    note: str


class ComplaintSessionCreateRequest(BaseModel):
    description: str = Field(..., min_length=10, max_length=5000)
    preferred_language: str = Field(default="en-IN")


class ComplaintMessageRequest(BaseModel):
    content: Optional[str] = Field(default=None, max_length=3000)
    skip_current: bool = False


class ComplaintSessionResponse(BaseModel):
    complaint_id: str
    status: str
    category: ComplaintCategory
    category_display: str
    extracted_details: Dict[str, Any]
    messages: List[Dict[str, Any]]
    current_field: Optional[str] = None
    current_question: Optional[str] = None
    can_skip_current: bool = False
    progress: float = 0
    evidence_files: List[Dict[str, Any]] = Field(default_factory=list)
    complaint_draft: Optional[str] = None


class ComplaintEvidenceResponse(BaseModel):
    complaint_id: str
    files: List[Dict[str, Any]]
    note: str


class ComplaintEvidenceConfirmation(BaseModel):
    confirmed: bool


class ComplaintApprovalRequest(BaseModel):
    complaint_draft: str = Field(..., min_length=20, max_length=12000)
