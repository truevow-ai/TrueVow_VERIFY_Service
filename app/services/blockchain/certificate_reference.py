"""
TrueVow Verify™ - Certificate Reference Generator
Creates human-readable certificate references and verification links
"""

import logging
from typing import Optional
from datetime import datetime
from zoneinfo import ZoneInfo
import secrets
import string

logger = logging.getLogger(__name__)


class CertificateReferenceGenerator:
    """
    Generates human-readable certificate references and verification links.
    
    Formats:
    - Certificate Reference: TV-{YEAR}-{SEQUENTIAL} (e.g., TV-2026-001234)
    - Or: TV-{TENANT_SLUG}-{DATE}-{SHORT_CODE} (e.g., TV-OAKWOOD-20260115-ABC123)
    - Verification URL: https://verify.truevow.law/cert/{certificate_ref}
    """
    
    VERIFICATION_BASE_URL = "https://verify.truevow.law/cert"
    
    @staticmethod
    def generate_certificate_ref(
        tenant_slug: Optional[str] = None,
        year: Optional[int] = None,
        sequential: Optional[int] = None
    ) -> str:
        """
        Generate human-readable certificate reference.
        
        Args:
            tenant_slug: Tenant slug (optional, for tenant-specific format)
            year: Year (defaults to current year)
            sequential: Sequential number (optional, for sequential format)
            
        Returns:
            Certificate reference string (e.g., 'TV-2026-001234' or 'TV-OAKWOOD-20260115-ABC123')
        """
        year = year or datetime.now(ZoneInfo("UTC")).year
        
        if sequential is not None:
            # Sequential format: TV-{YEAR}-{SEQUENTIAL}
            return f"TV-{year}-{sequential:06d}"
        elif tenant_slug:
            # Tenant-specific format: TV-{TENANT_SLUG}-{DATE}-{SHORT_CODE}
            date_str = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%d")
            short_code = CertificateReferenceGenerator._generate_short_code()
            return f"TV-{tenant_slug.upper()}-{date_str}-{short_code}"
        else:
            # Default format: TV-{YEAR}-{DATE}-{SHORT_CODE}
            date_str = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%d")
            short_code = CertificateReferenceGenerator._generate_short_code()
            return f"TV-{year}-{date_str}-{short_code}"
    
    @staticmethod
    def _generate_short_code(length: int = 6) -> str:
        """
        Generate short alphanumeric code.
        
        Args:
            length: Code length (default: 6)
            
        Returns:
            Short code (e.g., 'ABC123')
        """
        # Use uppercase letters and digits, exclude ambiguous characters
        alphabet = string.ascii_uppercase.replace('O', '').replace('I', '') + string.digits.replace('0', '').replace('1', '')
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    
    @staticmethod
    def generate_verification_url(certificate_ref: str) -> str:
        """
        Generate shareable verification URL.
        
        Args:
            certificate_ref: Certificate reference (e.g., 'TV-2026-001234')
            
        Returns:
            Verification URL (e.g., 'https://verify.truevow.law/cert/TV-2026-001234')
        """
        return f"{CertificateReferenceGenerator.VERIFICATION_BASE_URL}/{certificate_ref}"
    
    @staticmethod
    def generate_interaction_ref(
        interaction_type: str,
        interaction_id: str,
        display_data: Optional[dict] = None
    ) -> str:
        """
        Generate human-readable interaction reference for display.
        
        Args:
            interaction_type: Type of interaction ('intake_session', 'lead_qualified', etc.)
            interaction_id: Interaction identifier
            display_data: Optional display data (e.g., {'session_number': 1234, 'lead_name': 'John Doe'})
            
        Returns:
            Human-readable reference (e.g., 'Intake #1234', 'Lead: John Doe', 'Booking #5678')
        """
        # Map interaction types to display labels
        type_labels = {
            'intake_session': 'Intake',
            'lead_qualified': 'Lead',
            'booking_created': 'Booking',
            'draft_finalized': 'Draft',
            'draft_downloaded': 'Draft Download',
            'settlement_report_generated': 'Settlement Report',
            'settlement_report_downloaded': 'Report Download'
        }
        
        label = type_labels.get(interaction_type, interaction_type.replace('_', ' ').title())
        
        # Use display data if available
        if display_data:
            if 'session_number' in display_data:
                return f"{label} #{display_data['session_number']}"
            elif 'lead_name' in display_data:
                return f"{label}: {display_data['lead_name']}"
            elif 'appointment_number' in display_data:
                return f"{label} #{display_data['appointment_number']}"
            elif 'draft_number' in display_data:
                return f"{label} #{display_data['draft_number']}"
        
        # Fallback: Use short ID
        short_id = interaction_id[:8] if len(interaction_id) > 8 else interaction_id
        return f"{label} {short_id}"
    
    @staticmethod
    def parse_certificate_ref(certificate_ref: str) -> dict:
        """
        Parse certificate reference to extract components.
        
        Args:
            certificate_ref: Certificate reference (e.g., 'TV-2026-001234')
            
        Returns:
            Dictionary with parsed components
        """
        parts = certificate_ref.split('-')
        
        if len(parts) >= 3 and parts[0] == 'TV':
            if parts[1].isdigit() and len(parts[1]) == 4:
                # Format: TV-{YEAR}-{SEQUENTIAL}
                return {
                    'format': 'sequential',
                    'year': int(parts[1]),
                    'sequential': int(parts[2]) if parts[2].isdigit() else None
                }
            else:
                # Format: TV-{TENANT_SLUG}-{DATE}-{SHORT_CODE}
                return {
                    'format': 'tenant_specific',
                    'tenant_slug': parts[1],
                    'date': parts[2] if len(parts) > 2 else None,
                    'short_code': parts[3] if len(parts) > 3 else None
                }
        
        return {'format': 'unknown', 'raw': certificate_ref}
