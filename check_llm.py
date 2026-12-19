import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


PROJECT_ROOT = Path(__file__).resolve().parent


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        raise RuntimeError(
            "NVIDIA_API_KEY is missing. Add it to the ignored project .env "
            "file; do not paste it into chat."
        )

    client = OpenAI(
        api_key=api_key,
        base_url="https://integrate.api.nvidia.com/v1",
        timeout=180.0,
        max_retries=0,
    )
    response_stream = client.chat.completions.create(
        model=os.environ.get("NVIDIA_MODEL", "moonshotai/kimi-k3.1-pro"),
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly: NVIDIA_OK",
            }
        ],
        extra_body={"reasoning_effort": "low"},
        max_tokens=128,
        temperature=0,
        stream=True,
    )

    content_parts = []
    for chunk in response_stream:
        if chunk.choices and isinstance(chunk.choices[0].delta.content, str):
            content_parts.append(chunk.choices[0].delta.content)
    content = "".join(content_parts)
    if not content:
        raise RuntimeError("NVIDIA returned an empty smoke-check response.")
    print("NVIDIA LLM check:", content)


if __name__ == "__main__":
    main()
