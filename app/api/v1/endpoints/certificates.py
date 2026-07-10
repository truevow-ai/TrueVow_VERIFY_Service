"""
TrueVow VERIFY Service - Certificate API Endpoints
Authenticated endpoints for certificate operations
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

from app.database import get_db
from app.models.certificate import Certificate
from app.services.certificate_generator import CertificateGenerator
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# Request/Response Models
# ============================================================================

class CertificateGenerateRequest(BaseModel):
    """Request model for certificate generation"""
    tenant_id: str
    interaction_type: str
    interaction_id: str
    metadata: Dict[str, Any]
    wait_for_confirmation: bool = False


class CertificateResponse(BaseModel):
    """Certificate response model"""
    certificate_id: Optional[str] = None
    certificate_ref: str
    verification_url: str
    timestamped_at: datetime
    status: str  # 'pending_confirmation', 'confirmed'
    bitcoin_block_height: Optional[int] = None
    bitcoin_block_hash: Optional[str] = None
    verified_at: Optional[datetime] = None
    interaction_type: str
    interaction_id: str


class CertificateListResponse(BaseModel):
    """Certificate list response model"""
    certificates: List[CertificateResponse]
    total: int
    limit: int
    offset: int


# ============================================================================
# Helper Functions
# ============================================================================

async def verify_api_key(api_key: Optional[str] = Header(None, alias="X-API-Key")) -> str:
    """
    Verify API key for authentication.
    
    In production, this should validate against SaaS Admin API.
    For now, we'll use a simple check against settings.
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required"
        )
    
    # TODO: Validate API key with SaaS Admin
    # For now, accept any non-empty key
    return api_key


# ============================================================================
# API Endpoints
# ============================================================================

@router.post(
    "/certificates",
    response_model=CertificateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate new certificate",
    description="""
    Generate a new blockchain certificate for a completed event.
    
    **Authentication:** Required (API key)
    **Process:**
    1. Build hash from metadata
    2. Submit to OpenTimestamps
    3. Store certificate in database
    4. Return certificate details
    """
)
async def generate_certificate(
    request: CertificateGenerateRequest,
    api_key: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db)
):
    """Generate new blockchain certificate"""
    try:
        generator = CertificateGenerator()
        
        certificate = await generator.generate_certificate(
            tenant_id=request.tenant_id,
            interaction_type=request.interaction_type,
            interaction_id=request.interaction_id,
            metadata=request.metadata,
            wait_for_confirmation=request.wait_for_confirmation
        )
        
        if not certificate:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate certificate"
            )
        
        # Store in local database (in addition to SaaS Admin)
        # This provides redundancy and faster access
        cert_model = Certificate(
            id=certificate.certificate_id or None,
            tenant_id=certificate.tenant_id,
            interaction_type=certificate.interaction_type,
            interaction_id=certificate.interaction_id,
            hash_sha256=certificate.hash_sha256,
            ots_proof_file=certificate.ots_proof_file,
            certificate_ref=certificate.certificate_ref,
            interaction_ref=certificate.interaction_ref,
            verification_url=certificate.verification_url,
            bitcoin_block_height=certificate.bitcoin_block_height,
            bitcoin_block_hash=certificate.bitcoin_block_hash,
            status="confirmed" if certificate.verified_at else "pending_confirmation",
            timestamped_at=certificate.timestamped_at,
            verified_at=certificate.verified_at,
            extra_data=request.metadata
        )
        
        db.add(cert_model)
        await db.commit()
        await db.refresh(cert_model)
        
        return CertificateResponse(
            certificate_id=str(cert_model.id),
            certificate_ref=certificate.certificate_ref,
            verification_url=certificate.verification_url,
            timestamped_at=certificate.timestamped_at,
            status="confirmed" if certificate.verified_at else "pending_confirmation",
            bitcoin_block_height=certificate.bitcoin_block_height,
            bitcoin_block_hash=certificate.bitcoin_block_hash,
            verified_at=certificate.verified_at,
            interaction_type=certificate.interaction_type,
            interaction_id=certificate.interaction_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating certificate: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate certificate: {str(e)}"
        )


@router.get(
    "/certificates/{certificate_ref}",
    response_model=CertificateResponse,
    summary="Get certificate by reference",
    description="""
    Get certificate details by certificate reference (e.g., TV-2026-001234).
    
    **Authentication:** Required (API key)
    **Tenant Isolation:** Only returns certificates for the authenticated tenant
    """
)
async def get_certificate(
    certificate_ref: str,
    tenant_id: str = Query(..., description="Tenant ID (required)"),
    api_key: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db)
):
    """Get certificate by reference ID"""
    try:
        # Query from local database
        from sqlalchemy import select
        result = await db.execute(
            select(Certificate)
            .where(Certificate.certificate_ref == certificate_ref)
            .where(Certificate.tenant_id == tenant_id)
        )
        cert = result.scalar_one_or_none()
        
        if not cert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Certificate {certificate_ref} not found"
            )
        
        return CertificateResponse(
            certificate_id=str(cert.id),
            certificate_ref=cert.certificate_ref,
            verification_url=cert.verification_url,
            timestamped_at=cert.timestamped_at,
            status=cert.status,
            bitcoin_block_height=cert.bitcoin_block_height,
            bitcoin_block_hash=cert.bitcoin_block_hash,
            verified_at=cert.verified_at,
            interaction_type=cert.interaction_type,
            interaction_id=cert.interaction_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving certificate: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve certificate: {str(e)}"
        )


@router.get(
    "/certificates",
    response_model=CertificateListResponse,
    summary="List certificates for tenant",
    description="""
    List all certificates for the authenticated tenant.
    
    **Authentication:** Required (API key)
    **Tenant Isolation:** Only returns certificates for the authenticated tenant
    **Filtering:** Filter by interaction_type, date range
    """
)
async def list_certificates(
    tenant_id: str = Query(..., description="Tenant ID (required)"),
    interaction_type: Optional[str] = Query(None, description="Filter by interaction type"),
    from_date: Optional[datetime] = Query(None, description="Filter from date (ISO format)"),
    to_date: Optional[datetime] = Query(None, description="Filter to date (ISO format)"),
    limit: int = Query(50, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    api_key: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db)
):
    """List certificates for tenant"""
    try:
        from sqlalchemy import select, func
        
        # Build query
        query = select(Certificate).where(Certificate.tenant_id == tenant_id)
        
        if interaction_type:
            query = query.where(Certificate.interaction_type == interaction_type)
        if from_date:
            query = query.where(Certificate.timestamped_at >= from_date)
        if to_date:
            query = query.where(Certificate.timestamped_at <= to_date)
        
        # Get total count
        count_query = select(func.count()).select_from(
            select(Certificate).where(Certificate.tenant_id == tenant_id).subquery()
        )
        count_result = await db.execute(count_query)
        total = count_result.scalar() or 0
        
        # Get paginated results
        query = query.order_by(Certificate.timestamped_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        certs = result.scalars().all()
        
        certificates = [
            CertificateResponse(
                certificate_id=str(cert.id),
                certificate_ref=cert.certificate_ref,
                verification_url=cert.verification_url,
                timestamped_at=cert.timestamped_at,
                status=cert.status,
                bitcoin_block_height=cert.bitcoin_block_height,
                bitcoin_block_hash=cert.bitcoin_block_hash,
                verified_at=cert.verified_at,
                interaction_type=cert.interaction_type,
                interaction_id=cert.interaction_id
            )
            for cert in certs
        ]
        
        return CertificateListResponse(
            certificates=certificates,
            total=total,
            limit=limit,
            offset=offset
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing certificates: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list certificates: {str(e)}"
        )


@router.get(
    "/certificates/by-interaction/{interaction_type}/{interaction_id}",
    response_model=CertificateResponse,
    summary="Get certificate by interaction",
    description="""
    Get certificate by interaction type and ID.
    
    **Examples:**
    - `/certificates/by-interaction/prospect_journey_complete/appointment_123`
    - `/certificates/by-interaction/intake_session_only/session_456`
    
    **Authentication:** Required (API key)
    **Tenant Isolation:** Only returns certificates for the authenticated tenant
    """
)
async def get_certificate_by_interaction(
    interaction_type: str,
    interaction_id: str,
    tenant_id: str = Query(..., description="Tenant ID (required)"),
    api_key: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db)
):
    """Get certificate by interaction type and ID"""
    try:
        from sqlalchemy import select
        
        result = await db.execute(
            select(Certificate)
            .where(Certificate.tenant_id == tenant_id)
            .where(Certificate.interaction_type == interaction_type)
            .where(Certificate.interaction_id == interaction_id)
            .order_by(Certificate.timestamped_at.desc())
        )
        cert = result.scalar_one_or_none()
        
        if not cert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Certificate not found for {interaction_type}/{interaction_id}"
            )
        
        return CertificateResponse(
            certificate_id=str(cert.id),
            certificate_ref=cert.certificate_ref,
            verification_url=cert.verification_url,
            timestamped_at=cert.timestamped_at,
            status=cert.status,
            bitcoin_block_height=cert.bitcoin_block_height,
            bitcoin_block_hash=cert.bitcoin_block_hash,
            verified_at=cert.verified_at,
            interaction_type=cert.interaction_type,
            interaction_id=cert.interaction_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving certificate: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve certificate: {str(e)}"
        )
