"""
CSV 데이터를 Kuzu 그래프 DB에 로드하는 초기화 스크립트
실행: python scripts/load_graph.py
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graph.schema_analyzer import analyze
from graph.graph_builder import GraphBuilder

if __name__ == "__main__":
    print("=== Kuzu 그래프 DB 구성 시작 ===\n")

    print("[스키마 분석 중...]")
    schema = analyze()

    print("\n[그래프 구성 중...]")
    builder = GraphBuilder()
    builder.build(schema)

    print("\n=== 완료 ===")

    # 간단한 검증 쿼리
    conn = builder.get_connection()
    try:
        result = conn.execute("MATCH (d:Drug) RETURN count(d) AS 약품수")
        print(f"약품 노드 수: {result.get_next()[0]}")
        result = conn.execute("MATCH (s:Supplier) RETURN count(s) AS 업체수")
        print(f"공급업체 노드 수: {result.get_next()[0]}")
        result = conn.execute("MATCH ()-[r:CONTRAINDICATED_WITH]->() RETURN count(r) AS 병용금기수")
        print(f"병용금기 관계 수: {result.get_next()[0]}")
        result = conn.execute("MATCH ()-[r:SUPPLIES]->() RETURN count(r) AS 구매수")
        print(f"구매 관계 수: {result.get_next()[0]}")
    except Exception as e:
        print(f"검증 오류: {e}")
