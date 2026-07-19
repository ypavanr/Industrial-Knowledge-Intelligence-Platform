import httpx
import logging
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
import base64

logger = logging.getLogger("api")

class QwenClientError(Exception):
    pass

class QwenClient:
    def __init__(self, api_url: str = settings.QWEN_API_URL):
        self.api_url = api_url

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.TimeoutException)),
        reraise=True
    )
    async def analyze_image(self, image_path: str, prompt: str) -> dict:
        """
        Calls the Colab Qwen VL API to analyze an image.
        """
        logger.info(f"Calling Qwen API for image: {image_path}")
        
        try:
            with open(image_path, "rb") as img_file:
                base64_image = base64.b64encode(img_file.read()).decode("utf-8")
                
            payload = {
                "image": base64_image,
                "prompt": prompt
            }
            
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(self.api_url, json=payload)
                
                response.raise_for_status()
                return response.json()
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Qwen API returned error status: {e.response.status_code} - {e.response.text}")
            raise QwenClientError(f"Qwen API error: {e.response.text}")
        except Exception as e:
            logger.error(f"Failed to connect to Qwen API: {str(e)}")
            raise QwenClientError(f"Connection error: {str(e)}")
