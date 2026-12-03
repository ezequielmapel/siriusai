from typing import Union

import tiktoken
import logging

class TokenBudget:
    def __init__(self, max_tokens: int = 4000, model_name: str = "gpt-4o"):
        """
        Inicializa o gerenciador de orçamento de tokens.
        
        Args:
            max_tokens (int): Limite máximo de tokens permitidos.
            model_name (str): Nome do modelo LLM para carregar o tokenizer correto.
        """
        self.max_tokens = max_tokens
        self.model_name = model_name
        self.used_tokens = 0
        
        # Carrega o codificador adequado para o modelo
        try:
            self.encoding = tiktoken.encoding_for_model(model_name)
        except Exception:
            # Fallback seguro caso o modelo seja customizado ou não mapeado
            self.encoding = tiktoken.get_encoding("cl100k_base")

    def count_tokens(self, text: str) -> int:
        """Estima o número exato de tokens de um texto."""
        if not text:
            return 0
        return len(self.encoding.encode(text))

    def add_tokens(self, text_or_count: Union[str, int]) -> int:
        """
        Incrementa o contador de tokens usados.
        Aceita tanto uma string (calculando automaticamente) quanto um int direto.
        """
        count = self.count_tokens(text_or_count) if isinstance(text_or_count, str) else text_or_count
        self.used_tokens += count
        return self.used_tokens

    def check_budget(self, text_or_count: Union[str, int]) -> bool:
        """
        Verifica se a inclusão de novos tokens ultrapassará o limite máximo.
        Retorna True se couber no orçamento, False caso contrário.
        """
        logging.info("Enter [TokenBudget.check_budget]")
        count = self.count_tokens(text_or_count) if isinstance(text_or_count, str) else text_or_count
        logging.info (f" - Count: {count}")
        return (self.used_tokens + count) <= self.max_tokens

    def get_remaining_budget(self) -> int:
        """Retorna a quantidade de tokens restantes disponíveis."""
        return max(0, self.max_tokens - self.used_tokens)

    def reset(self):
        """Reseta o contador de tokens para uma nova requisição."""
        self.used_tokens = 0