"""
TrueVow Verify™ - Certificate Generator
Main service for generating blockchain certificates for completed events
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
from zoneinfo import ZoneInfo
from dataclasses import dataclass, asdict

from .blockchain.hash_builder import HashBuilder
from .blockchain.opentimestamps_client import OpenTimestampsClient
from .blockchain.certificate_reference import CertificateReferenceGenerator
from .saas_admin_client import SaaSAdminClient
from .event_emitter import VerifyEventEmitter
from .storage import PublicStorageService

logger = logging.getLogger(__name__)


@dataclass
class BlockchainCertificate:
    """
    Blockchain certificate data structure.
    
    Represents a certificate that has been generated and submitted
    to OpenTimestamps for blockchain anchoring.
    """
    tenant_id: str
    interaction_type: str
    interaction_id: str
    hash_sha256: str
    ots_proof_file: bytes
    timestamped_at: datetime
    certificate_id: Optional[str] = None  # From SaaS Admin after storage
    certificate_ref: Optional[str] = None  # Human-readable reference (e.g., 'TV-2026-001234')
    interaction_ref: Optional[str] = None  # Human-readable interaction reference (e.g., 'Intake #1234')
    verification_url: Optional[str] = None  # Shareable verification link
    bitcoin_block_height: Optional[int] = None
    bitcoin_block_hash: Optional[str] = None
    verified_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert certificate to dictionary (excludes bytes)."""
        data = asdict(self)
        # Convert bytes to base64 for serialization
        if data.get('ots_proof_file'):
            import base64
            data['ots_proof_file_b64'] = base64.b64encode(data['ots_proof_file']).decode('utf-8')
        data.pop('ots_proof_file', None)  # Remove bytes from dict
        # Convert datetime to ISO strings
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
        return data


class CertificateGenerator:
    """
    Main certificate generation service.
    
    Orchestrates the complete certificate generation flow:
    1. Build hash from metadata
    2. Submit to OpenTimestamps
    3. Get .ots proof file
    4. Send to SaaS Admin for storage
    """
    
    def __init__(
        self,
        opentimestamps_client: Optional[OpenTimestampsClient] = None,
        saas_admin_client: Optional[SaaSAdminClient] = None,
        storage_service: Optional[PublicStorageService] = None,
        tenant_slug: Optional[str] = None
    ):
        """
        Initialize certificate generator.
        
        Args:
            opentimestamps_client: OpenTimestamps client (creates new if None)
            saas_admin_client: SaaS Admin client (creates new if None)
            storage_service: Public storage service for CDN uploads (creates new if None)
            tenant_slug: Tenant slug for certificate reference generation (optional)
        """
        self.hash_builder = HashBuilder()
        self.opentimestamps_client = opentimestamps_client or OpenTimestampsClient()
        self.saas_admin_client = saas_admin_client or SaaSAdminClient()
        self.storage_service = storage_service or PublicStorageService()
        self.tenant_slug = tenant_slug
        self.ref_generator = CertificateReferenceGenerator()
        
        logger.info("CertificateGenerator initialized")
    
    async def generate_certificate(
        self,
        tenant_id: str,
        interaction_type: str,
        interaction_id: str,
        metadata: Dict[str, Any],
        wait_for_confirmation: bool = False
    ) -> Optional[BlockchainCertificate]:
        """
        Generate blockchain certificate for completed event.
        
        Args:
            tenant_id: Tenant identifier
            interaction_type: Type of interaction ('intake_session', 'lead_qualified', etc.)
            interaction_id: Interaction identifier (session_id, lead_id, etc.)
            metadata: Event-specific metadata (must not contain PII)
            wait_for_confirmation: Whether to wait for blockchain confirmation (default: False)
            
        Returns:
            BlockchainCertificate object, or None if generation failed
            
        Raises:
            ValueError: If metadata contains PII or is invalid
        """
        try:
            logger.info(
                f"Generating certificate for {interaction_type} "
                f"(tenant: {tenant_id}, interaction: {interaction_id})"
            )
            
            # Step 1: Build SHA-256 hash from metadata
            hash_sha256 = self.hash_builder.build_hash(metadata)
            logger.debug(f"Generated hash: {hash_sha256[:16]}...")
            
            # Step 2: Submit hash to OpenTimestamps
            try:
                ots_proof_file = await self.opentimestamps_client.submit_hash(hash_sha256)
                if len(ots_proof_file) > 0:
                    logger.info(f"Hash submitted to OpenTimestamps, received {len(ots_proof_file)} byte proof")
                else:
                    logger.warning(f"OpenTimestamps returned empty proof, creating fallback .ots file")
                    # Create a fallback .ots file for storage (graceful degradation)
                    # In production, this would be retried later
                    ots_proof_file = b"OTS_PLACEHOLDER_" + hash_sha256.encode()[:32] + b"_" + datetime.now(ZoneInfo("UTC")).isoformat().encode()
            except Exception as e:
                logger.error(f"Failed to submit hash to OpenTimestamps: {e}")
                # Create fallback .ots file so certificate can still be stored (graceful degradation)
                # This allows the certificate to be created even if OpenTimestamps is unavailable
                # The .ots file can be updated later when OpenTimestamps is available
                ots_proof_file = b"OTS_PLACEHOLDER_" + hash_sha256.encode()[:32] + b"_" + datetime.now(ZoneInfo("UTC")).isoformat().encode()
                logger.info(f"Created fallback .ots file ({len(ots_proof_file)} bytes) for storage (OpenTimestamps unavailable)")
            
            # Step 3: Wait for confirmation (optional)
            bitcoin_block_height = None
            bitcoin_block_hash = None
            verified_at = None
            
            if wait_for_confirmation and ots_proof_file:
                is_confirmed, block_height, block_hash = await self.opentimestamps_client.wait_for_confirmation(
                    hash_sha256, ots_proof_file
                )
                if is_confirmed:
                    bitcoin_block_height = block_height
                    bitcoin_block_hash = block_hash
                    verified_at = datetime.now(ZoneInfo("UTC"))
                    logger.info(f"Certificate confirmed on blockchain at block {block_height}")
            
            # Step 4: Generate human-readable references
            certificate_ref = self.ref_generator.generate_certificate_ref(
                tenant_slug=self.tenant_slug
            )
            interaction_ref = self.ref_generator.generate_interaction_ref(
                interaction_type=interaction_type,
                interaction_id=interaction_id,
                display_data=metadata.get('display_data')
            )
            verification_url = self.ref_generator.generate_verification_url(certificate_ref)
            
            # Step 5: Create certificate object
            certificate = BlockchainCertificate(
                tenant_id=tenant_id,
                interaction_type=interaction_type,
                interaction_id=interaction_id,
                hash_sha256=hash_sha256,
                ots_proof_file=ots_proof_file,
                timestamped_at=datetime.now(ZoneInfo("UTC")),
                certificate_ref=certificate_ref,
                interaction_ref=interaction_ref,
                verification_url=verification_url,
                bitcoin_block_height=bitcoin_block_height,
                bitcoin_block_hash=bitcoin_block_hash,
                verified_at=verified_at
            )
            
            # Step 6: Send certificate to SaaS Admin
            certificate_id = await self.saas_admin_client.send_certificate(
                tenant_id=tenant_id,
                interaction_type=interaction_type,
                interaction_id=interaction_id,
                hash_sha256=hash_sha256,
                ots_proof_file=ots_proof_file,
                bitcoin_block_height=bitcoin_block_height,
                bitcoin_block_hash=bitcoin_block_hash,
                timestamped_at=certificate.timestamped_at,
                certificate_ref=certificate_ref,
                interaction_ref=interaction_ref,
                verification_url=verification_url,
                metadata=metadata
            )
            
            if certificate_id:
                certificate.certificate_id = certificate_id
                logger.info(
                    f"Certificate stored in SaaS Admin: {certificate_id} "
                    f"(Ref: {certificate_ref}, URL: {verification_url})"
                )
            else:
                logger.warning("Certificate generated but not stored in SaaS Admin (will retry later)")

            # ── Behavioral event ─────────────────────────────────────────────
            import asyncio as _asyncio
            _asyncio.ensure_future(
                VerifyEventEmitter(tenant_id=tenant_id).emit(
                    "certificate_issued",
                    metadata={"interaction_type": interaction_type},
                )
            )

            # Step 7: Upload files to CDN/public storage for public verification
            # This allows public verification without hitting our databases (security best practice)
            try:
                # Upload .ots proof file
                ots_url = await self.storage_service.upload_ots_file(
                    certificate_ref=certificate_ref,
                    ots_proof=ots_proof_file
                )
                
                # Prepare certificate data for public access (no PII)
                certificate_data = {
                    "certificate_ref": certificate_ref,
                    "hash_sha256": hash_sha256,
                    "timestamped_at": certificate.timestamped_at.isoformat(),
                    "status": "confirmed" if verified_at else "pending_confirmation",
                    "bitcoin_block_height": bitcoin_block_height,
                    "bitcoin_block_hash": bitcoin_block_hash,
                    "verified_at": verified_at.isoformat() if verified_at else None,
                    "interaction_type": interaction_type,
                    "interaction_ref": interaction_ref
                }
                
                # Upload certificate JSON data
                cert_url = await self.storage_service.upload_certificate_data(
                    certificate_ref=certificate_ref,
                    certificate_data=certificate_data
                )
                
                logger.info(
                    f"Certificate files uploaded to CDN: "
                    f"OTS: {ots_url}, JSON: {cert_url}"
                )
            except Exception as e:
                # Don't fail certificate generation if CDN upload fails
                # Files can be uploaded later via background job
                logger.warning(f"Failed to upload certificate files to CDN: {e} (will retry later)")
            
            # Step 8: Certificate is now available:
            # - In tenant database (for tenant access)
            # - In SaaS Admin (for management)
            # - On CDN (for public verification)
            
            return certificate
            
        except ValueError as e:
            logger.error(f"Invalid metadata for certificate generation: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error generating certificate: {e}", exc_info=True)
            # Don't raise - certificate generation should not fail the main operation
            return None
    
    async def generate_intake_session_certificate(
        self,
        tenant_id: str,
        session_id: str,
        practice_area: Optional[str] = None,
        qualification_score: Optional[int] = None,
        completed_at: Optional[datetime] = None,
        session_duration_seconds: Optional[int] = None,
        questions_answered: Optional[int] = None,
        final_state: Optional[str] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate certificate for completed intake session.
        
        Convenience method that builds metadata and generates certificate.
        """
        metadata = HashBuilder.build_intake_session_metadata(
            tenant_id=tenant_id,
            session_id=session_id,
            practice_area=practice_area,
            qualification_score=qualification_score,
            completed_at=completed_at,
            session_duration_seconds=session_duration_seconds,
            questions_answered=questions_answered,
            final_state=final_state
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="intake_session",
            interaction_id=session_id,
            metadata=metadata
        )
    
    async def generate_lead_qualified_certificate(
        self,
        tenant_id: str,
        lead_id: str,
        qualification_score: int,
        practice_area: Optional[str] = None,
        qualified_at: Optional[datetime] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate certificate for qualified lead.
        
        Convenience method that builds metadata and generates certificate.
        """
        metadata = HashBuilder.build_lead_qualified_metadata(
            tenant_id=tenant_id,
            lead_id=lead_id,
            qualification_score=qualification_score,
            practice_area=practice_area,
            qualified_at=qualified_at
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="lead_qualified",
            interaction_id=lead_id,
            metadata=metadata
        )
    
    async def generate_booking_created_certificate(
        self,
        tenant_id: str,
        appointment_id: str,
        lead_id: Optional[str] = None,
        attorney_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        created_at: Optional[datetime] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate certificate for created booking.
        
        Convenience method that builds metadata and generates certificate.
        """
        metadata = HashBuilder.build_booking_created_metadata(
            tenant_id=tenant_id,
            appointment_id=appointment_id,
            lead_id=lead_id,
            attorney_id=attorney_id,
            start_time=start_time,
            created_at=created_at
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="booking_created",
            interaction_id=appointment_id,
            metadata=metadata
        )
    
    async def generate_prospect_journey_certificate(
        self,
        tenant_id: str,
        appointment_id: str,
        booking_created_at: datetime,
        appointment_start_time: Optional[datetime] = None,
        attorney_id: Optional[str] = None,
        booking_method: Optional[str] = None,
        # Intake session data (if exists)
        session_id: Optional[str] = None,
        intake_completed_at: Optional[datetime] = None,
        session_duration_seconds: Optional[int] = None,
        questions_answered: Optional[int] = None,
        practice_area: Optional[str] = None,
        language: Optional[str] = None,
        # Lead qualification data (if exists)
        lead_id: Optional[str] = None,
        lead_qualified_at: Optional[datetime] = None,
        qualification_score: Optional[int] = None,
        lead_grade: Optional[str] = None,
        qualification_method: Optional[str] = None,
        # Journey summary
        total_journey_duration_seconds: Optional[int] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate unified certificate for complete prospect journey.
        
        This certificate represents the entire prospect journey:
        - Intake session completion
        - Lead qualification
        - Booking creation
        
        All three events are included in one certificate.
        
        Args:
            tenant_id: Tenant identifier
            appointment_id: Booking/appointment identifier (primary)
            booking_created_at: When booking was created
            appointment_start_time: Appointment start time
            attorney_id: Attorney identifier
            booking_method: How booking was created ('automated' or 'manual')
            session_id: Intake session identifier (if exists)
            intake_completed_at: When intake session completed
            session_duration_seconds: Intake session duration
            questions_answered: Number of questions answered
            practice_area: Practice area code
            language: Session language
            lead_id: Lead identifier (if exists)
            lead_qualified_at: When lead was qualified
            qualification_score: Lead qualification score
            lead_grade: Lead grade (A/B/C/D/F)
            qualification_method: How lead was qualified ('automated' or 'manual')
            total_journey_duration_seconds: Total journey duration (intake start to booking)
            
        Returns:
            BlockchainCertificate object, or None if generation failed
        """
        metadata = HashBuilder.build_prospect_journey_metadata(
            tenant_id=tenant_id,
            appointment_id=appointment_id,
            booking_created_at=booking_created_at,
            appointment_start_time=appointment_start_time,
            attorney_id=attorney_id,
            booking_method=booking_method,
            session_id=session_id,
            intake_completed_at=intake_completed_at,
            session_duration_seconds=session_duration_seconds,
            questions_answered=questions_answered,
            practice_area=practice_area,
            language=language,
            lead_id=lead_id,
            lead_qualified_at=lead_qualified_at,
            qualification_score=qualification_score,
            lead_grade=lead_grade,
            qualification_method=qualification_method,
            total_journey_duration_seconds=total_journey_duration_seconds
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="prospect_journey_complete",
            interaction_id=appointment_id,
            metadata=metadata
        )
    
    async def generate_intake_session_only_certificate(
        self,
        tenant_id: str,
        session_id: str,
        practice_area: Optional[str] = None,
        qualification_score: Optional[int] = None,
        lead_grade: Optional[str] = None,
        completed_at: Optional[datetime] = None,
        session_duration_seconds: Optional[int] = None,
        questions_answered: Optional[int] = None,
        final_state: Optional[str] = None,
        language: Optional[str] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate certificate for intake session only (edge case).
        
        Used when intake completes but lead is NOT qualified (D/F grade)
        or booking is never created.
        
        Args:
            tenant_id: Tenant identifier
            session_id: Session identifier
            practice_area: Practice area code
            qualification_score: Lead qualification score
            lead_grade: Lead grade (D or F for incomplete journey)
            completed_at: When session completed
            session_duration_seconds: Total session duration
            questions_answered: Number of questions answered
            final_state: Final FSM state
            language: Session language
            
        Returns:
            BlockchainCertificate object, or None if generation failed
        """
        metadata = HashBuilder.build_intake_session_only_metadata(
            tenant_id=tenant_id,
            session_id=session_id,
            practice_area=practice_area,
            qualification_score=qualification_score,
            lead_grade=lead_grade,
            completed_at=completed_at,
            session_duration_seconds=session_duration_seconds,
            questions_answered=questions_answered,
            final_state=final_state,
            language=language
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="intake_session_only",
            interaction_id=session_id,
            metadata=metadata
        )
    
    async def generate_settlement_estimate_certificate(
        self,
        tenant_id: str,
        estimate_id: str,
        lead_id: str,
        practice_area: Optional[str] = None,
        jurisdiction: Optional[str] = None,
        state: Optional[str] = None,
        county: Optional[str] = None,
        bucketed_range: Optional[Dict[str, Any]] = None,
        percentile_25: Optional[float] = None,
        percentile_50: Optional[float] = None,
        percentile_75: Optional[float] = None,
        percentile_95: Optional[float] = None,
        estimated_at: Optional[datetime] = None,
        injury_type: Optional[str] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate certificate for settlement estimate generation.
        
        Args:
            tenant_id: Tenant identifier
            estimate_id: Settlement estimate identifier
            lead_id: Lead identifier
            practice_area: Practice area code
            jurisdiction: Jurisdiction
            state: State code
            county: County name
            bucketed_range: Settlement range buckets (no PII)
            percentile_25: 25th percentile estimate
            percentile_50: 50th percentile estimate
            percentile_75: 75th percentile estimate
            percentile_95: 95th percentile estimate
            estimated_at: When estimate was generated
            injury_type: Type of injury (general category)
            
        Returns:
            BlockchainCertificate object, or None if generation failed
        """
        metadata = HashBuilder.build_settlement_estimate_metadata(
            tenant_id=tenant_id,
            estimate_id=estimate_id,
            lead_id=lead_id,
            practice_area=practice_area,
            jurisdiction=jurisdiction,
            state=state,
            county=county,
            bucketed_range=bucketed_range,
            percentile_25=percentile_25,
            percentile_50=percentile_50,
            percentile_75=percentile_75,
            percentile_95=percentile_95,
            estimated_at=estimated_at,
            injury_type=injury_type
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="settlement_estimate_generated",
            interaction_id=estimate_id,
            metadata=metadata
        )
    
    async def generate_draft_finalized_certificate(
        self,
        tenant_id: str,
        document_id: str,
        practice_area: Optional[str] = None,
        validation_status: Optional[str] = None,
        finalized_at: Optional[datetime] = None,
        template_id: Optional[str] = None,
        validation_score: Optional[float] = None,
        compliance_level: Optional[str] = None,
        document_type: Optional[str] = None
    ) -> Optional[BlockchainCertificate]:
        """
        Generate certificate for finalized DRAFT document.
        
        Args:
            tenant_id: Tenant identifier
            document_id: Document identifier
            practice_area: Practice area code
            validation_status: Validation status ('passed', 'failed', 'warning')
            finalized_at: When document was finalized
            template_id: Template identifier used
            validation_score: Validation score (0-100)
            compliance_level: Compliance level ('compliant', 'non_compliant', 'warning')
            document_type: Type of document ('contract', 'pleading', etc.)
            
        Returns:
            BlockchainCertificate object, or None if generation failed
        """
        metadata = HashBuilder.build_draft_finalized_metadata(
            tenant_id=tenant_id,
            document_id=document_id,
            practice_area=practice_area,
            validation_status=validation_status,
            finalized_at=finalized_at,
            template_id=template_id,
            validation_score=validation_score,
            compliance_level=compliance_level,
            document_type=document_type
        )
        
        return await self.generate_certificate(
            tenant_id=tenant_id,
            interaction_type="draft_finalized",
            interaction_id=document_id,
            metadata=metadata
        )
    
    async def close(self):
        """Close clients."""
        await self.opentimestamps_client.close()
        await self.saas_admin_client.close()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
