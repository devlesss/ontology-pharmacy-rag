"""
Graph RAG - Kuzu 관계 검색 + pandas 구조화 쿼리 자동 라우팅
"""
import os
import kuzu
import pandas as pd
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv
from rag.structured_query import is_structured_query, run_query

load_dotenv()

KUZU_DB_PATH = os.getenv("KUZU_DB_PATH", "kuzu_db")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

GRAPH_PROMPT = """
당신은 약국 전문 AI 어시스턴트입니다.
아래 그래프 검색 결과를 바탕으로 질문에 친절하고 명확하게 답변해주세요.

[그래프 검색 결과]
{context}

[질문]
{question}

[답변]
"""


class GraphRAG:
    def __init__(self, llm_model: str):
        self.llm_model = llm_model
        self.db_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), KUZU_DB_PATH
        )
        self.db = kuzu.Database(self.db_path)
        self.conn = kuzu.Connection(self.db)
        self.llm = OllamaLLM(model=llm_model, base_url=OLLAMA_BASE_URL)
        self.graph_prompt = PromptTemplate(
            input_variables=["context", "question"], template=GRAPH_PROMPT
        )
        self._last_query_type = "graph"
        self._last_dataframe = None

    def _fetch_rows(self, result) -> list:
        rows = []
        while result.has_next():
            rows.append(result.get_next())
        return rows

    def _rows_to_text(self, rows: list) -> str:
        if not rows:
            return "관련 데이터를 찾을 수 없습니다."
        return "\n".join([str(row) for row in rows])

    def _add_drug_node(self, nodes: list, name: str):
        if not any(n["id"] == name for n in nodes):
            nodes.append({"id": name, "label": name, "group": "Drug"})

    def _add_supplier_node(self, nodes: list, name: str, grade: str = ""):
        label = f"{name}\n({grade}등급)" if grade else name
        if not any(n["id"] == name for n in nodes):
            nodes.append({"id": name, "label": label, "group": "Supplier"})

    def _search_graph(self, question: str) -> tuple:
        """Returns (context_text, nodes, edges)"""
        nodes = []
        edges = []

        # 병용금기 관계 검색
        if "병용금기" in question or "같이 먹" in question or "함께 먹" in question:
            drug_names = self._extract_drug_names(question)
            if drug_names:
                name = drug_names[0]
                result = self.conn.execute(
                    "MATCH (a:Drug)-[r:CONTRAINDICATED_WITH]->(b:Drug) "
                    "WHERE a.name CONTAINS $name OR b.name CONTAINS $name "
                    "RETURN a.name AS 약품A, b.name AS 약품B, r.prohibition_type AS 금기유형, "
                    "r.severity AS 심각도, r.reason AS 사유",
                    {"name": name}
                )
                rows = self._fetch_rows(result)
                for row in rows:
                    self._add_drug_node(nodes, row[0])
                    self._add_drug_node(nodes, row[1])
                    edges.append({
                        "source": row[0], "target": row[1],
                        "label": f"금기({row[3]})", "type": "contraindicated"
                    })
                return self._rows_to_text(rows), nodes, edges

        # 성분 검색
        if "성분" in question:
            drug_names = self._extract_drug_names(question)
            if drug_names:
                name = drug_names[0]
                result = self.conn.execute(
                    "MATCH (d:Drug) WHERE d.name CONTAINS $name OR d.ingredient CONTAINS $name "
                    "RETURN d.name AS 약품명, d.ingredient AS 성분, d.category AS 분류",
                    {"name": name}
                )
                rows = self._fetch_rows(result)
                for row in rows:
                    self._add_drug_node(nodes, row[0])
                return self._rows_to_text(rows), nodes, edges

        categories = ["해열진통제", "항생제", "혈압약", "당뇨약", "소화제", "항히스타민", "영양제"]

        # 분류 + 공급업체 조합 검색 (분류만 검색보다 먼저 체크)
        for cat in categories:
            if cat in question and ("공급업체" in question or "납품" in question or "공급" in question):
                result = self.conn.execute(
                    "MATCH (s:Supplier)-[:SUPPLIES]->(d:Drug) WHERE d.category = $cat "
                    "RETURN DISTINCT d.name AS 약품명, s.name AS 업체명, s.grade AS 등급",
                    {"cat": cat}
                )
                rows = self._fetch_rows(result)
                for row in rows:
                    self._add_drug_node(nodes, row[0])
                    self._add_supplier_node(nodes, row[1], row[2])
                    edges.append({"source": row[1], "target": row[0], "label": "공급"})
                return self._rows_to_text(rows), nodes, edges

        # 분류별 약품 검색
        for cat in categories:
            if cat in question:
                result = self.conn.execute(
                    "MATCH (d:Drug) WHERE d.category = $cat "
                    "RETURN d.name AS 약품명, d.ingredient AS 성분, d.caution_target AS 주의대상, d.price AS 가격",
                    {"cat": cat}
                )
                rows = self._fetch_rows(result)
                for row in rows:
                    self._add_drug_node(nodes, row[0])
                return self._rows_to_text(rows), nodes, edges

        # 공급업체-약품 관계
        if "공급업체" in question or "납품" in question or "공급" in question:
            grades = ["A", "B", "C"]
            grade = None
            for g in grades:
                if f"{g}등급" in question:
                    grade = g
                    break
            if grade:
                result = self.conn.execute(
                    "MATCH (s:Supplier)-[:SUPPLIES]->(d:Drug) WHERE s.grade = $grade "
                    "RETURN DISTINCT s.name AS 업체명, s.grade AS 등급, d.name AS 약품명",
                    {"grade": grade}
                )
            else:
                result = self.conn.execute(
                    "MATCH (s:Supplier)-[:SUPPLIES]->(d:Drug) "
                    "RETURN DISTINCT s.name AS 업체명, s.grade AS 등급, d.name AS 약품명 "
                    "ORDER BY s.grade"
                )
            rows = self._fetch_rows(result)
            for row in rows:
                self._add_supplier_node(nodes, row[0], row[1])
                self._add_drug_node(nodes, row[2])
                edges.append({"source": row[0], "target": row[2], "label": "공급"})
            return self._rows_to_text(rows), nodes, edges

        # 주의대상 검색
        caution_targets = ["임산부", "노인", "신부전", "간질환자", "천식", "임신"]
        for target in caution_targets:
            if target in question:
                result = self.conn.execute(
                    "MATCH (d:Drug) WHERE d.caution_target CONTAINS $target "
                    "RETURN d.name AS 약품명, d.category AS 분류, d.caution_target AS 주의대상",
                    {"target": target}
                )
                rows = self._fetch_rows(result)
                for row in rows:
                    self._add_drug_node(nodes, row[0])
                return self._rows_to_text(rows), nodes, edges

        # 특정 약품 정보 검색
        drug_names = self._extract_drug_names(question)
        if drug_names:
            name = drug_names[0]
            result = self.conn.execute(
                "MATCH (d:Drug) WHERE d.name CONTAINS $name "
                "RETURN d.name AS 약품명, d.ingredient AS 성분, d.category AS 분류, "
                "d.indication AS 적응증, d.caution_target AS 주의대상, d.drug_type AS 구분, d.price AS 가격",
                {"name": name}
            )
            rows = self._fetch_rows(result)
            for row in rows:
                self._add_drug_node(nodes, row[0])

            # 해당 약품의 병용금기 관계도 추가
            rel_result = self.conn.execute(
                "MATCH (a:Drug)-[r:CONTRAINDICATED_WITH]->(b:Drug) "
                "WHERE a.name CONTAINS $name OR b.name CONTAINS $name "
                "RETURN a.name, b.name, r.severity",
                {"name": name}
            )
            for rel in self._fetch_rows(rel_result):
                self._add_drug_node(nodes, rel[0])
                self._add_drug_node(nodes, rel[1])
                edges.append({
                    "source": rel[0], "target": rel[1],
                    "label": f"금기({rel[2]})", "type": "contraindicated"
                })

            return self._rows_to_text(rows), nodes, edges

        # 전체 약품 목록
        result = self.conn.execute(
            "MATCH (d:Drug) RETURN d.name AS 약품명, d.category AS 분류, d.price AS 가격 ORDER BY d.category"
        )
        rows = self._fetch_rows(result)
        for row in rows:
            self._add_drug_node(nodes, row[0])
        return self._rows_to_text(rows), nodes, edges

    def _extract_drug_names(self, question: str) -> list:
        known_drugs = [
            "타이레놀", "아스피린", "이부프로펜", "낙센", "아목시실린", "세파클러",
            "독시사이클린", "암로디핀", "로사르탄", "아테놀롤", "메트포르민",
            "글리메피리드", "시타글립틴", "오메프라졸", "돔페리돈", "판크레아틴",
            "세티리진", "로라타딘", "비타민D", "오메가3",
        ]
        return [d for d in known_drugs if d in question]

    def query(self, question: str) -> dict:
        """
        반환: {
            "type": "structured" | "graph",
            "summary": str,
            "dataframe": DataFrame | None,
            "stream_fn": generator | None,
            "nodes": list,
            "edges": list,
        }
        """
        if is_structured_query(question):
            self._last_query_type = "structured"
            summary, df = run_query(question)
            self._last_dataframe = df
            if summary is None:
                summary = "해당 데이터를 찾을 수 없습니다."
            return {
                "type": "structured",
                "summary": summary,
                "dataframe": df,
                "stream_fn": None,
                "nodes": [],
                "edges": [],
            }
        else:
            self._last_query_type = "graph"
            self._last_dataframe = None
            context, nodes, edges = self._search_graph(question)
            chain = self.graph_prompt | self.llm

            def stream_fn():
                for chunk in chain.stream({"context": context, "question": question}):
                    yield chunk

            return {
                "type": "graph",
                "summary": None,
                "dataframe": None,
                "graph_context": context,
                "stream_fn": stream_fn,
                "nodes": nodes,
                "edges": edges,
            }

    def get_query_type(self) -> str:
        return self._last_query_type

    def get_dataframe(self):
        return self._last_dataframe

    def is_ready(self) -> bool:
        try:
            result = self.conn.execute("MATCH (d:Drug) RETURN count(d)")
            return result.get_next()[0] > 0
        except Exception:
            return False
