
from dotenv import load_dotenv

from app.config import get_settings
from app.models import ChatRequest
from app.rag_facade import RagFacade
from main import format_agent_result

load_dotenv()

def main():
    settings = get_settings()
    r = RagFacade(settings)
    
    result = r.invoke(ChatRequest(message="Teste API RAG facade"))
    
    formatted = format_agent_result(
                        result,
                        elapsed_ms=100,
                        default_model="local",
                    )


if __name__ == '__main__':
    main()