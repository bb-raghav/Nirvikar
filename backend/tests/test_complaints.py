import pytest


@pytest.mark.asyncio
async def test_analyze_and_draft_complaint_with_db_persistence(async_db_client):
    # 1. Analyze complaint
    analyze_res = await async_db_client.post(
        "/api/complaints/analyze",
        json={
            "description": "I bought an expired milk packet yesterday from Local Mart in Bengaluru.",
            "preferred_language": "en-IN",
        },
    )
    assert analyze_res.status_code == 200
    a_data = analyze_res.json()
    assert a_data["persisted"] is True
    assert a_data["complaint_id"] is not None
    assert a_data["category"] == "expired_product"
    assert a_data["fssai_portal_guidance"]["submitted_to_fssai"] is False

    complaint_id = a_data["complaint_id"]

    # 2. Upload supporting photo
    upload_res = await async_db_client.post(
        "/api/complaints/upload",
        files=[("files", ("expiry_photo.jpg", b"\xff\xd8\xff\xe0fakejpeg", "image/jpeg"))],
        data={"complaint_id": complaint_id},
    )
    assert upload_res.status_code == 200
    u_data = upload_res.json()
    assert u_data["uploaded_count"] == 1
    assert u_data["attached_to_complaint_record"] is True

    # 3. Generate final draft
    draft_res = await async_db_client.post(
        "/api/complaints/draft",
        json={
            "complaint_id": complaint_id,
            "description": "I bought an expired milk packet yesterday from Local Mart in Bengaluru.",
            "product_name": "Fresh Milk 500ml",
            "brand_or_manufacturer": "Sample Dairy",
            "purchase_date": "2026-12-04",
            "location": "Indiranagar, Bengaluru, Karnataka",
            "preferred_language": "en-IN",
        },
    )
    assert draft_res.status_code == 200
    d_data = draft_res.json()
    assert d_data["persisted"] is True
    assert d_data["complaint_id"] == complaint_id
    assert d_data["status"] == "draft_ready_for_user_review"
    assert d_data["fssai_portal_guidance"]["submitted_to_fssai"] is False
    assert "Fresh Milk 500ml" in d_data["complaint_draft"]


def test_upload_rejects_disallowed_extension(client):
    res = client.post(
        "/api/complaints/upload",
        files=[("files", ("malware.exe", b"MZ...", "application/octet-stream"))],
    )
    assert res.status_code == 400
    assert "Unsupported file type" in res.json()["detail"]


@pytest.mark.asyncio
async def test_conversational_session_draft_and_approval(async_db_client):
    created = await async_db_client.post(
        "/api/complaints/sessions",
        json={
            "description": "I found a metal piece in a packaged biscuit I bought yesterday.",
            "preferred_language": "en-IN",
        },
    )
    assert created.status_code == 201
    session = created.json()
    assert session["current_field"] == "product_name"
    assert len(session["messages"]) == 2

    skipped_required = await async_db_client.post(
        f"/api/complaints/sessions/{session['complaint_id']}/messages",
        json={"skip_current": True},
    )
    assert skipped_required.status_code == 422

    answered = await async_db_client.post(
        f"/api/complaints/sessions/{session['complaint_id']}/messages",
        json={"content": "Biscuit packet, brand Grain House"},
    )
    assert answered.status_code == 200
    assert answered.json()["extracted_details"]["product_name"] == "Biscuit packet, brand Grain House"
    assert answered.json()["can_skip_current"] is True

    drafted = await async_db_client.post(f"/api/complaints/sessions/{session['complaint_id']}/draft", json={})
    assert drafted.status_code == 200
    assert drafted.json()["complaint_id"] == session["complaint_id"]
    assert drafted.json()["fssai_portal_guidance"]["submitted_to_fssai"] is False

    approved = await async_db_client.post(
        f"/api/complaints/sessions/{session['complaint_id']}/approve",
        json={"complaint_draft": drafted.json()["complaint_draft"] + "\nReviewed."},
    )
    assert approved.status_code == 200
    assert approved.json()["submitted_to_fssai"] is False
    assert approved.json()["official_portal_url"] == "https://foscos.fssai.gov.in/consumergrievance/"


@pytest.mark.asyncio
async def test_session_evidence_is_private_and_uses_detected_mime(async_db_client):
    created = await async_db_client.post(
        "/api/complaints/sessions",
        json={"description": "The snack packet had a strong unusual smell.", "preferred_language": "kn-IN"},
    )
    complaint_id = created.json()["complaint_id"]
    response = await async_db_client.post(
        f"/api/complaints/sessions/{complaint_id}/evidence",
        files=[("files", ("package.png", b"\x89PNG\r\n\x1a\nnot-a-complete-image", "image/png"))],
    )
    assert response.status_code == 200
    file_info = response.json()["files"][0]
    assert file_info["mime_type"] == "image/png"
    assert "storage_path" not in file_info
    assert file_info["confirmation_status"] == "pending"

    mismatch = await async_db_client.post(
        f"/api/complaints/sessions/{complaint_id}/evidence",
        files=[("files", ("photo.jpg", b"%PDF-not-a-jpeg", "image/jpeg"))],
    )
    assert mismatch.status_code == 400
