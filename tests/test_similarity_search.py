# Settings
POSTGRES_CONNECTION="postgresql+psycopg2://postgres:password@localhost:5433/vectordb"
EMBEDDING_MODEL="all-MiniLM-L6-v2"
COLLECTION_NAME="doc_index"

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_postgres import PGVector

import logging


logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

class TestSimilaritySearch:
	def __init__(self):
		self.embeddings = None
		self.retriever = None
        
		self.set_embedding_model()

	def set_embedding_model(self):
		self.embeddings = HuggingFaceEmbeddings(model_name = EMBEDDING_MODEL)
  
	def set_retriever(self):
		self.retriever = PGVector(embeddings=self.embeddings,
                                        connection= POSTGRES_CONNECTION,
                                        collection_name= COLLECTION_NAME)
            
	def retrieve(self, question):
		logging.info("Enter [TestSimilaritySearch.retrieve]")
		# Executa a busca diretamente no seu vector store
		docs = self.retriever.similarity_search(question, search_kwargs = {"k": 4, "score_threshold": 0.45})
		return {"context": docs}

test = TestSimilaritySearch()