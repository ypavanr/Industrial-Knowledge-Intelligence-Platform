import httpx
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings

logger = logging.getLogger("api")

class DoclingClientError(Exception):
    pass

class DoclingClient:
    def __init__(self, api_url: str = settings.DOCLING_API_URL):
        self.api_url = api_url

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.TimeoutException)),
        reraise=True
    )
    async def extract_document(self, file_path: str) -> dict:
        """
        Calls the Colab Docling API to extract document content.
        """
        logger.info(f"Calling Docling API for file: {file_path}")
        
        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                with open(file_path, "rb") as f:
                    files = {"file": (file_path.split("/")[-1], f, "application/pdf")}
                    response = await client.post(self.api_url, files=files)
                
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Docling API returned error status: {e.response.status_code} - {e.response.text}")
            raise DoclingClientError(f"Docling API error: {e.response.text}")
        except Exception as e:
            logger.error(f"Failed to connect to Docling API: {str(e)}")
            raise DoclingClientError(f"Connection error: {str(e)}")
