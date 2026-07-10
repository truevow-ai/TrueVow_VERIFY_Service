"""
TrueVow VERIFY Service - Certificate Model
Database model for blockchain certificates
"""

from sqlalchemy import Column, String, Integer, DateTime, LargeBinary, JSON, Text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
from typing import Optional, Dict, Any
import uuid

from app.database import Base


class Certificate(Base):
    """
    Blockchain certificate model.
    
    Stores certificates in per-tenant databases (same pattern as INTAKE/DRAFT).
    Each tenant has their own database with a 'verify' schema.
    
    This ensures:
    - Data isolation per tenant (compliance requirement)
    - Customer access to their own verifications
    - Consistent with Tenant App architecture
    """
    __tablename__ = "blockchain_certificates"
    __table_args__ = {"schema": "verify"}  # Schema within each tenant's database
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Tenant and interaction identifiers
    tenant_id = Column(String(255), nullable=False, index=True)
    interaction_type = Column(String(100), nullable=False, index=True)
    interaction_id = Column(String(255), nullable=False, index=True)
    
    # Blockchain data
    hash_sha256 = Column(String(64), nullable=False, unique=True, index=True)
    ots_proof_file = Column(LargeBinary, nullable=False)  # .ots proof file (binary)
    
    # Human-readable references
    certificate_ref = Column(String(100), unique=True, index=True)  # e.g., 'TV-2026-001234'
    interaction_ref = Column(String(255))  # e.g., 'Intake #1234'
    verification_url = Column(String(500))  # Public verification URL
    
    # Blockchain confirmation data
    bitcoin_block_height = Column(Integer, nullable=True)
    bitcoin_block_hash = Column(String(64), nullable=True)
    status = Column(String(50), default="pending_confirmation", index=True)  # 'pending_confirmation', 'confirmed', 'failed'
    
    # Timestamps
    timestamped_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Additional metadata (JSONB)
    extra_data = Column("metadata", JSON, nullable=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert certificate to dictionary."""
        import base64
        
        return {
            "certificate_id": str(self.id),
            "tenant_id": self.tenant_id,
            "interaction_type": self.interaction_type,
            "interaction_id": self.interaction_id,
            "hash_sha256": self.hash_sha256,
            "ots_proof_file_b64": base64.b64encode(self.ots_proof_file).decode('utf-8') if self.ots_proof_file else None,
            "certificate_ref": self.certificate_ref,
            "interaction_ref": self.interaction_ref,
            "verification_url": self.verification_url,
            "bitcoin_block_height": self.bitcoin_block_height,
            "bitcoin_block_hash": self.bitcoin_block_hash,
            "status": self.status,
            "timestamped_at": self.timestamped_at.isoformat() if self.timestamped_at else None,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "metadata": self.extra_data
        }
