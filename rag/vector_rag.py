import os
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings, OllamaLLM
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv

load_dotenv()

CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "chroma_db")
EMBED_MODEL = os.getenv("DEFAULT_EMBED_MODEL", "bge-m3:latest")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

PROMPT_TEMPLATE = """
당신은 약국에서 근무하는 전문 약사 AI 어시스턴트입니다.
아래 참고 문서를 바탕으로 질문에 정확하고 친절하게 답변해주세요.
참고 문서에 없는 내용은 추측하지 말고 "해당 정보를 찾을 수 없습니다"라고 답변하세요.

[참고 문서]
{context}

[질문]
{question}

[답변]
"""


class VectorRAG:
    def __init__(self, llm_model: str):
        self.llm_model = llm_model
        self.db_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), CHROMA_DB_PATH
        )
        self.embeddings = OllamaEmbeddings(
            model=EMBED_MODEL,
            base_url=OLLAMA_BASE_URL,
        )
        self.vectorstore = Chroma(
            persist_directory=self.db_path,
            embedding_function=self.embeddings,
            collection_name="pharmacy_docs",
        )
        self.llm = OllamaLLM(
            model=llm_model,
            base_url=OLLAMA_BASE_URL,
        )
        self.prompt = PromptTemplate(
            input_variables=["context", "question"],
            template=PROMPT_TEMPLATE,
        )

    def search(self, query: str, k: int = 4):
        results = self.vectorstore.similarity_search_with_score(query, k=k)
        return results

    def generate(self, query: str, k: int = 4):
        results = self.search(query, k=k)

        if not results:
            return "관련 문서를 찾을 수 없습니다.", []

        context = "\n\n".join([doc.page_content for doc, _ in results])
        sources = list({doc.metadata.get("source", "알 수 없음") for doc, _ in results})

        chain = self.prompt | self.llm
        answer = chain.invoke({"context": context, "question": query})

        return answer, sources

    def stream(self, query: str, k: int = 4):
        results = self.search(query, k=k)

        if not results:
            yield "관련 문서를 찾을 수 없습니다."
            return

        context = "\n\n".join([doc.page_content for doc, _ in results])
        self._last_sources = list({doc.metadata.get("source", "알 수 없음") for doc, _ in results})

        chain = self.prompt | self.llm
        for chunk in chain.stream({"context": context, "question": query}):
            yield chunk

    def get_last_sources(self):
        return getattr(self, "_last_sources", [])

    def is_ready(self) -> bool:
        try:
            count = self.vectorstore._collection.count()
            return count > 0
        except Exception:
            return False
