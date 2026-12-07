
from app.log_mem import log_mem

log_mem("[RagFacade] Checking before imports")

from app.guard import SecureRAGPipeline
from app.budget_llm import BudgetLLM
from app.models import ChatRequest
from app.security_pipeline import SecurityPipeline
from app.agent import Agent
from app.cache import ResponseCache
from app.token_budget import TokenBudget
from app.postgres_usage_logger import PostgresUsageLogger

from app.graph_pipeline_state import PipelineState
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from langsmith import traceable

import logging

log_mem("[RagFacade] after imports")


class RagFacade:
    def __init__(self, settings):
        log_mem("[RagFacade] Begginig constructor")
        self.settings = settings
        self.llm = self._instantiate_model()
        self.guard_llm = self._instantiate_model()
        
        self.budget = BudgetLLM(token_budget=TokenBudget())
        log_mem("[RagFacade] After Budget")
        self.workflow = StateGraph(PipelineState)
        log_mem("[RagFacade] After StateGraph")
        self.agent = Agent(settings, self.llm)
        self.cache = ResponseCache(ttl_seconds=5)
        log_mem("[RagFacade] After loading Agent")
        #self.checkpointer = InMemorySaver() # TODO:// Change for PRD
        
        self.guard = SecureRAGPipeline(guard_llm=self.guard_llm, workflow=self.workflow, budget_llm=self.budget)
        self.security_pipeline = SecurityPipeline()
        
        self.graph = self._build_graph()
        log_mem("[RagFacade] End Constructor")

        
    def _instantiate_model(self):
        logging.info("In [RagFacade._instantiate_model]")
        logging.info(f"- Is Production: {self.settings.is_production};")
        
        if self.settings.is_production:
            logging.info(f"- LLM {self.settings.open_ai_model}")
            return ChatOpenAI(model=self.settings.open_ai_model, api_key=self.settings.openai_api_key,temperature=0.2) 
        else:
            logging.info(f"- LLM {self.settings.ollama_model_name}")
            return ChatOllama(model=self.settings.ollama_model_name, temperature=0.0, num_predict=2048)
    
    def _build_graph(self):
        logging.info("In [RagFacade._build_graph]")
        # 1. Registro dos nós
        self.workflow.add_node("pre_security", self.security_pipeline.pre_security_node)
        self.workflow.add_node("guard_llm", self.guard.node)
        self.workflow.add_node("cache", self.cache.node)
        self.workflow.add_node("retrieve", self.agent.retrieve)
        self.workflow.add_node("generate", self.agent.generate)
        
         # 2. Fluxo: Start -> Pre-Security (Custo Zero) -> GuardLLM -> Cache (not in cache) -> Retrieve -> Generate -> End
         #                                                             Cache (in cache)     -> End
        self.workflow.add_edge(START, "pre_security")
        
        self.workflow.add_conditional_edges(
            "pre_security",
            self.security_pipeline.route,
            {"safe": "cache", "unsafe": END, "unsuficient_token_budget": END},
        )     
        
        # Ignoring guard_llm for now
        self.workflow.add_conditional_edges(
            "guard_llm",
            self.guard.route,
            {"safe": "cache", "unsafe": END, "unsuficient_token_budget": END},
        )
        
        self.workflow.add_conditional_edges(
            "cache",
            self.cache.route,
            {"not_in_cache": "retrieve", "in_cache": END}
        )
                
        
        self.workflow.add_edge("retrieve", "generate")
        self.workflow.add_edge("generate", END)

        return self.workflow.compile()
    
    @traceable(run_type="llm", name="rag_facade")
    def invoke(self, request: ChatRequest) -> dict:
        logging.info("Init [RagFacade.invoke]")
        config = {"configurable": {"thread_id": request.thread_id}}
         
        initial_state = {
            "messages": [{"role": "user", "content": request.message}],
            "context": [],
            "is_safe": False,
            "is_token_suficient": False,
            "in_cache": False,
            "total_tokens_used": 0,
        }

        final_state = self.graph.invoke(initial_state, config=config)
        
        logging.info("final state")
        #logging.info(f" - final_state: {final_state}")
        
        tokens = final_state["total_tokens_used"]
        self.budget.add_tokens(tokens)
        
        logging.info(f" - real budget: {self.budget.get_tokens()}")
        
        return final_state
        
        