"""
TrueVow VERIFY Service - Public Verification Endpoints
Public endpoints for certificate verification (no authentication required)

SECURITY: These endpoints serve static files from CDN/public storage.
NO database queries are performed for public verification (security best practice).
"""

import logging
from fastapi import APIRouter, HTTPException, status
from starlette.responses import RedirectResponse
from pathlib import Path
from typing import Optional

from app.config import settings
from app.services.storage import PublicStorageService

logger = logging.getLogger(__name__)

router = APIRouter()
storage_service = PublicStorageService()


# ============================================================================
# Public Verification Endpoints (No Auth Required)
# ============================================================================

@router.get(
    "/{certificate_ref}",
    summary="Public certificate verification",
    description="""
    Public endpoint for certificate verification information.
    
    **No Authentication Required** - Anyone can access this endpoint.
    
    **SECURITY:** This endpoint does NOT query databases. It provides links
    to download certificate files from CDN/public storage for independent verification.
    
    **Returns:**
    - Download links for .ots proof file and certificate JSON
    - Instructions for independent verification
    - Verification happens against Bitcoin blockchain (NOT TrueVow servers)
    
    **Usage:**
    ```bash
    # Get verification info
    curl https://verify.truevow.law/api/v1/public/TV-2026-001234
    
    # Download files
    curl https://verify.truevow.law/certs/TV-2026-001234.ots -o proof.ots
    curl https://verify.truevow.law/certs/TV-2026-001234.json -o cert.json
    
    # Verify independently (NO TrueVow servers involved)
    ots verify proof.ots -f cert.json
    ```
    """
)
async def verify_certificate_public(certificate_ref: str):
    """
    Public certificate verification endpoint.
    
    Returns download links and verification instructions.
    NO database query - files are served from CDN/public storage.
    """
    try:
        # Get public URLs for certificate files
        ots_url = storage_service.get_ots_url(certificate_ref)
        certificate_url = storage_service.get_certificate_url(certificate_ref)
        
        return {
            "certificate_ref": certificate_ref,
            "download_ots": ots_url,
            "download_certificate": certificate_url,
            "verification_instructions": {
                "step_1": f"Download .ots proof file: {ots_url}",
                "step_2": f"Download certificate data: {certificate_url}",
                "step_3": "Install OpenTimestamps CLI: pip install opentimestamps",
                "step_4": f"Verify independently: ots verify {certificate_ref}.ots -f {certificate_ref}.json",
                "note": "Verification happens on your machine using OpenTimestamps CLI, which connects to OpenTimestamps servers and Bitcoin blockchain. No TrueVow servers are involved in verification.",
                "open_timestamps_servers": [
                    "https://a.pool.opentimestamps.org",
                    "https://b.pool.opentimestamps.org"
                ],
                "verification_explanation": "The OpenTimestamps CLI will connect to OpenTimestamps servers to verify the .ots proof file, then connect to Bitcoin blockchain to confirm the hash is anchored in a Bitcoin block. This verification is completely independent of TrueVow servers."
            },
            "verification_url": f"{settings.public_verification_base_url}/{certificate_ref}"
        }
        
    except Exception as e:
        logger.error(f"Error in public verification endpoint: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get verification information: {str(e)}"
        )


@router.get(
    "/{certificate_ref}/download.ots",
    summary="Redirect to .ots proof file",
    description="""
    Redirects to CDN/public storage for .ots proof file download.
    
    **No Authentication Required** - Anyone can download proof files.
    
    **SECURITY:** This endpoint redirects to CDN (no database query).
    The actual file is served from CDN/public storage.
    
    **Usage:**
    ```bash
    # Follow redirect to download .ots file
    curl -L https://verify.truevow.law/api/v1/public/TV-2026-001234/download.ots -o proof.ots
    
    # Or access CDN directly
    curl https://verify.truevow.law/certs/TV-2026-001234.ots -o proof.ots
    ```
    """
)
async def download_ots_proof(certificate_ref: str):
    """
    Redirect to .ots proof file on CDN.
    
    NO database query - redirects to CDN/public storage.
    """
    try:
        ots_url = storage_service.get_ots_url(certificate_ref)
        
        # Redirect to CDN URL
        return RedirectResponse(url=ots_url, status_code=302)
        
    except Exception as e:
        logger.error(f"Error redirecting to .ots file: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get .ots file URL: {str(e)}"
        )


@router.get(
    "/{certificate_ref}/download.json",
    summary="Redirect to certificate JSON file",
    description="""
    Redirects to CDN/public storage for certificate JSON file download.
    
    **No Authentication Required** - Anyone can download certificate data.
    
    **SECURITY:** This endpoint redirects to CDN (no database query).
    """
)
async def download_certificate_json(certificate_ref: str):
    """
    Redirect to certificate JSON file on CDN.
    
    NO database query - redirects to CDN/public storage.
    """
    try:
        certificate_url = storage_service.get_certificate_url(certificate_ref)
        
        # Redirect to CDN URL
        return RedirectResponse(url=certificate_url, status_code=302)
        
    except Exception as e:
        logger.error(f"Error redirecting to certificate JSON: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get certificate JSON URL: {str(e)}"
        )
