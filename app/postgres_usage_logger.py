from app.usage_logger import UsageLogger
import psycopg2

import logging

class PostgresUsageLogger(UsageLogger):
    def __init__(self, db_connection_string: str):
        """
        Inicializa o logger com a string de conexão do PostgreSQL.
        """
        self.conn_str = db_connection_string

    def save(self, user_id: str, session_id: str, model_name: str, 
             prompt_tokens: int, completion_tokens: int, total_tokens: int) -> None:
        
        query = """
            INSERT INTO llm_usage_logs 
            (user_id, session_id, model_name, prompt_tokens, completion_tokens, total_tokens)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        try:
            # Abre conexão pontual (ou utilize um pool de conexões em produção)
            with psycopg2.connect(self.conn_str) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        query, 
                        (user_id, session_id, model_name, prompt_tokens, completion_tokens, total_tokens)
                    )
                conn.commit()
                logging.info(f"[PostgresLogger] Log salvo com sucesso para o usuário {user_id}.")
        except Exception as e:
            # Em produção, trate o erro adequadamente (ex: log de sistema, fila de retry)
            logging.info(f"[PostgresLogger Error] Falha ao salvar no banco: {e}")