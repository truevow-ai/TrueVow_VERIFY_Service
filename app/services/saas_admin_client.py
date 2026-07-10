"""
TrueVow Verify™ - SaaS Admin API Client
Sends certificate data to SaaS Admin Platform for storage and verification portal
"""

import logging
import httpx
import base64
from typing import Optional, Dict, Any
from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import settings

logger = logging.getLogger(__name__)


class SaaSAdminClient:
    """
    Client for sending blockchain certificates to SaaS Admin Platform.
    
    Certificates are sent via API to be stored in the centralized
    blockchain_certificates table for the verification portal.
    """
    
    def __init__(self, api_base_url: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize SaaS Admin API client.
        
        Args:
            api_base_url: SaaS Admin API base URL (defaults to settings)
            api_key: API key for authentication (defaults to settings)
        """
        self.api_base_url = api_base_url or settings.saas_admin_api_url
        self.api_key = api_key or settings.saas_admin_api_key
        
        if not self.api_key:
            logger.warning("SaaS Admin API key not configured - certificate submission will fail")
        
        # Build headers with both Bearer token and custom header for compatibility
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
            headers["X-TrueVow-API-Key"] = self.api_key
        
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers=headers
        )
        
        logger.info(f"SaaSAdminClient initialized with base URL: {self.api_base_url}")
    
    async def send_certificate(
        self,
        tenant_id: str,
        interaction_type: str,
        interaction_id: str,
        hash_sha256: str,
        ots_proof_file: bytes,
        bitcoin_block_height: Optional[int] = None,
        bitcoin_block_hash: Optional[str] = None,
        timestamped_at: Optional[datetime] = None,
        certificate_ref: Optional[str] = None,
        interaction_ref: Optional[str] = None,
        verification_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Send certificate data to SaaS Admin Platform.
        
        Args:
            tenant_id: Tenant identifier
            interaction_type: Type of interaction ('intake_session', 'lead_qualified', etc.)
            interaction_id: Interaction identifier (session_id, lead_id, etc.)
            hash_sha256: SHA-256 hash hex string
            ots_proof_file: .ots proof file bytes
            bitcoin_block_height: Bitcoin block height (if confirmed)
            bitcoin_block_hash: Bitcoin block hash (if confirmed)
            timestamped_at: When hash was timestamped
            metadata: Additional metadata (JSONB)
            
        Returns:
            Certificate ID from SaaS Admin (UUID string), or None if failed
            
        Raises:
            ValueError: If required parameters are missing
            ConnectionError: If unable to connect to SaaS Admin API
        """
        if not self.api_key:
            logger.error("Cannot send certificate: API key not configured")
            return None
        
        if not hash_sha256 or len(hash_sha256) != 64:
            raise ValueError(f"Invalid hash format: expected 64 hex characters")
        
        try:
            # Encode .ots proof file as base64 for JSON transmission
            ots_proof_b64 = base64.b64encode(ots_proof_file).decode('utf-8')
            
            # Prepare request payload
            payload = {
                "tenant_id": tenant_id,
                "interaction_type": interaction_type,
                "interaction_id": interaction_id,
                "hash_sha256": hash_sha256,
                "ots_proof_file": ots_proof_b64,
                "timestamped_at": (timestamped_at or datetime.now(ZoneInfo("UTC"))).isoformat(),
                "metadata": metadata or {},
            }
            
            # Add human-readable references
            if certificate_ref:
                payload["certificate_ref"] = certificate_ref
            if interaction_ref:
                payload["interaction_ref"] = interaction_ref
            if verification_url:
                payload["verification_url"] = verification_url
            
            # Add blockchain data if available
            if bitcoin_block_height is not None:
                payload["bitcoin_block_height"] = bitcoin_block_height
            if bitcoin_block_hash:
                payload["bitcoin_block_hash"] = bitcoin_block_hash
            
            # Send to SaaS Admin API
            url = f"{self.api_base_url}/v1/verify/certificates"
            
            logger.info(
                f"Sending certificate to SaaS Admin: {interaction_type} "
                f"for {interaction_id} (hash: {hash_sha256[:16]}...)"
            )
            
            response = await self.client.post(url, json=payload)
            
            if response.status_code == 201:
                # Certificate created successfully
                result = response.json()
                certificate_id = result.get("certificate_id")
                logger.info(f"Certificate stored in SaaS Admin: {certificate_id}")
                return certificate_id
            elif response.status_code == 200:
                # Certificate already exists (idempotent)
                result = response.json()
                certificate_id = result.get("certificate_id")
                logger.info(f"Certificate already exists in SaaS Admin: {certificate_id}")
                return certificate_id
            else:
                logger.error(
                    f"SaaS Admin API returned status {response.status_code}: {response.text}"
                )
                return None
                
        except httpx.RequestError as e:
            logger.error(f"Failed to send certificate to SaaS Admin: {e}")
            # Don't raise - certificate generation should not fail the main operation
            return None
        except Exception as e:
            logger.error(f"Unexpected error sending certificate to SaaS Admin: {e}")
            return None
    
    async def get_pending_certificates(
        self,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[Dict[str, Any]]:
        """
        Get list of pending certificates from SaaS Admin.
        
        Args:
            tenant_id: Optional tenant ID to filter by
            limit: Maximum number of certificates to return (default: 100, max: 500)
            offset: Pagination offset (default: 0)
            
        Returns:
            List of certificate dictionaries with all fields including ots_proof_file_b64
        """
        if not self.api_key:
            logger.error("Cannot get pending certificates: API key not configured")
            return []
        
        try:
            # Build query parameters
            params: Dict[str, Any] = {
                "limit": min(limit, 500),
                "offset": offset
            }
            if tenant_id:
                params["tenant_id"] = tenant_id
            
            # Send GET request to SaaS Admin API
            url = f"{self.api_base_url}/v1/verify/certificates/pending"
            
            logger.debug(f"Fetching pending certificates from SaaS Admin (tenant: {tenant_id or 'all'})")
            
            response = await self.client.get(url, params=params)
            
            if response.status_code == 200:
                result = response.json()
                certificates = result.get("certificates", [])
                logger.info(f"Retrieved {len(certificates)} pending certificate(s) from SaaS Admin")
                return certificates
            else:
                logger.error(
                    f"SaaS Admin API returned status {response.status_code}: {response.text}"
                )
                return []
                
        except httpx.RequestError as e:
            logger.error(f"Failed to get pending certificates from SaaS Admin: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error getting pending certificates: {e}")
            return []

    async def update_certificate_status(
        self,
        tenant_id: str,
        certificate_ref: str,
        status: str,
        bitcoin_block_height: Optional[int] = None,
        bitcoin_block_hash: Optional[str] = None,
        verified_at: Optional[datetime] = None
    ) -> bool:
        """
        Update certificate status after verification.
        
        Args:
            tenant_id: Tenant identifier
            certificate_ref: Certificate reference (e.g., TV-2026-001234)
            status: New status ('confirmed', 'failed', etc.)
            bitcoin_block_height: Bitcoin block height (if confirmed)
            bitcoin_block_hash: Bitcoin block hash (if confirmed)
            verified_at: When certificate was verified
            
        Returns:
            True if update was successful
        """
        if not self.api_key:
            logger.error("Cannot update certificate: API key not configured")
            return False
        
        try:
            # Prepare update payload
            payload = {
                "status": status,
            }
            
            if bitcoin_block_height is not None:
                payload["bitcoin_block_height"] = bitcoin_block_height
            if bitcoin_block_hash:
                payload["bitcoin_block_hash"] = bitcoin_block_hash
            if verified_at:
                payload["verified_at"] = verified_at.isoformat()
            
            # Send PATCH request to update certificate
            url = f"{self.api_base_url}/v1/verify/certificates/{certificate_ref}"
            
            logger.info(f"Updating certificate {certificate_ref} status to {status}")
            
            response = await self.client.patch(url, json=payload, params={"tenant_id": tenant_id})
            
            if response.status_code == 200:
                logger.info(f"Certificate {certificate_ref} status updated successfully")
                return True
            else:
                logger.error(
                    f"SaaS Admin API returned status {response.status_code}: {response.text}"
                )
                return False
                
        except httpx.RequestError as e:
            logger.error(f"Failed to update certificate status: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error updating certificate status: {e}")
            return False
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
