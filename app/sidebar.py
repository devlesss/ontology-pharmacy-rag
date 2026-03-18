import streamlit as st
import requests

RAG_MODES = {
    "Vector": "의미 기반 검색 (텍스트 문서)",
    "Graph": "관계 기반 검색 (구조화 데이터)",
    "Hybrid": "Vector + Graph 통합 검색",
}

OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "gpt-oss:20b-cloud"


def get_ollama_models():
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        if response.status_code == 200:
            models = response.json().get("models", [])
            return [m["name"] for m in models]
    except Exception:
        pass
    return []


def render_sidebar():
    with st.sidebar:
        st.markdown("## 💊 온톨로지 챗봇")
        st.divider()

        st.subheader("RAG 모드")
        rag_mode = st.radio(
            label="검색 방식 선택",
            options=list(RAG_MODES.keys()),
            label_visibility="collapsed",
        )
        st.caption(RAG_MODES[rag_mode])

        st.divider()

        st.subheader("LLM 모델")
        models = get_ollama_models()
        if models:
            default_index = models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0
            model = st.selectbox(
                label="Ollama 모델 선택",
                options=models,
                index=default_index,
                label_visibility="collapsed",
            )
            st.caption(f"로컬 모델: {model}")
        else:
            st.warning("Ollama에 설치된 모델이 없거나\n연결할 수 없습니다.")
            model = None

        st.divider()

        if st.button("대화 초기화", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    return rag_mode, model
