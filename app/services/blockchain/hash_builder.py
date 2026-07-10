"""
TrueVow Verify™ - Hash Builder
Creates SHA-256 hashes from interaction metadata (zero-knowledge principle)
"""

import json
import hashlib
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)


class HashBuilder:
    """
    Builds SHA-256 hashes from interaction metadata.
    
    Zero-Knowledge Principle:
    - Only includes non-PII metadata (tenant_id, interaction_id, timestamps, scores)
    - NO names, emails, phone numbers, addresses, or content
    - Ensures cryptographic proof without exposing sensitive data
    """
    
    @staticmethod
    def build_hash(metadata: Dict[str, Any]) -> str:
        """
        Build SHA-256 hash from interaction metadata.
        
        Args:
            metadata: Interaction metadata (must not contain PII)
            
        Returns:
            SHA-256 hash hex string (64 characters)
            
        Raises:
            ValueError: If metadata contains PII fields
        """
        # Validate no PII in metadata
        HashBuilder._validate_no_pii(metadata)
        
        # Normalize metadata (sort keys, convert dates to ISO strings)
        normalized = HashBuilder._normalize_metadata(metadata)
        
        # Serialize to JSON with sorted keys for consistency
        json_str = json.dumps(normalized, sort_keys=True, default=str, ensure_ascii=False)
        
        # Calculate SHA-256 hash
        hash_obj = hashlib.sha256(json_str.encode('utf-8'))
        hash_hex = hash_obj.hexdigest()
        
        logger.debug(f"Generated hash {hash_hex[:16]}... from metadata keys: {list(metadata.keys())}")
        
        return hash_hex
    
    @staticmethod
    def _validate_no_pii(metadata: Dict[str, Any]) -> None:
        """
        Validate that metadata does not contain PII.
        
        Raises:
            ValueError: If PII fields are detected
        """
        pii_fields = [
            'name', 'first_name', 'last_name', 'full_name',
            'email', 'phone', 'phone_number', 'address',
            'street', 'city', 'zip', 'postal_code',
            'ssn', 'social_security', 'date_of_birth',
            'transcript', 'content', 'text', 'message',
            'client_name', 'attorney_name', 'contact_name'
        ]
        
        metadata_lower = {k.lower(): v for k, v in metadata.items()}
        
        for pii_field in pii_fields:
            if pii_field in metadata_lower:
                raise ValueError(
                    f"PII field '{pii_field}' detected in metadata. "
                    "TrueVow Verify uses zero-knowledge architecture - no PII in certificates."
                )
    
    @staticmethod
    def _normalize_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize metadata for consistent hashing.
        
        - Convert datetime objects to ISO strings
        - Sort nested dictionaries
        - Remove None values (optional - can keep for explicit nulls)
        """
        normalized = {}
        
        for key, value in sorted(metadata.items()):
            if value is None:
                # Keep None values for explicit nulls
                normalized[key] = None
            elif isinstance(value, datetime):
                # Convert datetime to ISO string
                if value.tzinfo is None:
                    # Assume UTC if no timezone
                    value = value.replace(tzinfo=ZoneInfo("UTC"))
                normalized[key] = value.isoformat()
            elif isinstance(value, dict):
                # Recursively normalize nested dictionaries
                normalized[key] = HashBuilder._normalize_metadata(value)
            elif isinstance(value, list):
                # Normalize list items
                normalized[key] = [
                    HashBuilder._normalize_metadata(item) if isinstance(item, dict)
                    else item.isoformat() if isinstance(item, datetime)
                    else item
                    for item in value
                ]
            else:
                normalized[key] = value
        
        return normalized
    
    @staticmethod
    def build_intake_session_metadata(
        tenant_id: str,
        session_id: str,
        practice_area: Optional[str] = None,
        qualification_score: Optional[int] = None,
        completed_at: Optional[datetime] = None,
        session_duration_seconds: Optional[int] = None,
        questions_answered: Optional[int] = None,
        final_state: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Build metadata for intake session completion event.
        
        Args:
            tenant_id: Tenant identifier
            session_id: Session identifier
            practice_area: Practice area code (e.g., 'CA', 'SF')
            qualification_score: Lead qualification score (0-100)
            completed_at: When session completed
            session_duration_seconds: Total session duration
            questions_answered: Number of questions answered
            final_state: Final FSM state
            
        Returns:
            Metadata dictionary ready for hashing
        """
        metadata = {
            "tenant_id": tenant_id,
            "interaction_type": "intake_session",
            "interaction_id": session_id,
            "timestamp": completed_at or datetime.now(ZoneInfo("UTC")),
        }
        
        if practice_area:
            metadata["practice_area"] = practice_area
        if qualification_score is not None:
            metadata["qualification_score"] = qualification_score
        if session_duration_seconds is not None:
            metadata["session_duration_seconds"] = session_duration_seconds
        if questions_answered is not None:
            metadata["questions_answered"] = questions_answered
        if final_state:
            metadata["final_state"] = final_state
        
        return metadata
    
    @staticmethod
    def build_lead_qualified_metadata(
        tenant_id: str,
        lead_id: str,
        qualification_score: int,
        practice_area: Optional[str] = None,
        qualified_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Build metadata for lead qualification event.
        
        Args:
            tenant_id: Tenant identifier
            lead_id: Lead identifier
            qualification_score: Lead qualification score (0-100)
            practice_area: Practice area code
            qualified_at: When lead was qualified
            
        Returns:
            Metadata dictionary ready for hashing
        """
        return {
            "tenant_id": tenant_id,
            "interaction_type": "lead_qualified",
            "interaction_id": lead_id,
            "qualification_score": qualification_score,
            "timestamp": qualified_at or datetime.now(ZoneInfo("UTC")),
            **({"practice_area": practice_area} if practice_area else {})
        }
    
    @staticmethod
    def build_booking_created_metadata(
        tenant_id: str,
        appointment_id: str,
        lead_id: Optional[str] = None,
        attorney_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        created_at: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Build metadata for booking creation event.
        
        Args:
            tenant_id: Tenant identifier
            appointment_id: Appointment identifier
            lead_id: Associated lead identifier
            attorney_id: Attorney identifier
            start_time: Appointment start time
            created_at: When appointment was created
            
        Returns:
            Metadata dictionary ready for hashing
        """
        metadata = {
            "tenant_id": tenant_id,
            "interaction_type": "booking_created",
            "interaction_id": appointment_id,
            "timestamp": created_at or datetime.now(ZoneInfo("UTC")),
        }
        
        if lead_id:
            metadata["lead_id"] = lead_id
        if attorney_id:
            metadata["attorney_id"] = attorney_id
        if start_time:
            metadata["start_time"] = start_time
        
        return metadata
    
    @staticmethod
    def build_prospect_journey_metadata(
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
    ) -> Dict[str, Any]:
        """
        Build metadata for unified prospect journey certificate.
        
        Includes data from all three events: intake session, lead qualification, and booking.
        This represents the complete prospect journey in one certificate.
        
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
            Metadata dictionary ready for hashing
        """
        metadata = {
            "tenant_id": tenant_id,
            "interaction_type": "prospect_journey_complete",
            "interaction_id": appointment_id,  # Booking ID is primary
            "journey_completed_at": booking_created_at or datetime.now(ZoneInfo("UTC")),
            "journey_steps": []
        }
        
        # Booking data (always present)
        metadata["booking_created_at"] = booking_created_at or datetime.now(ZoneInfo("UTC"))
        if appointment_start_time:
            metadata["appointment_start_time"] = appointment_start_time
        if attorney_id:
            metadata["attorney_id"] = attorney_id
        if booking_method:
            metadata["booking_method"] = booking_method
        metadata["journey_steps"].append("booking_created")
        
        # Intake session data (if exists)
        if session_id:
            metadata["session_id"] = session_id
            metadata["journey_steps"].append("intake_completed")
            if intake_completed_at:
                metadata["intake_completed_at"] = intake_completed_at
            if session_duration_seconds is not None:
                metadata["session_duration_seconds"] = session_duration_seconds
            if questions_answered is not None:
                metadata["questions_answered"] = questions_answered
            if language:
                metadata["language"] = language
        
        # Lead qualification data (if exists)
        if lead_id:
            metadata["lead_id"] = lead_id
            metadata["journey_steps"].append("lead_qualified")
            if lead_qualified_at:
                metadata["lead_qualified_at"] = lead_qualified_at
            if qualification_score is not None:
                metadata["qualification_score"] = qualification_score
            if lead_grade:
                metadata["lead_grade"] = lead_grade
            if qualification_method:
                metadata["qualification_method"] = qualification_method
        
        # Practice area (from intake or lead)
        if practice_area:
            metadata["practice_area"] = practice_area
        
        # Journey summary
        if total_journey_duration_seconds is not None:
            metadata["total_journey_duration_seconds"] = total_journey_duration_seconds
        
        return metadata
    
    @staticmethod
    def build_intake_session_only_metadata(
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
    ) -> Dict[str, Any]:
        """
        Build metadata for intake session only (edge case - no booking created).
        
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
            Metadata dictionary ready for hashing
        """
        metadata = {
            "tenant_id": tenant_id,
            "interaction_type": "intake_session_only",
            "interaction_id": session_id,
            "completed_at": completed_at or datetime.now(ZoneInfo("UTC")),
            "journey_status": "incomplete",
            "journey_steps": ["intake_completed"]
        }
        
        if practice_area:
            metadata["practice_area"] = practice_area
        if qualification_score is not None:
            metadata["qualification_score"] = qualification_score
        if lead_grade:
            metadata["lead_grade"] = lead_grade
        if session_duration_seconds is not None:
            metadata["session_duration_seconds"] = session_duration_seconds
        if questions_answered is not None:
            metadata["questions_answered"] = questions_answered
        if final_state:
            metadata["final_state"] = final_state
        if language:
            metadata["language"] = language
        
        return metadata
    
    @staticmethod
    def build_settlement_estimate_metadata(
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
    ) -> Dict[str, Any]:
        """
        Build metadata for settlement estimate certificate.
        
        Zero-Knowledge: Only includes non-PII data (no names, addresses, etc.)
        
        Args:
            tenant_id: Tenant identifier
            estimate_id: Settlement estimate identifier
            lead_id: Lead identifier
            practice_area: Practice area code
            jurisdiction: Jurisdiction
            state: State code
            county: County name
            bucketed_range: Settlement range buckets
            percentile_25: 25th percentile estimate
            percentile_50: 50th percentile estimate
            percentile_75: 75th percentile estimate
            percentile_95: 95th percentile estimate
            estimated_at: When estimate was generated
            injury_type: Type of injury (general category)
            
        Returns:
            Metadata dictionary (no PII)
        """
        metadata = {
            "tenant_id": tenant_id,
            "interaction_type": "settlement_estimate_generated",
            "estimate_id": estimate_id,
            "lead_id": lead_id,
            "estimated_at": (estimated_at or datetime.now(ZoneInfo("UTC"))).isoformat(),
        }
        
        if practice_area:
            metadata["practice_area"] = practice_area
        if jurisdiction:
            metadata["jurisdiction"] = jurisdiction
        if state:
            metadata["state"] = state
        if county:
            metadata["county"] = county
        if injury_type:
            metadata["injury_type"] = injury_type
        
        # Add settlement range data (no PII)
        if percentile_25 is not None:
            metadata["percentile_25"] = percentile_25
        if percentile_50 is not None:
            metadata["percentile_50"] = percentile_50
        if percentile_75 is not None:
            metadata["percentile_75"] = percentile_75
        if percentile_95 is not None:
            metadata["percentile_95"] = percentile_95
        
        if bucketed_range:
            # Only include non-PII range data
            metadata["bucketed_range"] = {
                k: v for k, v in bucketed_range.items()
                if k not in ['name', 'email', 'phone', 'address', 'client_name']
            }
        
        return metadata
    
    @staticmethod
    def build_draft_finalized_metadata(
        tenant_id: str,
        document_id: str,
        practice_area: Optional[str] = None,
        validation_status: Optional[str] = None,
        finalized_at: Optional[datetime] = None,
        template_id: Optional[str] = None,
        validation_score: Optional[float] = None,
        compliance_level: Optional[str] = None,
        document_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Build metadata for finalized DRAFT document certificate.
        
        Zero-Knowledge: Only includes non-PII data (no document content, names, etc.)
        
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
            Metadata dictionary (no PII)
        """
        metadata = {
            "tenant_id": tenant_id,
            "interaction_type": "draft_finalized",
            "document_id": document_id,
            "finalized_at": (finalized_at or datetime.now(ZoneInfo("UTC"))).isoformat(),
        }
        
        if practice_area:
            metadata["practice_area"] = practice_area
        if validation_status:
            metadata["validation_status"] = validation_status
        if template_id:
            metadata["template_id"] = template_id
        if validation_score is not None:
            metadata["validation_score"] = validation_score
        if compliance_level:
            metadata["compliance_level"] = compliance_level
        if document_type:
            metadata["document_type"] = document_type
        
        return metadata
