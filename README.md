# 💊 약국 온톨로지 RAG 챗봇

약국 도메인 데이터를 **그래프 온톨로지**로 구성하고, **Vector · Graph · Hybrid RAG**로 질문에 답변하는 로컬 AI 챗봇입니다.
Ollama 로컬 LLM을 사용하며 외부 API 없이 완전히 오프라인으로 동작합니다.

---

## 실행 화면

**웰컴 화면 — RAG 모드 선택 및 예제 질문**

![웰컴 화면](docs/images/screenshot-welcome.png)

**Graph 모드 — 병용금기 관계 탐색 + PyVis 그래프 시각화**

![Graph 모드](docs/images/screenshot-graph.png)

---

## 기술 스택

| 역할 | 기술 |
|------|------|
| UI | Streamlit |
| 벡터 검색 | ChromaDB + LangChain |
| 그래프 검색 | Kuzu (임베디드 그래프 DB) |
| 구조화 쿼리 | pandas |
| LLM / 임베딩 | Ollama (로컬) |
| 그래프 시각화 | PyVis |

---

## 프로젝트 구조

```
ontology_pharmacy/
├── app/
│   ├── main.py              # Streamlit 챗봇 메인
│   ├── sidebar.py           # RAG 모드 / 모델 선택
│   ├── welcome.py           # 웰컴 화면
│   └── graph_visualizer.py  # PyVis 실시간 그래프 렌더링
├── rag/
│   ├── vector_rag.py        # ChromaDB 벡터 검색
│   ├── graph_rag.py         # Kuzu 그래프 검색 + 자동 라우팅
│   ├── structured_query.py  # pandas 집계 / 필터 / 정렬
│   └── hybrid_rag.py        # Vector + Graph 통합
├── graph/
│   ├── schema_analyzer.py   # CSV → 스키마 분석
│   └── graph_builder.py     # Kuzu 그래프 구성
├── scripts/
│   ├── load_documents.py    # 텍스트 → ChromaDB
│   └── load_graph.py        # CSV → Kuzu
└── data/
    ├── csv/                 # 구조화 데이터 6종
    └── documents/           # 약품 설명 텍스트 6종
```

---

## 실행 방법

### 1. 사전 준비

```bash
# Python 가상환경 생성 및 패키지 설치
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Ollama 모델 다운로드
ollama pull gemma3:4b          # LLM (권장)
ollama pull bge-m3:latest      # 임베딩 모델
```

### 2. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일에서 OLLAMA_BASE_URL, 모델명 확인 후 수정
```

### 3. DB 초기화 (최초 1회)

```bash
python scripts/load_documents.py   # 텍스트 → ChromaDB
python scripts/load_graph.py       # CSV → Kuzu 그래프
```

### 4. 챗봇 실행

```bash
cd app
streamlit run main.py
```

브라우저에서 `http://localhost:8501` 접속

---

## 문서

| 문서 | 내용 |
|------|------|
| [RAG 모드별 예제 질문](docs/query-examples.md) | Vector / Graph / Hybrid 모드 예제 질문 모음 |
| [온톨로지 개념과 적용](docs/ontology-guide.md) | 온톨로지 기초 개념, 이 프로젝트에서의 구성 순서 |
| [데이터 → 온톨로지 변환 사례](docs/data-schema.md) | CSV/텍스트 데이터가 노드·엣지·속성으로 변환되는 과정 |

---

## 라이선스

MIT License
