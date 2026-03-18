import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from sidebar import render_sidebar
from welcome import render_welcome
from graph_dummy import render_dummy_graph
from graph_visualizer import render_graph
from rag.vector_rag import VectorRAG
from rag.graph_rag import GraphRAG
from rag.hybrid_rag import HybridRAG

st.set_page_config(
    page_title="약국 온톨로지 RAG",
    page_icon="💊",
    layout="wide",
)

st.markdown("""
<style>
[data-testid="stSidebar"] {
    background-color: #1a2035;
}
[data-testid="stSidebar"] * {
    color: #e0e6f0 !important;
}
[data-testid="stSidebar"] .stButton > button {
    background-color: #2d3f6b;
    color: #e0e6f0 !important;
    border: 1px solid #4A90D9;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #4A90D9;
}
[data-testid="collapsedControl"] {
    display: flex !important;
    background-color: #1a2035;
    border-radius: 0 8px 8px 0;
    padding: 8px;
}
[data-testid="stChatInput"] {
    border: 2px solid #4A90D9 !important;
    border-radius: 12px !important;
}
[data-testid="stElementContainer"]:has([data-testid="stChatInput"]) {
    max-width: 760px !important;
    margin-left: auto !important;
    margin-right: auto !important;
}
.stChatInput {
    max-width: 760px !important;
    margin-left: auto !important;
    margin-right: auto !important;
}
.block-container {
    padding-top: 2rem !important;
    padding-left: 4rem !important;
    padding-right: 4rem !important;
    max-width: 860px !important;
}
</style>
""", unsafe_allow_html=True)

def clean_stream(gen):
    buffer = ""
    partials = ["<br />", "<br/>", "<br>", "<br", "<b", "<"]
    for chunk in gen:
        buffer += chunk
        held = ""
        for p in partials:
            if buffer.endswith(p):
                held = p
                buffer = buffer[: -len(p)]
                break
        safe = buffer.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
        if safe:
            yield safe
        buffer = held
    if buffer:
        safe = buffer.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
        if safe:
            yield safe


GRAPH_DUMMY_RESPONSE = "🕸️ **[Graph RAG 더미 응답]**\n\n아스피린과 병용 금기인 약품 목록입니다:\n- 이부프로펜 (심각도: 높음 / NSAIDs 중복)\n- 낙센 (심각도: 높음 / NSAIDs 중복)\n- 오메가3 (심각도: 중간 / 출혈 위험)\n\n아래에서 관계 그래프를 확인하세요."
HYBRID_DUMMY_RESPONSE = "🔀 **[Hybrid RAG 더미 응답]**\n\n타이레놀 종합 정보입니다.\n\n**[Graph]** 분류: 해열진통제 / 성분: 아세트아미노펜 / 공급업체: 한국제약(A)\n\n**[Vector]** 하루 최대 4g 초과 금지, 간질환자 주의, 알코올 병용 금기."


@st.cache_resource
def get_vector_rag(llm_model: str):
    return VectorRAG(llm_model=llm_model)


@st.cache_resource
def get_graph_rag(llm_model: str):
    return GraphRAG(llm_model=llm_model)


@st.cache_resource
def get_hybrid_rag(llm_model: str):
    return HybridRAG(
        llm_model=llm_model,
        vector_rag=get_vector_rag(llm_model),
        graph_rag=get_graph_rag(llm_model),
    )


def main():
    rag_mode, model = render_sidebar()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if not st.session_state.messages:
        render_welcome()
    else:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("sources"):
                    with st.expander("📄 참조 문서"):
                        for src in msg["sources"]:
                            st.caption(f"• {src}")
                if msg.get("dataframe") is not None:
                    st.dataframe(msg["dataframe"], use_container_width=True)
                if msg.get("show_graph"):
                    nodes = msg.get("graph_nodes", [])
                    edges = msg.get("graph_edges", [])
                    with st.expander("🕸️ 관계 그래프 보기", expanded=False):
                        if nodes:
                            render_graph(nodes, edges)
                        else:
                            render_dummy_graph()

    if prompt := st.chat_input("질문을 입력하세요..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if rag_mode == "Vector":
                if model is None:
                    st.warning("Ollama 모델을 선택해주세요.")
                    return
                rag = get_vector_rag(model)
                if not rag.is_ready():
                    st.error("ChromaDB가 초기화되지 않았습니다. scripts/load_documents.py를 먼저 실행해주세요.")
                    return
                answer = st.write_stream(clean_stream(rag.stream(prompt)))
                sources = rag.get_last_sources()
                if sources:
                    with st.expander("📄 참조 문서"):
                        for src in sources:
                            st.caption(f"• {src}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                })

            elif rag_mode == "Graph":
                if model is None:
                    st.warning("Ollama 모델을 선택해주세요.")
                    return
                rag = get_graph_rag(model)
                if not rag.is_ready():
                    st.error("Kuzu DB가 초기화되지 않았습니다. scripts/load_graph.py를 먼저 실행해주세요.")
                    return
                result = rag.query(prompt)

                if result["type"] == "structured":
                    st.markdown(result["summary"])
                    df = result["dataframe"]
                    if df is not None and not df.empty:
                        st.dataframe(df, use_container_width=True)
                    answer = result["summary"]
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "dataframe": df,
                        "show_graph": False,
                    })
                else:
                    answer = st.write_stream(clean_stream(result["stream_fn"]()))
                    nodes = result.get("nodes", [])
                    edges = result.get("edges", [])
                    if nodes and edges:
                        with st.expander("🕸️ 관계 그래프 보기", expanded=True):
                            render_graph(nodes, edges)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "show_graph": bool(nodes and edges),
                        "graph_nodes": nodes,
                        "graph_edges": edges,
                    })

            else:  # Hybrid
                if model is None:
                    st.warning("Ollama 모델을 선택해주세요.")
                    return
                rag = get_hybrid_rag(model)
                if not rag.is_ready():
                    st.error("ChromaDB 또는 Kuzu DB가 초기화되지 않았습니다.")
                    return
                result = rag.query(prompt)

                if result["type"] == "structured":
                    df = result["dataframe"]
                    if df is not None and not df.empty:
                        st.dataframe(df, use_container_width=True)
                    answer = st.write_stream(clean_stream(result["stream_fn"]()))
                    sources = result.get("sources", [])
                    if sources:
                        with st.expander("📄 참조 문서"):
                            for src in sources:
                                st.caption(f"• {src}")
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "dataframe": df,
                        "sources": sources,
                        "show_graph": False,
                    })
                else:
                    answer = st.write_stream(clean_stream(result["stream_fn"]()))
                    sources = result.get("sources", [])
                    nodes = result.get("nodes", [])
                    edges = result.get("edges", [])
                    if sources:
                        with st.expander("📄 참조 문서"):
                            for src in sources:
                                st.caption(f"• {src}")
                    if nodes and edges:
                        with st.expander("🕸️ 관계 그래프 보기", expanded=True):
                            render_graph(nodes, edges)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "show_graph": bool(nodes and edges),
                        "graph_nodes": nodes,
                        "graph_edges": edges,
                    })


if __name__ == "__main__":
    main()
