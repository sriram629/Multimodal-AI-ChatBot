import os
import asyncio
import uuid
import httpx
import random
import urllib.parse
import re
import logging
from datetime import datetime, timezone
from ddgs import DDGS

logger = logging.getLogger(__name__)

async def search_google_serper(query: str):
    url = "https://google.serper.dev/search"
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return []
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json={"q": query}, headers=headers, timeout=10.0)
            response.raise_for_status()
            data = response.json()
        results = data.get("organic", [])[:3]
        return [(r.get("title"), r.get("snippet"), r.get("link")) for r in results]
    except Exception:
        logger.warning("Serper search unavailable")
        return []

async def search_ddg_async(query: str):
    def _search():
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=3))
    try:
        results = await asyncio.to_thread(_search)
        return [(r.get("title"), r.get("body"), r.get("href")) for r in results]
    except Exception:
        logger.warning("DuckDuckGo search unavailable")
        return []

async def search_web_consensus(query: str):
    google_res, ddg_res = await asyncio.gather(
        asyncio.wait_for(search_google_serper(query), 11),
        asyncio.wait_for(search_ddg_async(query), 11),
        return_exceptions=True
    )
    results = []
    seen = set()
    for group in (google_res, ddg_res):
        if not isinstance(group, list):
            continue
        for title, snippet, url in group:
            if not isinstance(url, str) or len(url) > 2000 or re.search(r"[\s<>]", url):
                continue
            try:
                parsed = urllib.parse.urlparse(url)
                hostname = parsed.hostname
            except ValueError:
                continue
            if parsed.scheme not in ("https", "http") or not hostname or url in seen:
                continue
            seen.add(url)
            title = " ".join(str(title or "Source").split())[:200]
            snippet = " ".join(str(snippet or "").split())[:1000]
            results.append(f"- {title}: {snippet} (Source: {url})")
    if not results:
        raise RuntimeError("No web search results available")
    return "\n".join(results)


def spot_price_pair(query: str):
    match = re.fullmatch(
        r"\s*(?:what(?:'s| is)\s+(?:the\s+)?)?(?:current\s+|latest\s+|live\s+)?"
        r"(?:(?:price|value)\s+of\s+)?(bitcoin|btc|ethereum|eth)"
        r"(?:\s+(?:price|value))?(?:\s+(?:today|now|right now))?"
        r"(?:\s+(?:in|in us|in british)\s+(usd|eur|gbp|dollars|euros|pounds))?\s*[?!.]*\s*",
        query, re.IGNORECASE,
    )
    if not match or not re.search(r"\b(price|value)\b", query, re.IGNORECASE):
        return None
    coin = {"bitcoin": "BTC", "btc": "BTC", "ethereum": "ETH", "eth": "ETH"}[match[1].lower()]
    currency = {"usd": "USD", "dollars": "USD", "eur": "EUR", "euros": "EUR",
                "gbp": "GBP", "pounds": "GBP"}.get((match[2] or "usd").lower())
    return f"{coin}-{currency}"


async def get_spot_price(pair: str):
    url = f"https://api.coinbase.com/v2/prices/{pair}/spot"
    async with httpx.AsyncClient(timeout=8) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()["data"]
    from decimal import Decimal
    amount = Decimal(data["amount"])
    if not amount.is_finite() or amount <= 0 or data["currency"] != pair.split("-")[1]:
        raise ValueError("Invalid spot price")
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"{pair.split('-')[0]} spot price is **{amount:,.2f} {data['currency']}** as of {timestamp}. [Source: Coinbase]({url})"

AI_HORDE_API_KEY = "0000000000"
BASE_URL = "https://stablehorde.net/api/v2"

HEADERS = {
    "apikey": AI_HORDE_API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Client-Agent": "MyChatbot:1.0 (free-image-tool)",
    "User-Agent": "MyChatbot/1.0",
}

def cloudflare_config():
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    return (account, token) if re.fullmatch(r"[a-fA-F0-9]{32}", account) and token else None


async def generate_cloudflare_image(prompt: str):
    config = cloudflare_config()
    if not config:
        raise ValueError("Cloudflare is not configured")
    account, token = config
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(url, headers={"Authorization": f"Bearer {token}"},
                                     json={"prompt": prompt[:2048], "steps": 4})
        response.raise_for_status()
        if response.content.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")):
            data = response.content
        else:
            payload = response.json()
            if payload.get("success") is False:
                raise ValueError("Cloudflare image generation failed")
            import base64
            result = payload.get("result")
            encoded = result.get("image") if isinstance(result, dict) else result
            data = base64.b64decode(encoded, validate=True)
    if len(data) > 4500000 or not data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")):
        raise ValueError("Invalid generated image")
    import base64
    mime = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
    encoded = base64.b64encode(data).decode("ascii")
    return f"![Generated Image](data:{mime};base64,{encoded})"


async def generate_image_tool(prompt: str) -> str | None:
    if cloudflare_config():
        try:
            return await generate_cloudflare_image(prompt)
        except Exception:
            logger.warning("Cloudflare image generation unavailable; trying AI Horde")
    return await generate_horde_image(prompt)


async def generate_horde_image(prompt: str) -> str | None:
    print("[AI-HORDE] Starting image generation")
    start_time = asyncio.get_event_loop().time()
    timeout_limit = 120  # Strict 2 minute limit

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            try:
                submit = await client.post(
                    f"{BASE_URL}/generate/async",
                    headers=HEADERS,
                    json={
                        "prompt": prompt,
                        "params": {
                            "width": 576,
                            "height": 576,
                            "steps": 20,
                            "sampler_name": "k_euler",
                        },
                    },
                )
                submit.raise_for_status()
                job_id = submit.json().get("id")
                if not job_id:
                    return "I am unable to start the image generation right now."
            except Exception as e:
                print(f"[AI-HORDE][ERROR] Submission failed: {e}")
                return "The image generation service is currently unavailable."

            while (asyncio.get_event_loop().time() - start_time) < timeout_limit:
                try:
                    status = await client.get(
                        f"{BASE_URL}/generate/status/{job_id}",
                        headers=HEADERS,
                    )

                    if status.status_code == 429:
                        await asyncio.sleep(10)
                        continue

                    status.raise_for_status()
                    data = status.json()

                    if data.get("done"):
                        generations = data.get("generations", [])
                        if generations and generations[0].get("img"):
                            image_url = generations[0].get("img")
                            return f"![Generated Image]({image_url})"
                        return "Generation complete, but no image was found."

                    await asyncio.sleep(5)

                except Exception as e:
                    print(f"[AI-HORDE][ERROR] Polling error: {e}")
                    await asyncio.sleep(5)

            return "Image generation timed out after 2 minutes. The queue is currently too long."

    except Exception as global_e:
        print(f"[CRITICAL ERROR] {global_e}")
        return "An unexpected error occurred during image generation."
