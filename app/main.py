import os
import threading
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from huggingface_hub import hf_hub_download
from llama_cpp import Llama
from pydantic import BaseModel, Field, StrictFloat, StrictInt, StrictStr, field_validator

from app.config import GGUF_FILENAME, HF_REPO_ID, SYSTEM_PROMPT

BASE_MODEL = "unsloth/Llama-3.2-3B-Instruct"

# room for a 2000 character question (worst case, many tokens) plus 512 new tokens
CONTEXT_SIZE = 8192

llm = None
# llama.cpp can't run two generations on the same model at once
llm_lock = threading.Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global llm
    if "YOUR_HF_USERNAME" in HF_REPO_ID:
        raise RuntimeError("Set HF_REPO_ID in app/config.py first")
    path = hf_hub_download(repo_id=HF_REPO_ID, filename=GGUF_FILENAME)
    llm = Llama(model_path=path, n_ctx=CONTEXT_SIZE, n_threads=os.cpu_count(), verbose=False)
    yield
    llm = None


app = FastAPI(title="Talk Like Elon", lifespan=lifespan)

# the UI is served from a different origin than the API
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ChatRequest(BaseModel):
    question: StrictStr = Field(min_length=1, max_length=2000)
    max_new_tokens: StrictInt = Field(256, ge=1, le=512)
    temperature: StrictFloat = Field(0.7, ge=0, le=1.5)
    seed: Optional[StrictInt] = None

    @field_validator("question")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("question must not be empty")
        return value


class ChatResponse(BaseModel):
    answer: str
    latency_ms: int


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError):
    # leave out the raw input: values like NaN can't be written back as JSON
    errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": HF_REPO_ID,
        "base_model": BASE_MODEL,
        "quantization": "Q4_K_M",
    }


# a normal "def" so FastAPI runs it in a thread and /health stays responsive
@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    start = time.perf_counter()
    seed = None if req.seed is None else req.seed & 0x7FFFFFFF
    with llm_lock:
        result = llm.create_chat_completion(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": req.question},
            ],
            max_tokens=req.max_new_tokens,
            temperature=req.temperature,
            seed=seed,
            repeat_penalty=1.05,  # same value used during evaluation
        )
    answer = result["choices"][0]["message"]["content"].strip()
    latency = int((time.perf_counter() - start) * 1000)
    return ChatResponse(answer=answer, latency_ms=latency)
