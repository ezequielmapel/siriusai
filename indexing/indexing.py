from langchain_openai import OpenAIEmbeddings

from manipulate_file_status import get_non_converted_files, save_converted_files_history

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import MarkdownHeaderTextSplitter

from dotenv import load_dotenv
from pathlib import Path
from os.path import isfile, join
import os

load_dotenv()

SOURCE_DOCUMENTS_PATH = os.getenv('MARKDOWN_DOCUMENTS_PATH')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL')
POSTGRES_CONNECTION = os.getenv('POSTGRES_CONNECTION')
COLLECTION_NAME = os.getenv('COLLECTION_NAME')


def indexing():
    print("Reading files")
    onlyfiles = [f for f in os.listdir(SOURCE_DOCUMENTS_PATH) if isfile(join(SOURCE_DOCUMENTS_PATH, f))]
    
    curr, newfiles = get_non_converted_files(onlyfiles, 'converted_to_embeddings')
    
    print("Ingesting...")
    all_docs = ingest_docs(newfiles)
    print(all_docs)
    print("Persisting...")
    generate_embed_index(all_docs)
    
    print("Done.")
    
    curr['converted_to_embeddings']['files'].extend(newfiles)
    save_converted_files_history(curr)


def ingest_docs(source_documents):
    all_docs = []
    for source_doc in source_documents:
        print("-"*40)
        print(f"DOCUMENTO: {source_doc}")
        docs = md_to_chunks(SOURCE_DOCUMENTS_PATH + source_doc)
        all_docs = all_docs + docs
    return all_docs

def md_to_chunks(md_file):
    
    # 1. Define as regras de divisão baseadas na estrutura do Markdown
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on, strip_headers=False)

    # 2. Abre o arquivo
    with open(md_file, "r", encoding="utf-8") as f:
        
        # 3. Gera os chunks equivalentes aos headers
        docs = splitter.split_text(f.read())
        
        # Exemplo de saída
        for doc in docs:
            doc.metadata["source"] = md_file
        #     print(f"Conteúdo do Chunk:\n{doc.page_content[:100]}")
        #     print(f"Metadados Vinculados: {doc.metadata}")
        #     print("-" * 40)
    
    return docs

def generate_embed_index(docs):
    if EMBEDDING_MODEL == "text-embedding-3-small":
        embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    else:
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    
    postgres_conn = POSTGRES_CONNECTION

    if postgres_conn:
        db = create_index_postgres(docs, embeddings, postgres_conn)
    else:
        # You can add additional vector stores here
        raise EnvironmentError("No vector store environment variables found.")
    return db

def create_index_postgres(docs, embeddings, connection_string):
    db = PGVector.from_documents(
        docs,
        embeddings,
        collection_name=COLLECTION_NAME,
        connection=connection_string,
    )
    return db


if __name__ == '__main__':
    indexing()