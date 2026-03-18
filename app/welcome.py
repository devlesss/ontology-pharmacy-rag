import streamlit as st

VECTOR_EXAMPLES = [
    "타이레놀 부작용이 뭐야?",
    "항생제 복용 시 주의할 점은?",
    "임산부가 먹으면 안 되는 약은?",
    "당뇨 환자 저혈당 대처법은?",
]

GRAPH_EXAMPLES = [
    "아스피린과 병용 금기인 약품은?",
    "아세트아미노펜 성분 약품은?",
    "혈압약 분류 약품과 공급업체는?",
    "재고 부족 약품 목록은?",
    "가장 많이 팔린 약품 TOP3는?",
    "A등급 공급업체 구매 총액은?",
]

HYBRID_EXAMPLES = [
    "타이레놀 주의사항과 대체 약품은?",
    "임산부에게 안전한 혈압약은?",
    "재고 부족 약품의 대체제는?",
    "혈압약 분류별 주의대상은?",
]


def render_welcome():
    st.markdown("## 📌 약국 온톨로지 RAG 챗봇 사용 방법")
    st.markdown("약품 정보, 병용 금기, 재고 등 약국 운영에 필요한 정보를 질문하세요.")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**1.** 왼쪽 사이드바에서 **RAG 모드**를 선택하세요")
    with col2:
        st.markdown("**2.** 사용할 **Ollama 모델**을 선택하세요")
    with col3:
        st.markdown("**3.** 아래 **입력창에 질문**을 입력하세요")

    st.divider()

    col_v, col_g, col_h = st.columns(3)

    with col_v:
        st.markdown("#### 🔍 Vector 검색")
        st.caption("텍스트 문서 의미 기반 검색")
        for q in VECTOR_EXAMPLES:
            st.markdown(f"- {q}")

    with col_g:
        st.markdown("#### 🕸️ Graph 검색")
        st.caption("관계 탐색 · 집계 · 재고 분석")
        for q in GRAPH_EXAMPLES:
            st.markdown(f"- {q}")

    with col_h:
        st.markdown("#### 🔀 Hybrid 검색")
        st.caption("Vector + Graph 통합 검색")
        for q in HYBRID_EXAMPLES:
            st.markdown(f"- {q}")
