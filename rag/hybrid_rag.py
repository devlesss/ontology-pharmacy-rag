"""
Hybrid RAG - Vector (ChromaDB) + Graph (Kuzu) 통합 검색
"""
import os
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv
from rag.vector_rag import VectorRAG
from rag.graph_rag import GraphRAG

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

HYBRID_PROMPT = """
당신은 약국 전문 AI 어시스턴트입니다.
아래 그래프 데이터와 문서 검색 결과를 종합하여 질문에 친절하고 정확하게 답변해주세요.

[그래프 데이터 (관계/구조 정보)]
{graph_context}

[문서 검색 결과 (설명/가이드 정보)]
{vector_context}

[질문]
{question}

[답변]
"""


class HybridRAG:
    def __init__(self, llm_model: str, vector_rag=None, graph_rag=None):
        self.llm_model = llm_model
        self.vector_rag = vector_rag or VectorRAG(llm_model=llm_model)
        self.graph_rag = graph_rag or GraphRAG(llm_model=llm_model)
        self.llm = OllamaLLM(model=llm_model, base_url=OLLAMA_BASE_URL)
        self.prompt = PromptTemplate(
            input_variables=["graph_context", "vector_context", "question"],
            template=HYBRID_PROMPT,
        )

    def query(self, question: str) -> dict:
        """
        반환: {
            "type": "structured" | "hybrid",
            "summary": str | None,
            "dataframe": DataFrame | None,
            "stream_fn": generator | None,
            "sources": list,
            "nodes": list,
            "edges": list,
        }
        """
        # Vector 검색 (LLM 없이 컨텍스트만)
        vector_results = self.vector_rag.search(question, k=3)
        vector_context = "\n\n".join([doc.page_content for doc, _ in vector_results]) if vector_results else "관련 문서 없음"
        vector_sources = list({doc.metadata.get("source", "알 수 없음") for doc, _ in vector_results})

        # Graph 쿼리
        graph_result = self.graph_rag.query(question)

        # 구조화 쿼리(재고/집계)는 테이블 그대로 + Vector 컨텍스트로 보충 설명
        if graph_result["type"] == "structured":
            df = graph_result["dataframe"]
            summary = graph_result["summary"]
            chain = self.prompt | self.llm

            def stream_fn():
                ctx = f"구조화 쿼리 결과: {summary}"
                for chunk in chain.stream({
                    "graph_context": ctx,
                    "vector_context": vector_context,
                    "question": question,
                }):
                    yield chunk

            return {
                "type": "structured",
                "summary": summary,
                "dataframe": df,
                "stream_fn": stream_fn,
                "sources": vector_sources,
                "nodes": [],
                "edges": [],
            }

        # Graph + Vector 컨텍스트 통합 → LLM 스트리밍
        graph_context = graph_result.get("graph_context", "관련 그래프 데이터 없음")
        nodes = graph_result.get("nodes", [])
        edges = graph_result.get("edges", [])
        chain = self.prompt | self.llm

        def stream_fn():
            for chunk in chain.stream({
                "graph_context": graph_context,
                "vector_context": vector_context,
                "question": question,
            }):
                yield chunk

        return {
            "type": "hybrid",
            "summary": None,
            "dataframe": None,
            "stream_fn": stream_fn,
            "sources": vector_sources,
            "nodes": nodes,
            "edges": edges,
        }

    def is_ready(self) -> bool:
        return self.vector_rag.is_ready() and self.graph_rag.is_ready()
