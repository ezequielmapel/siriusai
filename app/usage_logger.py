from abc import ABC, abstractmethod
from typing import Dict, Any

class UsageLogger(ABC):
    """
    Interface (Classe Abstrata) para serviços de log e persistência de uso de tokens.
    Qualquer adaptador de banco de dados deve herdar desta classe e implementar o método save.
    """
    
    @abstractmethod
    def save(self, user_id: str, session_id: str, model_name: str, 
             prompt_tokens: int, completion_tokens: int, total_tokens: int) -> None:
        """
        Método obrigatório que realiza a persistência dos dados de uso.
        """
        pass