from contextlib import asynccontextmanager
import time

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.models import ChatRequest, ChatResponse
from app.rag_facade import RagFacade

load_dotenv()

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicializa a fachada RAG e demais dependências no ciclo de vida da aplicação
    app.state.agent = RagFacade(settings=settings)
    yield
    # Encerramento/limpeza de recursos, se necessário


app = FastAPI(title="RAG Agent API", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
@limiter.limit(settings.rate_limit)
async def chat(request: Request, body: ChatRequest):
    start_time = time.perf_counter()

    try:
        agent = request.app.state.agent
        result = agent.invoke(body)
        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Ajuste os campos conforme o retorno real do seu RagFacade.invoke(body)
        if isinstance(result, ChatResponse):
            return result

        return ChatResponse(
            response=result.get("response", str(result)),
            thread_id=body.thread_id,
            model_used=result.get("model_used", settings.model_name),
            cached=result.get("cached", False),
            processing_time_ms=round(elapsed_ms, 2),
            tokens_used=result.get("tokens_used"),
            source_documents=result.get("source_documents"),
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao processar requisição: {exc}",
        ) from exc