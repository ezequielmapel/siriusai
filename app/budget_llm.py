from typing import Union, List, Dict, Any
from app.token_budget import TokenBudget
from app.usage_logger import UsageLogger
from langsmith import traceable

import logging

class TokenBudgetExceededError(Exception):
    """Exceção personalizada lançada quando o orçamento de tokens é estourado."""
    pass

class BudgetLLM:
    def __init__(self, token_budget: TokenBudget, usage_logger: UsageLogger = None):
        """
        Classe para controle de orçamento
        
        Args:
            token_budget: Instância da classe TokenBudget.
        """
        self.budget = token_budget
        self.usage_logger = usage_logger
        self._prompt_tokens = None
        

    def _extract_text(self, messages_or_prompt: Union[str, List[Dict[str, str]]]) -> str:
        """Converte diferentes formatos de entrada (string ou lista de mensagens) em texto para contagem."""
        if isinstance(messages_or_prompt, list):
            # Suporta formato de chat (ex: [{'role': 'user', 'content': 'Olá'}])
            return "".join([m.get("content", "") for m in messages_or_prompt])
        return str(messages_or_prompt)
    
    def add_tokens(self, tokens):
        logging.info("Enter [BudgetLLM.add_tokens]")
        logging.info(f" - Tokens add: {tokens}")
        self.budget.add_tokens(tokens)
    
    def get_tokens(self):
        return self.budget.used_tokens
        
    def check_budget(self, messages_or_prompt):
        logging.info("Init [BudgetLLM.check_budget]")
        logging.info (f" - Checking budget for message: {messages_or_prompt}")
        text_input = self._extract_text(messages_or_prompt)
        logging.info (f" - Text Input: {text_input}")
                
        if not self.budget.check_budget(text_input):
            logging.info(" - Error - token não suficiente")
            raise TokenBudgetExceededError(
                f"Orçamento de tokens excedido antes da chamada! "
                f"Disponível: {self.budget.get_remaining_budget()} tokens."
            )

    def check_budget_and_add_tokens(self, messages_or_prompt: Union[str, List[Dict[str, str]]]) -> Any:
        """
        Verifica o orçamento, envia a requisição para a LLM e atualiza os tokens usados (entrada).
        """
        self._prompt_tokens = None
        
        text_input = self._extract_text(messages_or_prompt)

        # 1. Verifica se o prompt de entrada cabe no orçamento restante
        self.check_budget(messages_or_prompt)

        # 2. Adiciona os tokens de entrada ao orçamento
        self._prompt_tokens = self.budget.count_tokens(text_input)
        self.budget.add_tokens(self._prompt_tokens)
    

    def response(self, response: any, config: any):
        # 4. Atualiza o orçamento com os tokens gerados na resposta (completion tokens)
        if hasattr(response, "usage") and response.usage:
            completion_tokens = response.usage.completion_tokens
            self.budget.add_tokens(completion_tokens)
            
        if self.usage_logger:
            total_tokens = self._prompt_tokens + completion_tokens
            self.usage_logger.save(
                user_id=config.user_id,
                session_id=config.session_id,
                model_name=self.budget.model_name,
                prompt_tokens=self._prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens
            )

        return response