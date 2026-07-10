"""
TrueVow VERIFY Service - Web Interface Endpoints
Serves the web-based verification interface for legal professionals
"""

import logging
from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pathlib import Path

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/{certificate_ref}",
    response_class=HTMLResponse,
    summary="Web-based verification interface",
    description="""
    Professional web interface for certificate verification.
    
    **No Authentication Required** - Public access.
    
    **Features:**
    - One-click verification button
    - Browser-based verification (no CLI needed)
    - Professional, trustworthy design
    - Shows verification happens against OpenTimestamps/Blockchain
    
    **URL:** `https://verify.truevow.law/{certificate_ref}`
    """
)
async def verification_web_interface(certificate_ref: str):
    """
    Serve the web-based verification interface.
    
    This provides a professional, user-friendly interface for legal professionals
    to verify certificates without needing CLI tools.
    """
    try:
        # Path to HTML file
        html_path = Path(__file__).parent.parent.parent.parent / "app" / "static" / "verify.html"
        
        if not html_path.exists():
            # Return a simple HTML response if file doesn't exist
            return HTMLResponse(content=f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>TrueVow Verify™ - {certificate_ref}</title>
                <style>
                    body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }}
                    h1 {{ color: #333; }}
                    .info {{ background: #f5f5f5; padding: 20px; border-radius: 8px; margin: 20px 0; }}
                </style>
            </head>
            <body>
                <h1>TrueVow Verify™</h1>
                <div class="info">
                    <h2>Certificate: {certificate_ref}</h2>
                    <p>Web interface is being set up. For now, please use the API endpoint:</p>
                    <p><a href="/api/v1/public/{certificate_ref}">View API Response</a></p>
                </div>
            </body>
            </html>
            """)
        
        # Read and serve HTML file
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # Inject certificate reference into HTML
        # Replace the certificateRef assignment with the actual value
        import re
        html_content = re.sub(
            r"let certificateRef = window\.location\.pathname\.split\('/'\)\.pop\(\);",
            f"let certificateRef = '{certificate_ref}'; // Auto-injected",
            html_content
        )
        
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        logger.error(f"Error serving web interface: {e}", exc_info=True)
        return HTMLResponse(
            content=f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Error - TrueVow Verify™</title>
            </head>
            <body>
                <h1>Error</h1>
                <p>Failed to load verification interface: {str(e)}</p>
            </body>
            </html>
            """,
            status_code=500
        )
