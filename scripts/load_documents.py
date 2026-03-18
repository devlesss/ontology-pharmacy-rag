"""
텍스트 문서를 ChromaDB에 로드하는 초기화 스크립트
실행: python scripts/load_documents.py
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from dotenv import load_dotenv

load_dotenv()

DOCS_DIR = os.getenv("DOCS_DIR", "data/documents")
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "chroma_db")
EMBED_MODEL = os.getenv("DEFAULT_EMBED_MODEL", "bge-m3:latest")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def load_documents():
    docs_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), DOCS_DIR)
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), CHROMA_DB_PATH)

    txt_files = [f for f in os.listdir(docs_path) if f.endswith(".txt")]
    if not txt_files:
        print("로드할 텍스트 파일이 없습니다.")
        return

    print(f"발견된 파일: {txt_files}")

    documents = []
    for fname in txt_files:
        fpath = os.path.join(docs_path, fname)
        loader = TextLoader(fpath, encoding="utf-8")
        docs = loader.load()
        for doc in docs:
            doc.metadata["source"] = fname
        documents.extend(docs)
        print(f"  로드 완료: {fname}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        separators=["\n\n", "\n", ".", " "],
    )
    chunks = splitter.split_documents(documents)
    print(f"\n총 청크 수: {len(chunks)}")

    print(f"\n임베딩 모델: {EMBED_MODEL}")
    embeddings = OllamaEmbeddings(
        model=EMBED_MODEL,
        base_url=OLLAMA_BASE_URL,
    )

    print("ChromaDB에 저장 중...")
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=db_path,
        collection_name="pharmacy_docs",
    )

    print(f"\n완료! 저장된 청크 수: {vectorstore._collection.count()}")


if __name__ == "__main__":
    load_documents()
