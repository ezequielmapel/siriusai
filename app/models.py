from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    """Incoming chat requests"""
    
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Mensagem do usuário para o agente"
    )
    
    thread_id: str = Field(
        default="default",
        description="Identificador da thread de conversação"
    )
    
    # Adições úteis para Chat/RAG:
    user_id: Optional[str] = Field(
        default=None,
        description="Identificador único do usuário para controle de quota e billing"
    )
    temperature: Optional[float] = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Controla a criatividade da resposta da LLM"
    )
    stream: bool = Field(
        default=False,
        description="Define se a resposta deve ser enviada via Server-Sent Events (streaming)"
    )


class SourceDocument(BaseModel):
    """Metadados dos documentos recuperados na base vetorial (RAG)"""
    title: str = Field(description="Título ou nome do arquivo de origem")
    source_url_or_path: Optional[str] = Field(default=None, description="Caminho ou URL do documento")
    page: Optional[int] = Field(default=None, description="Número da página (se aplicável)")
    relevance_score: Optional[float] = Field(default=None, description="Score de similaridade da busca vetorial")


class ChatResponse(BaseModel):
    """Outgoing chat responses"""
    
    response: str = Field(description="Texto de resposta gerado pelo agente")
    thread_id: str = Field(description="Thread ID da conversação")
    model_used: str = Field(description="Nome do modelo LLM utilizado")
    cached: bool = Field(default=False, description="Indica se a resposta veio de cache")
    processing_time_ms: float = Field(description="Tempo de processamento da requisição em milissegundos")
    
    # Timestamp corrigido e padronizado com UTC
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Momento em que a resposta foi gerada"
    )
    
    # Adições cruciais para RAG e Auditoria:
    tokens_used: Optional[Dict[str, int]] = Field(
        default=None,
        description="Contagem detalhada: prompt_tokens, completion_tokens, total_tokens"
    )
    
    source_documents: Optional[List[SourceDocument]] = Field(
        default=None,
        description="Lista de documentos de referência utilizados para construir a resposta (RAG)"
    )
    
class HealthResponse(BaseModel):
    """Resposta de verificação de Health."""
    status: str = "healthy"
    environment: str
    version: str = "1.0.0"
    checks: dict = {}
    
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

class MetricsResponse(BaseModel):
    """Métricas consolidadas de uso e desempenho da aplicação RAG/LLM"""
    
    period_start: datetime = Field(
        description="Início do período analisado (UTC)"
    )
    period_end: datetime = Field(
        description="Fim do período analisado (UTC)"
    )
    
    # Métricas de Requisições
    total_requests: int = Field(
        default=0,
        description="Número total de requisições processadas no período"
    )
    successful_requests: int = Field(
        default=0,
        description="Total de requisições concluídas com sucesso"
    )
    failed_requests: int = Field(
        default=0,
        description="Total de requisições que resultaram em erro (ex: estouro de budget, timeout, falha na LLM)"
    )
    error_rate_percentage: float = Field(
        default=0.0,
        description="Taxa de erro em porcentagem (%)"
    )

    # Métricas de Consumo de Tokens
    total_prompt_tokens: int = Field(
        default=0,
        description="Soma total de tokens enviados como entrada (prompt/contexto)"
    )
    total_completion_tokens: int = Field(
        default=0,
        description="Soma total de tokens gerados nas respostas (completion)"
    )
    grand_total_tokens: int = Field(
        default=0,
        description="Soma global de tokens consumidos (prompt + completion)"
    )

    # Métricas de Latência e Performance
    average_latency_ms: float = Field(
        default=0.0,
        description="Latência média por requisição em milissegundos"
    )
    p95_latency_ms: float = Field(
        default=0.0,
        description="Latência no percentil 95 (P95) em milissegundos"
    )
    max_latency_ms: float = Field(
        default=0.0,
        description="Maior tempo de resposta registrado no período"
    )

    # Métricas de Negócio / Custo (Opcional, mas altamente recomendado)
    estimated_total_cost_usd: float = Field(
        default=0.0,
        description="Custo total estimado em dólares baseado no consumo de tokens e modelos utilizados"
    )

    # Metadados adicionais úteis
    models_breakdown: Optional[Dict[str, int]] = Field(
        default=None,
        description="Distribuição do uso de tokens ou requisições por modelo (ex: {'gpt-4o': 1500, 'gpt-4o-mini': 450})"
    )
    
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Momento em que o relatório de métricas foi gerado"
    )
    

class ErrorResponse(BaseModel):
    """Default error response"""
    error: str
    detail: str | None
    request_id: str | None