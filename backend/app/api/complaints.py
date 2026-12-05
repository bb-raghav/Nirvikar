import logging
import os
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.models.complaint import Complaint
from app.schemas.complaint import (
    ComplaintAnalyzeRequest,
    ComplaintAnalyzeResponse,
    ComplaintDraftRequest,
    ComplaintDraftResponse,
    ComplaintApprovalRequest,
    ComplaintEvidenceConfirmation,
    ComplaintEvidenceResponse,
    ComplaintMessageRequest,
    ComplaintSessionCreateRequest,
    ComplaintSessionResponse,
    ComplaintUploadResponse,
    FSSAIPortalGuidance,
    UploadedEvidenceFile,
)
from app.services.complaint_service import CATEGORY_DISPLAY_MAP, ComplaintService
from app.services.gemini_service import AIServiceConfigError, AIServiceError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/complaints", tags=["FSSAI Complaint Assistance"])

_ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
_MIME_BY_EXTENSION = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".pdf": "application/pdf"}
_MAGIC = {
    ".jpg": lambda data: data.startswith(b"\xff\xd8\xff"),
    ".jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
    ".png": lambda data: data.startswith(b"\x89PNG\r\n\x1a\n"),
    ".webp": lambda data: len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP",
    ".pdf": lambda data: data.startswith(b"%PDF-"),
}
_OPTIONAL_FIELDS = {"brand_or_manufacturer", "purchase_date", "location", "batch_or_fssai_number", "vendor_or_platform"}
_CONFIRMABLE_FIELDS = {"product_name", "brand_or_manufacturer", "purchase_date", "batch_or_fssai_number", "vendor_or_platform", "visible_issue"}


def _language_base(code: str) -> str:
    return code.split("-")[0].lower()


_QUESTIONS = {
    "product_name": {"en": "What food or product was involved?", "hi": "कौन सा खाद्य पदार्थ या उत्पाद था?", "kn": "ಯಾವ ಆಹಾರ ಅಥವಾ ಉತ್ಪನ್ನ ಇದರಲ್ಲಿ ಸೇರಿತ್ತು?"},
    "brand_or_manufacturer": {"en": "What brand or manufacturer is shown on it? You can skip this.", "hi": "इस पर कौन सा ब्रांड या निर्माता लिखा है? चाहें तो छोड़ सकते हैं।", "kn": "ಇದರಲ್ಲಿ ಯಾವ ಬ್ರ್ಯಾಂಡ್ ಅಥವಾ ತಯಾರಕರ ಹೆಸರು ಇದೆ? ಬೇಕಾದರೆ ಬಿಟ್ಟುಬಿಡಿ."},
    "purchase_date": {"en": "When did you buy or receive it? You can skip this.", "hi": "आपने इसे कब खरीदा या प्राप्त किया? चाहें तो छोड़ सकते हैं।", "kn": "ಇದನ್ನು ಯಾವಾಗ ಖರೀದಿಸಿದರು ಅಥವಾ ಪಡೆದಿರಿ? ಬೇಕಾದರೆ ಬಿಟ್ಟುಬಿಡಿ."},
    "location": {"en": "Where did this happen? Share the shop or area and city if known. You can skip this.", "hi": "यह कहाँ हुआ? पता हो तो दुकान या इलाका और शहर बताएं। चाहें तो छोड़ सकते हैं।", "kn": "ಇದು ಎಲ್ಲಿ ಸಂಭವಿಸಿತು? ತಿಳಿದಿದ್ದರೆ ಅಂಗಡಿ ಅಥವಾ ಪ್ರದೇಶ ಮತ್ತು ನಗರವನ್ನು ತಿಳಿಸಿ. ಬೇಕಾದರೆ ಬಿಟ್ಟುಬಿಡಿ."},
    "batch_or_fssai_number": {"en": "Can you read the batch, expiry, or FSSAI number from the package? You can skip this.", "hi": "क्या पैकेट पर बैच, समाप्ति या FSSAI नंबर पढ़ सकते हैं? चाहें तो छोड़ सकते हैं।", "kn": "ಪ್ಯಾಕೆಟ್‌ನಲ್ಲಿರುವ ಬ್ಯಾಚ್, ಅವಧಿ ಅಥವಾ FSSAI ಸಂಖ್ಯೆಯನ್ನು ಓದಬಹುದೇ? ಬೇಕಾದರೆ ಬಿಟ್ಟುಬಿಡಿ."},
    "vendor_or_platform": {"en": "Which shop, restaurant, or delivery service was involved? You can skip this.", "hi": "कौन सी दुकान, रेस्टोरेंट या डिलीवरी सेवा थी? चाहें तो छोड़ सकते हैं।", "kn": "ಯಾವ ಅಂಗಡಿ, ರೆಸ್ಟೋರೆಂಟ್ ಅಥವಾ ವಿತರಣಾ ಸೇವೆ ಇದರಲ್ಲಿ ಸೇರಿತ್ತು? ಬೇಕಾದರೆ ಬಿಟ್ಟುಬಿಡಿ."},
}


def _wizard_state(record: Complaint) -> dict:
    details = dict(record.extracted_details or {})
    return dict(details.get("wizard") or {})


def _next_question(category: str, details: dict, skipped: list[str], language: str):
    fields = ["product_name", "brand_or_manufacturer", "purchase_date", "location"]
    if category not in {"poor_hygiene"}:
        fields.append("batch_or_fssai_number")
    fields.append("vendor_or_platform")
    base = _language_base(language)
    for field in fields:
        if not details.get(field) and field not in skipped:
            return field, _QUESTIONS[field].get(base, _QUESTIONS[field]["en"])
    return None, None


def _session_response(record: Complaint) -> ComplaintSessionResponse:
    details = dict(record.extracted_details or {})
    wizard = dict(details.get("wizard") or {})
    clean_details = {key: value for key, value in details.items() if key not in {"wizard", "evidence_files"}}
    core_ready = bool(clean_details.get("nature_of_issue")) and (
        record.category == "poor_hygiene" or bool(clean_details.get("product_name"))
    )
    progress = 1 / 3
    if core_ready:
        progress = 2 / 3
    if record.status in {"draft_ready_for_user_review", "approved_for_manual_submission"}:
        progress = 1.0
    public_files = [
        {key: value for key, value in item.items() if key != "storage_path"}
        for item in details.get("evidence_files", [])
    ]
    return ComplaintSessionResponse(
        complaint_id=str(record.id), status=record.status, category=record.category,
        category_display=CATEGORY_DISPLAY_MAP.get(record.category, "Food Safety Issue"),
        extracted_details=clean_details, messages=record.messages or [],
        current_field=wizard.get("current_field"), current_question=wizard.get("current_question"),
        can_skip_current=(wizard.get("current_field") in _OPTIONAL_FIELDS or (record.category == "poor_hygiene" and wizard.get("current_field") == "product_name")),
        progress=progress, evidence_files=public_files, complaint_draft=record.complaint_draft,
    )


def _append_message(record: Complaint, role: str, content: str):
    messages = list(record.messages or [])
    messages.append({"role": role, "content": content, "created_at": datetime.now(timezone.utc).isoformat()})
    record.messages = messages


@router.post("/analyze", response_model=ComplaintAnalyzeResponse)
async def analyze_complaint(
    request: ComplaintAnalyzeRequest,
    db: Optional[AsyncSession] = Depends(get_db),
) -> ComplaintAnalyzeResponse:
    """
    Analyze a food safety incident description, classify category, extract structured details,
    identify missing fields, and generate follow-up questions.
    """
    service = ComplaintService()
    try:
        category, details, missing, questions, lang_code, mock_mode = (
            await service.analyze_complaint(request)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    complaint_id: Optional[str] = None
    persisted = False
    if db is not None:
        try:
            record = Complaint(
                category=category,
                product_name=details.product_name,
                description=details.incident_description,
                location=details.location,
                purchase_date=details.purchase_date,
                extracted_details=details.model_dump(),
                status="analyzed",
            )
            db.add(record)
            await db.commit()
            await db.refresh(record)
            complaint_id = str(record.id)
            persisted = True
        except Exception as exc:
            logger.warning("Could not persist analyzed complaint: %s", exc)
            await db.rollback()

    return ComplaintAnalyzeResponse(
        complaint_id=complaint_id,
        persisted=persisted,
        category=category,
        category_display=CATEGORY_DISPLAY_MAP[category],
        extracted_details=details,
        missing_fields=missing,
        follow_up_questions=questions,
        language_used=lang_code,
        fssai_portal_guidance=FSSAIPortalGuidance(),
        mock_mode=mock_mode,
    )


@router.post("/draft", response_model=ComplaintDraftResponse)
async def draft_complaint(
    request: ComplaintDraftRequest,
    db: Optional[AsyncSession] = Depends(get_db),
) -> ComplaintDraftResponse:
    """
    Generate a structured FSSAI complaint draft for user review.
    Does NOT submit to FSSAI; includes official Food Safety Connect submission guidance.
    """
    service = ComplaintService()
    try:
        category, details, subject, draft_text, missing, lang_code, mock_mode = (
            await service.generate_draft(request)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    complaint_id = request.complaint_id
    persisted = False

    if db is not None:
        try:
            record: Optional[Complaint] = None
            if complaint_id:
                try:
                    cid = uuid.UUID(complaint_id)
                    res = await db.execute(select(Complaint).where(Complaint.id == cid))
                    record = res.scalar_one_or_none()
                except ValueError:
                    record = None

            if record is not None:
                existing_extra = dict(record.extracted_details or {})
                merged_extra = {**existing_extra, **details.model_dump()}
                record.category = category
                record.product_name = details.product_name
                record.description = details.incident_description
                record.location = details.location
                record.purchase_date = details.purchase_date
                record.extracted_details = merged_extra
                record.complaint_draft = draft_text
                record.status = "draft_ready_for_user_review"
            else:
                record = Complaint(
                    category=category,
                    product_name=details.product_name,
                    description=details.incident_description,
                    location=details.location,
                    purchase_date=details.purchase_date,
                    extracted_details=details.model_dump(),
                    complaint_draft=draft_text,
                    status="draft_ready_for_user_review",
                )
                db.add(record)

            await db.commit()
            await db.refresh(record)
            complaint_id = str(record.id)
            persisted = True
        except Exception as exc:
            logger.warning("Could not persist complaint draft: %s", exc)
            await db.rollback()

    checklist = [
        "Verify product name, brand/manufacturer, and batch/lot number against the physical packaging.",
        "Confirm purchase date, shop/platform name, and full address/city.",
        "Attach clear photos of the defect/contamination, expiry date, FSSAI license number, and purchase receipt.",
        "Submit the reviewed draft directly on the official FSSAI portal (https://foscos.fssai.gov.in/consumergrievance/).",
    ]

    return ComplaintDraftResponse(
        complaint_id=complaint_id,
        persisted=persisted,
        status="draft_ready_for_user_review",
        category=category,
        category_display=CATEGORY_DISPLAY_MAP[category],
        extracted_details=details,
        subject_line=subject,
        complaint_draft=draft_text,
        missing_fields=missing,
        user_review_checklist=checklist,
        fssai_portal_guidance=FSSAIPortalGuidance(),
        language_used=lang_code,
        mock_mode=mock_mode,
    )


@router.post("/upload", response_model=ComplaintUploadResponse)
async def upload_complaint_evidence(
    files: List[UploadFile] = File(..., description="Supporting product images or purchase bills (JPG, PNG, WEBP, PDF)"),
    complaint_id: Optional[str] = Form(default=None),
    db: Optional[AsyncSession] = Depends(get_db),
) -> ComplaintUploadResponse:
    """Upload supporting photos or purchase bills to attach to a complaint draft."""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided for upload.")

    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    safe_folder = "general"
    parsed_uuid: Optional[uuid.UUID] = None
    if complaint_id and complaint_id.strip():
        try:
            parsed_uuid = uuid.UUID(complaint_id.strip())
            safe_folder = str(parsed_uuid)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="complaint_id must be a valid UUID.") from exc

    target_dir = settings.upload_path / "complaints" / safe_folder
    target_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(target_dir, 0o700)

    saved_files: List[UploadedEvidenceFile] = []

    for upload in files:
        orig_name = Path(upload.filename or "evidence").name
        ext = Path(orig_name).suffix.lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}' for '{orig_name}'. Allowed: {', '.join(sorted(_ALLOWED_EXTENSIONS))}",
            )

        content = await upload.read(max_bytes + 1)
        if not content:
            raise HTTPException(status_code=400, detail=f"Uploaded file '{orig_name}' is empty.")
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File '{orig_name}' exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB size limit.",
            )
        if not _MAGIC[ext](content):
            raise HTTPException(status_code=400, detail=f"Uploaded file '{orig_name}' does not match its file extension.")

        file_id = str(uuid.uuid4())
        stored_name = f"{file_id}{ext}"
        dest = target_dir / stored_name
        dest.write_bytes(content)
        os.chmod(dest, 0o600)

        saved_files.append(
            UploadedEvidenceFile(
                file_id=file_id,
                original_filename=orig_name,
                stored_filename=stored_name,
                content_type=_MIME_BY_EXTENSION[ext],
                size_bytes=len(content),
                relative_path=f"complaints/{safe_folder}/{stored_name}",
            )
        )

    attached = False
    if db is not None and parsed_uuid is not None:
        try:
            res = await db.execute(select(Complaint).where(Complaint.id == parsed_uuid))
            record = res.scalar_one_or_none()
            if record is not None:
                details = dict(record.extracted_details or {})
                existing_evidence = list(details.get("evidence_files") or [])
                existing_evidence.extend([f.model_dump() for f in saved_files])
                details["evidence_files"] = existing_evidence
                record.extracted_details = details
                await db.commit()
                attached = True
        except Exception as exc:
            logger.warning("Could not attach evidence metadata to complaint %s: %s", parsed_uuid, exc)
            await db.rollback()

    return ComplaintUploadResponse(
        complaint_id=str(parsed_uuid) if parsed_uuid else None,
        uploaded_count=len(saved_files),
        files=saved_files,
        attached_to_complaint_record=attached,
        note=(
            "Files stored for complaint preparation. Please upload these same photos/bills when "
            "submitting your complaint on the official FSSAI Food Safety Connect portal."
        ),
    )


@router.post("/sessions", response_model=ComplaintSessionResponse, status_code=201)
async def create_complaint_session(
    request: ComplaintSessionCreateRequest,
    db: Optional[AsyncSession] = Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Complaint sessions require the configured database.")
    service = ComplaintService()
    try:
        category, extracted, _, _, language, _ = await service.analyze_complaint(
            ComplaintAnalyzeRequest(description=request.description, preferred_language=request.preferred_language)
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    details = extracted.model_dump()
    field, question = _next_question(category, details, [], language)
    wizard = {"language": language, "skipped_fields": [], "current_field": field, "current_question": question}
    details["wizard"] = wizard
    record = Complaint(
        category=category, product_name=extracted.product_name,
        description=request.description.strip(), location=extracted.location,
        purchase_date=extracted.purchase_date, extracted_details=details,
        messages=[], status="collecting_details",
    )
    _append_message(record, "user", request.description.strip())
    intro = question or {
        "en": "I’ve organized the details you shared. You can prepare a draft now or add evidence first.",
        "hi": "आपकी दी हुई जानकारी व्यवस्थित कर दी है। अब मसौदा बनाएं या पहले सबूत जोड़ें।",
        "kn": "ನೀವು ನೀಡಿದ ವಿವರಗಳನ್ನು ಸಿದ್ಧಪಡಿಸಿದ್ದೇನೆ. ಈಗ ಕರಡು ರಚಿಸಿ ಅಥವಾ ಮೊದಲು ಸಾಕ್ಷ್ಯ ಸೇರಿಸಿ.",
    }.get(_language_base(language), "I’ve organized the details you shared. You can prepare a draft now or add evidence first.")
    _append_message(record, "assistant", intro)
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return _session_response(record)


@router.get("/sessions/{complaint_id}", response_model=ComplaintSessionResponse)
async def get_complaint_session(complaint_id: uuid.UUID, db: Optional[AsyncSession] = Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Complaint sessions require the configured database.")
    record = await db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Complaint session not found.")
    return _session_response(record)


@router.post("/sessions/{complaint_id}/messages", response_model=ComplaintSessionResponse)
async def add_complaint_message(
    complaint_id: uuid.UUID,
    request: ComplaintMessageRequest,
    db: Optional[AsyncSession] = Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Complaint sessions require the configured database.")
    record = await db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Complaint session not found.")
    if len(record.messages or []) >= 40:
        raise HTTPException(status_code=429, detail="This conversation reached its message limit. Start a new complaint to continue.")
    details = dict(record.extracted_details or {})
    wizard = dict(details.get("wizard") or {})
    current_field = wizard.get("current_field")
    record.status = "collecting_details"
    record.complaint_draft = None
    if request.skip_current:
        if not current_field or (current_field not in _OPTIONAL_FIELDS and not (record.category == "poor_hygiene" and current_field == "product_name")):
            raise HTTPException(status_code=422, detail="This detail is required; please answer the question.")
        skipped = list(wizard.get("skipped_fields") or [])
        if current_field not in skipped:
            skipped.append(current_field)
        wizard["skipped_fields"] = skipped
        _append_message(record, "user", "Skipped this optional detail.")
    else:
        content = (request.content or "").strip()
        if not content:
            raise HTTPException(status_code=422, detail="Enter a reply or skip this optional question.")
        _append_message(record, "user", content)
        if current_field:
            details[current_field] = content
        else:
            details["additional_details"] = "\n".join(filter(None, [details.get("additional_details"), content]))

        # Re-read the user turns so Gemini can extract any extra facts mentioned in the reply.
        user_turns = [turn["content"] for turn in (record.messages or []) if turn.get("role") == "user"]
        analysis_text = "\n".join(user_turns)
        try:
            _, parsed, _, _, _, _ = await ComplaintService().analyze_complaint(
                ComplaintAnalyzeRequest(
                    description=analysis_text,
                    preferred_language=wizard.get("language", "en-IN"),
                    product_name=details.get("product_name"),
                    brand_or_manufacturer=details.get("brand_or_manufacturer"),
                    purchase_date=details.get("purchase_date"),
                    location=details.get("location"),
                )
            )
            for key, value in parsed.model_dump().items():
                if value:
                    details[key] = value
        except (AIServiceConfigError, AIServiceError, ValueError) as exc:
            logger.info("Conversation extraction unavailable; retaining user-provided answer: %s", exc)

    wizard["current_field"] = None
    wizard["current_question"] = None
    skipped = list(wizard.get("skipped_fields") or [])
    field, question = _next_question(record.category, details, skipped, wizard.get("language", "en-IN"))
    wizard["current_field"] = field
    wizard["current_question"] = question
    details["wizard"] = wizard
    record.extracted_details = details
    if field:
        _append_message(record, "assistant", question)
    else:
        ready = {
            "en": "Thanks. You can add any missing optional details or evidence, then prepare the complaint draft for review.",
            "hi": "धन्यवाद। चाहें तो वैकल्पिक जानकारी या सबूत जोड़ें, फिर समीक्षा के लिए शिकायत का मसौदा बनाएं।",
            "kn": "ಧನ್ಯವಾದಗಳು. ಬಯಸಿದರೆ ಐಚ್ಛಿಕ ವಿವರಗಳು ಅಥವಾ ಸಾಕ್ಷ್ಯವನ್ನು ಸೇರಿಸಿ, ನಂತರ ಪರಿಶೀಲನೆಗಾಗಿ ದೂರಿನ ಕರಡು ರಚಿಸಿ.",
        }.get(_language_base(wizard.get("language", "en-IN")), "Thanks. You can add any missing optional details or evidence, then prepare the complaint draft for review.")
        _append_message(record, "assistant", ready)
    await db.commit()
    await db.refresh(record)
    return _session_response(record)


@router.post("/sessions/{complaint_id}/evidence", response_model=ComplaintEvidenceResponse)
async def upload_session_evidence(
    complaint_id: uuid.UUID,
    files: List[UploadFile] = File(...),
    db: Optional[AsyncSession] = Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Evidence storage requires the configured database.")
    record = await db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Complaint session not found.")
    if not files or len(files) > 5:
        raise HTTPException(status_code=400, detail="Upload between 1 and 5 evidence files at a time.")
    settings = get_settings()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    pending = []
    existing_evidence = list((record.extracted_details or {}).get("evidence_files") or [])
    if len(existing_evidence) + len(files) > 10:
        raise HTTPException(status_code=400, detail="A complaint can include up to 10 evidence files.")
    for upload in files:
        original = Path(upload.filename or "evidence").name[:255]
        ext = Path(original).suffix.lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported evidence type for '{original}'.")
        content = await upload.read(max_bytes + 1)
        if not content:
            raise HTTPException(status_code=400, detail=f"'{original}' is empty.")
        if len(content) > max_bytes:
            raise HTTPException(status_code=413, detail=f"'{original}' exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB limit.")
        if not _MAGIC[ext](content):
            raise HTTPException(status_code=400, detail=f"'{original}' does not match its file extension.")
        pending.append((original, ext, content))

    target_dir = settings.upload_path / "complaints" / str(complaint_id)
    target_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(target_dir, 0o700)
    details = dict(record.extracted_details or {})
    evidence = list(details.get("evidence_files") or [])
    saved_paths = []
    service = ComplaintService()
    for original, ext, content in pending:
        evidence_id = str(uuid.uuid4())
        stored_name = f"{evidence_id}{ext}"
        path = target_dir / stored_name
        path.write_bytes(content)
        os.chmod(path, 0o600)
        saved_paths.append(path)
        mime_type = _MIME_BY_EXTENSION[ext]
        try:
            candidates, _, mock_mode = await service.analyze_evidence(
                content, mime_type, dict(details.get("wizard") or {}).get("language", "en-IN")
            )
        except (AIServiceConfigError, AIServiceError) as exc:
            logger.info("Uploaded evidence retained without vision extraction: %s", exc)
            candidates = {"confidence": "unavailable", "confirmation_note": "Could not read this file; please check it manually."}
            mock_mode = False
        item = {
            "evidence_id": evidence_id, "original_filename": original,
            "mime_type": mime_type, "size_bytes": len(content),
            "storage_path": f"complaints/{complaint_id}/{stored_name}",
            "candidate_details": candidates, "confirmation_status": "pending",
            "mock_mode": mock_mode,
        }
        evidence.append(item)
        visible = [f"{key.replace('_', ' ')}: {value}" for key, value in candidates.items() if key in _CONFIRMABLE_FIELDS and value]
        message = {
            "en": "I checked the uploaded evidence. Please confirm any readable details before I add them.",
            "hi": "मैंने अपलोड किए गए सबूत को देखा है। पढ़े जा सकने वाले विवरण जोड़ने से पहले कृपया उनकी पुष्टि करें।",
            "kn": "ನೀವು ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಸಾಕ್ಷ್ಯವನ್ನು ಪರಿಶೀಲಿಸಿದ್ದೇನೆ. ಓದಬಹುದಾದ ವಿವರಗಳನ್ನು ಸೇರಿಸುವ ಮೊದಲು ದಯವಿಟ್ಟು ದೃಢೀಕರಿಸಿ.",
        }.get(_language_base(dict(details.get("wizard") or {}).get("language", "en-IN")), "I checked the uploaded evidence. Please confirm any readable details before I add them.")
        if visible:
            message += " " + "; ".join(visible)
        _append_message(record, "assistant", message)

    details["evidence_files"] = evidence
    record.extracted_details = details
    record.status = "collecting_details"
    record.complaint_draft = None
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        for path in saved_paths:
            path.unlink(missing_ok=True)
        raise
    public_files = [{key: value for key, value in item.items() if key != "storage_path"} for item in evidence[-len(pending):]]
    return ComplaintEvidenceResponse(
        complaint_id=str(complaint_id), files=public_files,
        note="Evidence is stored privately with this complaint. Gemini suggestions are unconfirmed until you approve them.",
    )


@router.post("/sessions/{complaint_id}/evidence/{evidence_id}/confirm", response_model=ComplaintSessionResponse)
async def confirm_session_evidence(
    complaint_id: uuid.UUID,
    evidence_id: uuid.UUID,
    request: ComplaintEvidenceConfirmation,
    db: Optional[AsyncSession] = Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Evidence confirmation requires the configured database.")
    record = await db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Complaint session not found.")
    details = dict(record.extracted_details or {})
    evidence = list(details.get("evidence_files") or [])
    item = next((entry for entry in evidence if entry.get("evidence_id") == str(evidence_id)), None)
    if item is None:
        raise HTTPException(status_code=404, detail="Evidence file not found.")
    if item.get("confirmation_status") != "pending":
        raise HTTPException(status_code=409, detail="This evidence suggestion has already been reviewed.")
    if request.confirmed:
        candidates = item.get("candidate_details") or {}
        for key in _CONFIRMABLE_FIELDS - {"visible_issue"}:
            if candidates.get(key):
                details[key] = candidates[key]
        if candidates.get("visible_issue"):
            details["additional_details"] = "\n".join(filter(None, [details.get("additional_details"), f"User-confirmed visible evidence note: {candidates['visible_issue']}"]))
        item["confirmation_status"] = "confirmed"
        base = _language_base(dict(details.get("wizard") or {}).get("language", "en-IN"))
        _append_message(record, "user", {"hi": "अपलोड किए गए सबूत के पढ़े जा सकने वाले विवरणों की पुष्टि की।", "kn": "ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಸಾಕ್ಷ್ಯದ ಓದಬಹುದಾದ ವಿವರಗಳನ್ನು ದೃಢೀಕರಿಸಿದೆ."}.get(base, "Confirmed the readable details from the uploaded evidence."))
        _append_message(record, "assistant", {"hi": "पुष्टि किए गए विवरण जोड़ दिए हैं। शिकायत के मसौदे में इन्हें जांचें।", "kn": "ದೃಢೀಕರಿಸಿದ ವಿವರಗಳನ್ನು ಸೇರಿಸಲಾಗಿದೆ. ದೂರಿನ ಕರಡಿನಲ್ಲಿ ಅವುಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."}.get(base, "Confirmed details have been added. Please check them in the complaint preview."))
    else:
        item["confirmation_status"] = "dismissed"
        base = _language_base(dict(details.get("wizard") or {}).get("language", "en-IN"))
        _append_message(record, "user", {"hi": "सबूत से मिले सुझाए गए विवरण हटाए।", "kn": "ಸಾಕ್ಷ್ಯದಿಂದ ಬಂದ ಸೂಚಿಸಿದ ವಿವರಗಳನ್ನು ತಿರಸ್ಕರಿಸಿದೆ."}.get(base, "Dismissed the suggested evidence details."))
    details["evidence_files"] = evidence
    record.extracted_details = details
    record.status = "collecting_details"
    record.complaint_draft = None
    await db.commit()
    await db.refresh(record)
    return _session_response(record)


@router.post("/sessions/{complaint_id}/draft", response_model=ComplaintDraftResponse)
async def generate_session_draft(complaint_id: uuid.UUID, db: Optional[AsyncSession] = Depends(get_db)):
    if db is None:
        raise HTTPException(status_code=503, detail="Complaint drafts require the configured database.")
    record = await db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Complaint session not found.")
    details = dict(record.extracted_details or {})
    if not details.get("nature_of_issue") or (record.category != "poor_hygiene" and not details.get("product_name")):
        raise HTTPException(status_code=422, detail="Add the food or product name and describe the issue before drafting.")
    wizard = dict(details.get("wizard") or {})
    request = ComplaintDraftRequest(
        complaint_id=str(record.id), description=record.description, category=record.category,
        product_name=details.get("product_name"), brand_or_manufacturer=details.get("brand_or_manufacturer"),
        purchase_date=details.get("purchase_date"), location=details.get("location"),
        nature_of_issue=details.get("nature_of_issue"), batch_or_fssai_number=details.get("batch_or_fssai_number"),
        vendor_or_platform=details.get("vendor_or_platform"), additional_details=details.get("additional_details"),
        preferred_language=wizard.get("language", "en-IN"),
    )
    try:
        category, extracted, subject, draft, missing, language, mock_mode = await ComplaintService().generate_draft(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AIServiceConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    record.category = category
    record.complaint_draft = draft
    record.status = "draft_ready_for_user_review"
    details.update(extracted.model_dump())
    details["wizard"] = wizard
    details["draft_subject_line"] = subject
    record.extracted_details = details
    await db.commit()
    return ComplaintDraftResponse(
        complaint_id=str(record.id), persisted=True, status=record.status, category=category,
        category_display=CATEGORY_DISPLAY_MAP[category], extracted_details=extracted,
        subject_line=subject, complaint_draft=draft, missing_fields=missing,
        user_review_checklist=["Check every detail and edit the draft.", "Attach your evidence when submitting on the official FSSAI portal."],
        language_used=language, mock_mode=mock_mode,
    )


@router.post("/sessions/{complaint_id}/approve")
async def approve_session_draft(
    complaint_id: uuid.UUID,
    request: ComplaintApprovalRequest,
    db: Optional[AsyncSession] = Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=503, detail="Complaint approval requires the configured database.")
    record = await db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Complaint session not found.")
    if record.status not in {"draft_ready_for_user_review", "approved_for_manual_submission"}:
        raise HTTPException(status_code=409, detail="Generate a complaint draft before approving it.")
    record.complaint_draft = request.complaint_draft.strip()
    record.status = "approved_for_manual_submission"
    _append_message(record, "user", "Reviewed and approved the complaint draft for manual submission.")
    await db.commit()
    return {
        "complaint_id": str(record.id), "status": record.status,
        "submitted_to_fssai": False,
        "notice": "Your draft is approved, but it has not been submitted. Submit it yourself through the official FSSAI portal.",
        "official_portal_url": "https://foscos.fssai.gov.in/consumergrievance/",
    }
