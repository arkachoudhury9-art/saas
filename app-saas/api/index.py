import os
from collections.abc import Iterator
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi_clerk_auth import (
    ClerkConfig,
    ClerkHTTPBearer,
    HTTPAuthorizationCredentials,
)
from openai import OpenAI, Stream
from openai.types.chat import ChatCompletionChunk, ChatCompletionMessageParam

load_dotenv()

clerk_config = ClerkConfig(
    jwks_url=os.getenv("CLERK_JWKS_URL"),
)
clerk_guard = ClerkHTTPBearer(clerk_config)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api")
def read_root(creds: Annotated[HTTPAuthorizationCredentials, Depends(clerk_guard)]):
    user_id = creds.decoded["sub"]
    client = OpenAI()
    prompt: list[ChatCompletionMessageParam] = [
        {"role": "user", "content": "Create new business idea for ai agent"}
    ]
    response: Stream[ChatCompletionChunk] = client.chat.completions.create(
        model="gpt-5.4-mini",
        messages=prompt,
        stream=True,
    )

    def stream_response() -> Iterator[str]:
        for chunk in response:
            content = chunk.choices[0].delta.content
            if content is not None:
                for line in content.split("\n"):
                    yield f"data: {line}\n"
                yield "\n"

    return StreamingResponse(stream_response(), media_type="text/event-stream")
