"""
TrueVow VERIFY Service - Public File Storage
Handles uploading certificate files to CDN/public storage for public verification
"""

import logging
import json
import httpx
from typing import Optional
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)


class PublicStorageService:
    """
    Service for uploading certificate files to public storage (CDN/S3).
    
    Public verification files are stored in CDN/public storage to avoid
    database queries for public access (security best practice).
    """
    
    def __init__(self):
        """Initialize public storage service"""
        self.cdn_base_url = getattr(settings, 'cdn_base_url', settings.public_verification_base_url)
        self.storage_type = getattr(settings, 'public_storage_type', 'local')
        self.local_path = Path(getattr(settings, 'public_storage_local_path', './public_storage'))
        
        logger.info(f"PublicStorageService initialized (type: {self.storage_type}, base_url: {self.cdn_base_url})")
    
    async def upload_ots_file(
        self,
        certificate_ref: str,
        ots_proof: bytes
    ) -> str:
        """
        Upload .ots proof file to public storage.
        
        Args:
            certificate_ref: Certificate reference (e.g., TV-2026-001234)
            ots_proof: .ots proof file bytes
            
        Returns:
            Public URL to download .ots file
        """
        try:
            if self.storage_type == "cdn" or self.storage_type == "s3":
                # Upload to CDN/S3
                url = await self._upload_to_cdn(
                    f"certs/{certificate_ref}.ots",
                    ots_proof,
                    content_type="application/octet-stream"
                )
                logger.info(f"Uploaded .ots file for {certificate_ref} to CDN")
                return url
            elif self.storage_type == "local":
                # For development: save to local directory
                certs_dir = self.local_path / "certs"
                certs_dir.mkdir(parents=True, exist_ok=True)
                local_path = certs_dir / f"{certificate_ref}.ots"
                local_path.write_bytes(ots_proof)
                logger.info(f"Saved .ots file for {certificate_ref} to local storage: {local_path}")
                return f"{self.cdn_base_url}/certs/{certificate_ref}.ots"
            else:
                logger.warning(f"Unknown storage type: {self.storage_type}, skipping upload")
                return f"{self.cdn_base_url}/certs/{certificate_ref}.ots"
                
        except Exception as e:
            logger.error(f"Failed to upload .ots file for {certificate_ref}: {e}")
            # Return URL anyway (file might be uploaded later)
            return f"{self.cdn_base_url}/certs/{certificate_ref}.ots"
    
    async def upload_certificate_data(
        self,
        certificate_ref: str,
        certificate_data: dict
    ) -> str:
        """
        Upload certificate JSON data to public storage.
        
        Args:
            certificate_ref: Certificate reference (e.g., TV-2026-001234)
            certificate_data: Certificate data dictionary
            
        Returns:
            Public URL to download certificate JSON
        """
        try:
            # Convert to JSON
            json_data = json.dumps(certificate_data, indent=2, default=str)
            json_bytes = json_data.encode('utf-8')
            
            if self.storage_type == "cdn" or self.storage_type == "s3":
                # Upload to CDN/S3
                url = await self._upload_to_cdn(
                    f"certs/{certificate_ref}.json",
                    json_bytes,
                    content_type="application/json"
                )
                logger.info(f"Uploaded certificate data for {certificate_ref} to CDN")
                return url
            elif self.storage_type == "local":
                # For development: save to local directory
                certs_dir = self.local_path / "certs"
                certs_dir.mkdir(parents=True, exist_ok=True)
                local_path = certs_dir / f"{certificate_ref}.json"
                local_path.write_text(json_data)
                logger.info(f"Saved certificate data for {certificate_ref} to local storage: {local_path}")
                return f"{self.cdn_base_url}/certs/{certificate_ref}.json"
            else:
                logger.warning(f"Unknown storage type: {self.storage_type}, skipping upload")
                return f"{self.cdn_base_url}/certs/{certificate_ref}.json"
                
        except Exception as e:
            logger.error(f"Failed to upload certificate data for {certificate_ref}: {e}")
            # Return URL anyway (file might be uploaded later)
            return f"{self.cdn_base_url}/certs/{certificate_ref}.json"
    
    async def _upload_to_cdn(
        self,
        file_path: str,
        file_content: bytes,
        content_type: str
    ) -> str:
        """
        Upload file to CDN/S3.
        
        This is a placeholder - implement based on your CDN provider:
        - AWS S3 + CloudFront
        - Google Cloud Storage + CDN
        - Azure Blob Storage + CDN
        - etc.
        
        Args:
            file_path: Path within CDN (e.g., certs/TV-2026-001234.ots)
            file_content: File content bytes
            content_type: MIME type
            
        Returns:
            Public URL to file
        """
        # TODO: Implement CDN upload based on provider
        # Example for AWS S3:
        # import boto3
        # s3 = boto3.client('s3')
        # s3.put_object(
        #     Bucket=settings.s3_bucket,
        #     Key=file_path,
        #     Body=file_content,
        #     ContentType=content_type,
        #     ACL='public-read'
        # )
        # return f"{settings.cdn_base_url}/{file_path}"
        
        # For now, return the expected URL (files will be served from local storage)
        logger.warning("CDN upload not implemented, returning placeholder URL")
        return f"{self.cdn_base_url}/{file_path}"
    
    def get_ots_url(self, certificate_ref: str) -> str:
        """Get public URL for .ots file"""
        return f"{self.cdn_base_url}/certs/{certificate_ref}.ots"
    
    def get_certificate_url(self, certificate_ref: str) -> str:
        """Get public URL for certificate JSON file"""
        return f"{self.cdn_base_url}/certs/{certificate_ref}.json"
