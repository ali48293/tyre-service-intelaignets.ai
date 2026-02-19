import httpx
import asyncio
import logging

logger = logging.getLogger(__name__)

class CallbackClient:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    async def send_with_retry(self, payload: dict):
        retries = 5
        backoff = 1

        for attempt in range(retries):
            try:
                await asyncio.sleep(30)
                async with httpx.AsyncClient(timeout=5) as client:
                    response = await client.post(self.webhook_url, json=payload)

                    if response.status_code == 200:
                        logger.info("Webhook delivered")
                        return True

            except Exception as e:
                logger.warning(f"Webhook retry {attempt+1} failed: {e}")

            await asyncio.sleep(backoff)
            backoff *= 2

        logger.error("Webhook permanently failed")
        return False
