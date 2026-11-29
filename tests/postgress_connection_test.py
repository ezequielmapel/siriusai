import os
import psycopg2
from dotenv import load_dotenv
from pgvector.psycopg2 import register_vector

# Carrega variáveis de ambiente (se usar um arquivo .env)
load_dotenv()

# Defina suas credenciais diretamente ou via variáveis de ambiente
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5433")
DB_NAME = os.getenv("DB_NAME", "vectordb")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "password")

try:
    # 1. Tenta estabelecer a conexão com o PostgreSQL
    connection = psycopg2.connect("postgresql://postgres:GIZu2YhXayOrZe9E@db.hwxwduvidognlgicnjku.supabase.co:5432/postgres")
    
    print("Sucesso! Conexão com o PostgreSQL estabelecida com êxito.")

    # 2. Cria um cursor para executar comandos SQL
    cursor = connection.cursor()

    # 3. Garante que a extensão 'vector' está ativa no banco de dados
    cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    connection.commit()
    print("Extensão 'pgvector' verificada/ativada com sucesso.")

    # 4. Registra o adaptador do vector para o psycopg2
    register_vector(connection)

    # 5. Testa uma query simples utilizando vetores
    cursor.execute("SELECT version();")
    db_version = cursor.fetchone()
    print(f"Versão do Banco de Dados: {db_version[0]}")

    # Fecha o cursor e a conexão adequadamente
    cursor.close()
    connection.close()
    print("Conexão fechada com segurança.")

except Exception as error:
    print(f"Erro ao conectar ou testar o pgvector: {error}")