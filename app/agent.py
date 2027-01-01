from langsmith import traceable

from app.log_mem import log_mem
from app.budget_llm import BudgetLLM
from app.config import Settings
from app.token_budget import TokenBudget
from app.postgres_usage_logger import PostgresUsageLogger


from typing import Annotated, TypedDict
from langchain_core.documents import Document
from langchain_core.messages import AnyMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector
from langchain_openai import OpenAIEmbeddings

import operator

import logging

# 1. Estado do grafo: guarda as mensagens e os documentos recuperados
class RagState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    context: list[Document]
    total_tokens_used: Annotated[int, operator.add]

class Agent:
    
    def __init__(self, settings: Settings, llm):
        self.settings = settings
        self.llm = llm
        self.rag = None
        self.retriever = None
        self.embeddings = None
        self.retriever = None
        
        self.set_embedding_model()
        self.set_retriever()
        
    def set_embedding_model(self):
        log_mem(f"[Agent] Before loading Embedding {self.settings.embedding_model}")
            
        if self.settings.is_production:
            self.embeddings = OpenAIEmbeddings(model=self.settings.embedding_model)
        else:
            self.embeddings = HuggingFaceEmbeddings(model_name = self.settings.embedding_model)
        log_mem("[Agent] After loading Embedding")
        
    def set_retriever(self):
        self.retriever = PGVector(embeddings=self.embeddings,
                                    connection= self.settings.postgres_connection,
                                    collection_name=self.settings.collection_name)
        log_mem("[Agent] After loading Retriever")
    
    # 2. Passo 1: Busca obrigatória no Vector Store
    def retrieve(self, state: RagState):
        logging.info("Enter [Agent.retrieve]")
        logging.info(f"- State: {state}")
        ultima_pergunta = state["messages"][-1].content
        
        # Executa a busca diretamente no seu vector store
        all_docs = self.retriever.similarity_search_with_score(ultima_pergunta, k=6)
        logging.info(f"6 docs similarity: {all_docs}")
        
        
        # Get based on the threshold
        #docs = [d for d in all_docs if d[1] >= self.settings.similarity_threshold]
        #logging.info(f"docs after ranking: {all_docs}")
        
        return {"context": all_docs}
    
    # 3. Passo 2: Entrega o resultado do Vector Store ao LLM
    @traceable(name="teste_traceable", run_type="llm")
    def generate(self, state: RagState):
        logging.info("Enter [Agent.generate]")
        
        messages_resume = "".join(f"[Msg: {m.content[:100]}]\n" for m in state["messages"])
        simple_state = {"total_tokens_used": state["total_tokens_used"], "message" : messages_resume}
        
        logging.info(f"- State: {simple_state}")
        
        logging.info(" - Documents:")
        for doc in state["context"]:
            logging.info(f"doc: {doc[0].metadata}") 
                
        
        # Formata os trechos encontrados
        contexto_formatado = "\n\n".join(
            f"[Fonte: {doc[0].metadata.get('source', 'desconhecida')}]\n{doc[0].page_content}"
            for doc in state["context"]
        )
        
        prompt_sistema = SystemMessage(
            content=(
                "Você é um assistente técnico restrito à base de documentos fornecida. "
                "Sua ÚNICA fonte de verdade é o conteúdo dentro da tag <contexto>.\n\n"
                
                "REGRAS INVIOLÁVEIS (PRIORIDADE MÁXIMA):\n"
                "1. REGRA DE ABSTENÇÃO: Se a resposta para a pergunta do usuário NÃO estiver explicitamente descrita dentro de <contexto>, "
                "você está PROIBIDO de usar seu conhecimento prévio, dar exemplos genéricos ou resposta geral, fazer suposições ou tentar ajudar por conta própria. "
                "Nesses casos, responda EXATAMENTE e APENAS: "
                "'Não encontrei informações sobre isso nos documentos disponíveis.'\n"
                "2. VERIFICAÇÃO DE RELEVÂNCIA: Antes de escrever qualquer palavra, verifique se os trechos em <contexto> realmente tratam do assunto perguntado. "
                "Se os documentos falarem de outro tema, aplique imediatamente a Regra de Abstenção.\n"
                "3. COMPLETEZA: Se a informação existir no contexto e mencionar múltiplos componentes, partes, requisitos ou etapas, liste todos eles sem resumir.\n"
                "4. AGNOSTICISMO DE FORMATO: Extraia informações de tabelas, listas ou textos corridos mantendo suas relações.\n"
                "5. CONTEÚDO VISUAL: Ignore menções a figuras, imagens ou diagramas (ex: 'como visto na figura').\n"
                "\n\n"
                
                "<contexto>\n"
                f"{contexto_formatado}\n"
                "</contexto>"
            )
        )
        
        logging.info("Prompt e messages")
        logging.info([prompt_sistema, *state["messages"]]);
        
        # Envia o contexto + histórico de mensagens para o LLM
        resultado = self.llm.invoke([prompt_sistema, *state["messages"]])
        logging.info(f"- Result: {resultado}")
        
        tokens = resultado.usage_metadata.get("total_tokens", 0)
        
        return {"messages": [resultado], "total_tokens_used": tokens}
        
        # logging.info(f"Size contexto: {len(prompt_sistema.content)}")
        
        # somatorio = 0
        # for m in state["messages"]:
        #     somatorio += len(m.content)
            
        # logging.info(f"Size messages: {somatorio}")
        
        
        
        #return {"messages": [], "total_token_used": 0}

    
    def set_llm(self):
        if self.llm != None:
            return
        if self.settings.is_production:
            self.llm = ChatOpenAI(model=self.settings.open_ai_model, api_key=self.settings.openai_api_key, temperature=0.2) 
        else:
            self.llm = ChatOllama(model=self.settings.ollama_model_name, temperature=0.0, num_predict=2048)
        
