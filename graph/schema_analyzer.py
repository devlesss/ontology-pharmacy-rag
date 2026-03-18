"""
CSV 파일을 분석하여 그래프 스키마(노드/관계)를 자동 추론
"""
import os
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

CSV_DIR = os.getenv("CSV_DIR", "data/csv")

# 약국 도메인 스키마 정의
# schema_analyzer가 CSV 컬럼을 보고 매핑하는 기준표
SCHEMA = {
    "nodes": [
        {
            "label": "Drug",
            "source_file": "약품정보.csv",
            "pk": "약품코드",
            "properties": ["약품코드", "약품명", "성분", "분류", "적응증", "주의대상", "구분", "가격"],
        },
        {
            "label": "Supplier",
            "source_file": "공급업체정보.csv",
            "pk": "업체코드",
            "properties": ["업체코드", "업체명", "등급", "담당분류", "거래시작일", "연락처"],
        },
    ],
    "relationships": [
        {
            "type": "CONTRAINDICATED_WITH",
            "source_file": "병용금기.csv",
            "from_node": "Drug",
            "from_key": "약품코드A",
            "to_node": "Drug",
            "to_key": "약품코드B",
            "properties": ["금기코드", "금기유형", "심각도", "사유"],
        },
        {
            "type": "SUPPLIES",
            "source_file": "구매이력.csv",
            "from_node": "Supplier",
            "from_key": "업체코드",
            "to_node": "Drug",
            "to_key": "약품코드",
            "properties": ["구매코드", "구매일", "수량", "단가", "총액"],
        },
    ],
}


def analyze(csv_dir: str = None) -> dict:
    base = csv_dir or os.path.join(
        os.path.dirname(os.path.dirname(__file__)), CSV_DIR
    )
    result = {"nodes": [], "relationships": []}

    for node_def in SCHEMA["nodes"]:
        fpath = os.path.join(base, node_def["source_file"])
        if os.path.exists(fpath):
            df = pd.read_csv(fpath, encoding="utf-8")
            actual_cols = [c for c in node_def["properties"] if c in df.columns]
            result["nodes"].append({**node_def, "actual_columns": actual_cols, "df": df})
            print(f"  노드 분석 완료: {node_def['label']} ({len(df)}개)")

    for rel_def in SCHEMA["relationships"]:
        fpath = os.path.join(base, rel_def["source_file"])
        if os.path.exists(fpath):
            df = pd.read_csv(fpath, encoding="utf-8")
            result["relationships"].append({**rel_def, "df": df})
            print(f"  관계 분석 완료: {rel_def['type']} ({len(df)}개)")

    return result


if __name__ == "__main__":
    schema = analyze()
    print("\n--- 분석 결과 ---")
    for n in schema["nodes"]:
        print(f"노드: {n['label']} | 컬럼: {n['actual_columns']}")
    for r in schema["relationships"]:
        print(f"관계: {r['type']} | {r['from_node']} → {r['to_node']}")
