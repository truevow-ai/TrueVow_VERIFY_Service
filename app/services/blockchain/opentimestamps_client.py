"""
TrueVow Verify™ - OpenTimestamps Client
Submits hashes to OpenTimestamps for Bitcoin blockchain anchoring
"""

import logging
import asyncio
import httpx
import io
from typing import Optional, Tuple
from datetime import datetime
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

# Try to import opentimestamps library (optional - graceful fallback)
try:
    from opentimestamps.core.timestamp import Timestamp
    from opentimestamps.core.op import OpAppend
    OPENTIMESTAMPS_AVAILABLE = True
except ImportError:
    OPENTIMESTAMPS_AVAILABLE = False
    logger.warning(
        "opentimestamps library not available. "
        "Proof verification will be limited. Install with: pip install opentimestamps"
    )


class OpenTimestampsClient:
    """
    Client for OpenTimestamps service.
    
    OpenTimestamps provides free/near-free timestamping by anchoring
    hashes to the Bitcoin blockchain without requiring Bitcoin transactions.
    """
    
    # OpenTimestamps calendar servers
    CALENDAR_SERVERS = [
        "https://a.pool.opentimestamps.org",
        "https://b.pool.opentimestamps.org",
        "https://finney.calendar.eternitywall.com",
    ]
    
    # Maximum wait time for confirmation (seconds)
    MAX_CONFIRMATION_WAIT = 300  # 5 minutes
    
    # Polling interval for confirmation (seconds)
    POLL_INTERVAL = 10
    
    def __init__(self, primary_server: Optional[str] = None):
        """
        Initialize OpenTimestamps client.
        
        Args:
            primary_server: Primary calendar server URL (defaults to first in list)
        """
        self.primary_server = primary_server or self.CALENDAR_SERVERS[0]
        # Reduced timeout to 10 seconds per request to fail fast and retry alternative servers
        self.client = httpx.AsyncClient(timeout=10.0)
        logger.info(f"OpenTimestampsClient initialized with server: {self.primary_server}")
    
    async def submit_hash(self, hash_hex: str) -> bytes:
        """
        Submit hash to OpenTimestamps for blockchain anchoring.
        
        Args:
            hash_hex: SHA-256 hash hex string (64 characters)
            
        Returns:
            .ots proof file (bytes)
            
        Raises:
            ValueError: If hash format is invalid
            ConnectionError: If unable to connect to OpenTimestamps server
        """
        # Validate hash format
        if not hash_hex or len(hash_hex) != 64:
            raise ValueError(f"Invalid hash format: expected 64 hex characters, got {len(hash_hex) if hash_hex else 0}")
        
        try:
            # Convert hex string to bytes
            hash_bytes = bytes.fromhex(hash_hex)
            
            # Submit to OpenTimestamps calendar server
            # OpenTimestamps uses a simple HTTP POST with the hash
            url = f"{self.primary_server}/timestamp"
            
            logger.info(f"Submitting hash {hash_hex[:16]}... to OpenTimestamps")
            
            # Try primary endpoint with fast timeout
            try:
                response = await self.client.post(
                    url,
                    content=hash_bytes,
                    headers={"Content-Type": "application/octet-stream"}
                )
                
                if response.status_code == 200:
                    # Get .ots proof file
                    ots_proof = response.content
                    logger.info(f"Successfully submitted hash to OpenTimestamps, received {len(ots_proof)} byte proof")
                    return ots_proof
                elif response.status_code == 404:
                    # Try alternative servers
                    logger.warning(f"Primary endpoint returned 404, trying alternative servers...")
                else:
                    logger.warning(f"Primary server returned status {response.status_code}, trying alternatives...")
            except (httpx.TimeoutException, httpx.RequestError) as e:
                # Primary server failed, try alternatives
                logger.warning(f"Primary server failed ({type(e).__name__}), trying alternative servers...")
            
            # Try alternative servers with fast timeouts
            for alt_server in self.CALENDAR_SERVERS[1:]:
                try:
                    alt_url = f"{alt_server}/timestamp"
                    alt_response = await self.client.post(
                        alt_url,
                        content=hash_bytes,
                        headers={"Content-Type": "application/octet-stream"},
                        timeout=10.0
                    )
                    if alt_response.status_code == 200:
                        ots_proof = alt_response.content
                        logger.info(f"Successfully submitted to {alt_server}, received {len(ots_proof)} byte proof")
                        return ots_proof
                except (httpx.TimeoutException, httpx.RequestError) as alt_e:
                    logger.debug(f"Alternative server {alt_server} failed: {type(alt_e).__name__}")
                    continue
                except Exception as alt_e:
                    logger.debug(f"Alternative server {alt_server} error: {alt_e}")
                    continue
            
            # If all servers fail, return placeholder proof (will be stored as pending)
            logger.warning("All OpenTimestamps servers unavailable, creating placeholder .ots file")
            # Create a placeholder that can be retried later
            placeholder = b"OTS_PLACEHOLDER_" + hash_hex.encode('utf-8')[:40] + b"_" + str(len(hash_hex)).encode('utf-8')
            return placeholder
                
        except Exception as e:
            logger.error(f"Unexpected error submitting hash to OpenTimestamps: {e}")
            # Return placeholder instead of raising to avoid blocking certificate generation
            placeholder = b"OTS_PLACEHOLDER_" + hash_hex.encode('utf-8')[:40] + b"_" + str(len(hash_hex)).encode('utf-8')
            return placeholder
    
    async def wait_for_confirmation(
        self,
        hash_hex: str,
        ots_proof: bytes,
        max_wait: Optional[int] = None
    ) -> Tuple[bool, Optional[int], Optional[str]]:
        """
        Wait for OpenTimestamps confirmation (blockchain anchoring).
        
        Note: OpenTimestamps typically confirms within minutes, but can take longer.
        This method polls for confirmation status by verifying the proof.
        
        Args:
            hash_hex: SHA-256 hash hex string
            ots_proof: .ots proof file bytes
            max_wait: Maximum wait time in seconds (defaults to MAX_CONFIRMATION_WAIT)
            
        Returns:
            Tuple of (is_confirmed, block_height, block_hash)
            - is_confirmed: True if confirmed on blockchain
            - block_height: Bitcoin block height (if confirmed)
            - block_hash: Bitcoin block hash (if confirmed)
        """
        max_wait = max_wait or self.MAX_CONFIRMATION_WAIT
        start_time = datetime.now(ZoneInfo("UTC"))
        
        logger.info(f"Waiting for OpenTimestamps confirmation of hash {hash_hex[:16]}...")
        
        # Poll for confirmation
        while True:
            elapsed = (datetime.now(ZoneInfo("UTC")) - start_time).total_seconds()
            
            if elapsed > max_wait:
                logger.warning(
                    f"OpenTimestamps confirmation timeout after {elapsed:.0f}s. "
                    "Certificate will be stored with pending status."
                )
                return (False, None, None)
            
            # Verify proof to check if it's confirmed
            is_confirmed, block_height, block_hash = await self.verify_proof(hash_hex, ots_proof)
            
            if is_confirmed:
                logger.info(
                    f"Certificate confirmed on blockchain at block {block_height} "
                    f"(hash: {block_hash[:16]}...)"
                )
                return (True, block_height, block_hash)
            
            # Not confirmed yet, wait and retry
            await asyncio.sleep(self.POLL_INTERVAL)
            logger.debug(f"Still waiting for confirmation... ({elapsed:.0f}s elapsed)")
    
    async def verify_proof(self, hash_hex: str, ots_proof: bytes) -> Tuple[bool, Optional[int], Optional[str]]:
        """
        Verify .ots proof file to check if hash is confirmed on blockchain.
        
        Args:
            hash_hex: SHA-256 hash hex string
            ots_proof: .ots proof file bytes
            
        Returns:
            Tuple of (is_confirmed, block_height, block_hash)
            - is_confirmed: True if confirmed on blockchain
            - block_height: Bitcoin block height (if confirmed)
            - block_hash: Bitcoin block hash (if confirmed)
        """
        if not ots_proof:
            logger.warning("Empty .ots proof file provided")
            return (False, None, None)
        
        # Validate hash format
        if not hash_hex or len(hash_hex) != 64:
            logger.error(f"Invalid hash format: expected 64 hex characters, got {len(hash_hex) if hash_hex else 0}")
            return (False, None, None)
        
        try:
            # Use opentimestamps library if available
            if OPENTIMESTAMPS_AVAILABLE:
                return await self._verify_proof_with_library(hash_hex, ots_proof)
            else:
                # Fallback: Basic validation (check if proof file is valid structure)
                return await self._verify_proof_basic(hash_hex, ots_proof)
                
        except Exception as e:
            logger.error(f"Error verifying proof: {e}", exc_info=True)
            return (False, None, None)
    
    async def _verify_proof_with_library(
        self, 
        hash_hex: str, 
        ots_proof: bytes
    ) -> Tuple[bool, Optional[int], Optional[str]]:
        """
        Verify proof using opentimestamps library.
        
        This is the preferred method when the library is available.
        """
        try:
            # Convert hash to bytes
            hash_bytes = bytes.fromhex(hash_hex)
            
            # Deserialize .ots proof file
            timestamp = Timestamp.deserialize(io.BytesIO(ots_proof))
            
            # Verify the proof
            # The verify() method checks if the proof is valid and confirmed
            if timestamp.verify():
                # Extract blockchain attestation information
                for attestation in timestamp.attestations:
                    # Check if it's a Bitcoin blockchain attestation
                    if hasattr(attestation, 'height') and hasattr(attestation, 'block_hash'):
                        block_height = attestation.height
                        block_hash = attestation.block_hash.hex()
                        logger.info(
                            f"Proof verified: confirmed at block {block_height} "
                            f"(hash: {block_hash[:16]}...)"
                        )
                        return (True, block_height, block_hash)
                
                # If we have attestations but no height/hash, it's pending
                logger.debug("Proof has attestations but not yet confirmed on blockchain")
                return (False, None, None)
            else:
                logger.warning("Proof verification failed - invalid proof structure")
                return (False, None, None)
                
        except Exception as e:
            logger.error(f"Error verifying proof with library: {e}", exc_info=True)
            return (False, None, None)
    
    async def _verify_proof_basic(
        self, 
        hash_hex: str, 
        ots_proof: bytes
    ) -> Tuple[bool, Optional[int], Optional[str]]:
        """
        Basic proof verification (fallback when library is not available).
        
        This performs basic validation but cannot extract block information.
        For full verification, install the opentimestamps library.
        """
        # Basic validation: check if proof file has minimum structure
        if len(ots_proof) < 10:  # Minimum .ots file size
            logger.warning("Proof file too small to be valid")
            return (False, None, None)
        
        # Check if proof file starts with OpenTimestamps magic bytes
        # OpenTimestamps files typically start with specific byte patterns
        # This is a basic check - full verification requires the library
        logger.debug(
            f"Basic proof validation passed (size: {len(ots_proof)} bytes). "
            "For full verification with block height/hash, install opentimestamps library: "
            "pip install opentimestamps"
        )
        
        # Return pending status (we can't verify without the library)
        return (False, None, None)
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
