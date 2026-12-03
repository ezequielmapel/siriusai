import logging
import time
import uuid
import streamlit as st
from dotenv import load_dotenv

from app.config import get_settings
from app.models import ChatRequest
from app.rag_facade import RagFacade


load_dotenv()

st.set_page_config(page_title="RAG Agent", page_icon="💬", layout="wide")


@st.cache_resource
def init_resources():
    """Inicializa configurações e a fachada RAG apenas uma vez."""
    settings = get_settings()
    agent = RagFacade(settings=settings)
    return settings, agent


def init_session_state():
    """Inicializa variáveis de estado por sessão/usuário no Streamlit."""
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "total_tokens_session" not in st.session_state:
        st.session_state.total_tokens_session = 0


def format_agent_result(result, elapsed_ms: float, default_model: str) -> dict:
    """Normaliza o retorno de agent.invoke para exibição na UI."""
    if hasattr(result, "model_dump"):
        data = result.model_dump()
    elif isinstance(result, dict):
        data = result
    else:
        data = {"response": str(result)}
    
    logging.info("Getting messages content")
    if "messages" in data and len(data["messages"]) > 0:
        message = data["messages"][-1].content

    logging.info("End - Getting messages content")
    return {
        "content": str(message),
        "model_used": data.get("model_used", default_model),
        "cached": data.get("cached", False),
        "processing_time_ms": data.get("processing_time_ms", round(elapsed_ms, 2)),
        "tokens_used": {"total_tokens": data.get("total_tokens_used")},
        "source_documents": data.get("source_documents"),
    }


def main():
    settings, agent = init_resources()
    init_session_state()

    # Barra lateral com controles de sessão e rastreabilidade
    with st.sidebar:
        st.header("Configurações da Sessão")
        user_id = st.text_input("User ID", value="user_default")
        st.text_input("Thread ID", value=st.session_state.thread_id, disabled=True)
        temperature = st.slider("Temperature", min_value=0.0, max_value=2.0, value=0.7, step=0.1)

        st.divider()
        st.metric("Tokens na Sessão", st.session_state.total_tokens_session)

        if st.button("Nova Conversa", use_container_width=True):
            st.session_state.messages = []
            st.session_state.thread_id = f"thread_{uuid.uuid4().hex[:8]}"
            st.session_state.total_tokens_session = 0
            st.rerun()

    st.title("Assistente RAG")

    # Renderiza histórico anterior
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

            if msg["role"] == "assistant":
                meta_parts = []
                if msg.get("model_used"):
                    meta_parts.append(f"Modelo: `{msg['model_used']}`")
                if msg.get("processing_time_ms") is not None:
                    meta_parts.append(f"Tempo: `{msg['processing_time_ms']} ms`")
                if msg.get("cached"):
                    meta_parts.append("`Cache hit`")
                if meta_parts:
                    st.caption(" | ".join(meta_parts))

                sources = msg.get("source_documents") or []
                if sources:
                    with st.expander("Fontes consultadas (RAG)"):
                        for idx, src in enumerate(sources, start=1):
                            title = src.get("title") if isinstance(src, dict) else getattr(src, "title", f"Fonte {idx}")
                            page = src.get("page") if isinstance(src, dict) else getattr(src, "page", None)
                            st.write(f"**{idx}. {title}**" + (f" (pág. {page})" if page else ""))

    # Campo de entrada do chat
    prompt = st.chat_input("Digite sua pergunta sobre os documentos...")
    if not prompt:
        return

    # Exibe mensagem do usuário imediatamente
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Executa o agente e exibe resposta
    with st.chat_message("assistant"):
        with st.spinner("Consultando documentos e gerando resposta..."):
            start_time = time.perf_counter()
            try:
                # Se quiser aplicar InputSanitizer / PIIDetector antes, faça aqui
                request_payload = ChatRequest(
                    message=prompt,
                    thread_id=st.session_state.thread_id,
                    user_id=user_id,
                    temperature=temperature,
                    stream=False,
                )

                raw_result = agent.invoke(request_payload)
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                formatted = format_agent_result(
                    raw_result,
                    elapsed_ms=elapsed_ms,
                    default_model=getattr(settings, "model_name", "gpt-4o-mini"),
                )

                logging.info(f"Formatted : {formatted}")
                st.markdown(formatted["content"])

                # Atualiza contador visual de tokens da sessão, se disponível
                tokens_info = formatted.get("tokens_used") or {}
                total_req_tokens = tokens_info.get("total_tokens", 0)
                if isinstance(total_req_tokens, int):
                    st.session_state.total_tokens_session += total_req_tokens

                assistant_msg = {
                    "role": "assistant",
                    "content": formatted["content"],
                    "model_used": formatted["model_used"],
                    "cached": formatted["cached"],
                    "processing_time_ms": formatted["processing_time_ms"],
                    "source_documents": formatted["source_documents"],
                }
                st.session_state.messages.append(assistant_msg)
                st.rerun()

            except Exception as exc:
                error_text = f"Erro ao processar a solicitação: {exc}"
                st.error(error_text)
                st.session_state.messages.append({"role": "assistant", "content": error_text})


if __name__ == "__main__":
    main()