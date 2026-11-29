from app.config import get_settings
from app.rag_facade import RagFacade

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from langsmith import traceable
from dotenv import load_dotenv

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     global security, cache, agent
    
#     settings = get_settings()
    
#     # Initialize components
#     rag_facade = RagFacade(settings=settings)
    
#     yield
    
print("Init settings")
settings = get_settings()

# Initialize components
print("[RagFacade]")
rag_facade = RagFacade(settings=settings)

resposta = rag_facade.invoke(
    user_input="Quais são os documentos necessários para abrir uma conta?",
    thread_id="sessao_cliente_42",
)

print("FIM RAG")