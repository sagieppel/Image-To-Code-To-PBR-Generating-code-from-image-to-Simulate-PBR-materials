import base64
import json
import socket
from pathlib import Path
from time import sleep
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


IMAGE_MEDIA_TYPES = {
    ".gif": "image/gif",
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


class OpenRouterDNSFailure(ConnectionError):
    """The OpenRouter connection failed during hostname resolution."""


def query_openrouter(
    image: str | Path,
    text_query: str,
    api_key: str,
    model_name: str,
    *,
    timeout: float = 12000.0,
) -> dict[str, Any]:
    """Send an image and prompt to OpenRouter and return the model's JSON object.

    The image can be a local file path, an HTTP(S) URL, or an image data URL.
    Use a model that supports image input and JSON output.
    """
    image_url = str(image)
    if not image_url.startswith(("https://", "http://", "data:image/")):
        path = Path(image)
        media_type = IMAGE_MEDIA_TYPES.get(path.suffix.lower())
        if media_type is None:
            raise ValueError("Use a JPEG, PNG, WebP, or GIF image file.")
        encoded_image = base64.b64encode(path.read_bytes()).decode("ascii")
        image_url = f"data:{media_type};base64,{encoded_image}"

    payload = {
        "model": model_name,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Respond with a valid JSON object."},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": text_query},
                    {"type": "image_url", "image_url": {"url": image_url}},
                ],
            },
        ],
    }
    request = Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=timeout) as response:
                completion = json.load(response)
            break
        except URLError as exc:
            if not isinstance(exc.reason, socket.gaierror):
                raise
            if exc.reason.errno != socket.EAI_AGAIN or attempt == 2:
                raise OpenRouterDNSFailure(
                    f"DNS lookup failed while connecting to openrouter.ai ({exc.reason.strerror}). "
                    "Check DNS in the environment running this script, including any HTTPS proxy."
                ) from exc
            sleep(2**attempt)

    try:
        content = completion["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("OpenRouter returned no completion content.") from exc

    try:
        result = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("The OpenRouter model did not return valid JSON.") from exc
    if not isinstance(result, dict):
        raise ValueError("The OpenRouter model must return a JSON object.")
    return result
