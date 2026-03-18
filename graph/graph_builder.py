"""
Kuzu 그래프 DB 구성 - 영문 속성명 + 파라미터 쿼리 사용
"""
import os
import kuzu
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

KUZU_DB_PATH = os.getenv("KUZU_DB_PATH", "kuzu_db")

# 한글 컬럼 → 영문 속성명 매핑
DRUG_COL_MAP = {
    "약품코드": "code", "약품명": "name", "성분": "ingredient",
    "분류": "category", "적응증": "indication", "주의대상": "caution_target",
    "구분": "drug_type", "가격": "price",
}
SUPPLIER_COL_MAP = {
    "업체코드": "code", "업체명": "name", "등급": "grade",
    "담당분류": "category", "거래시작일": "start_date", "연락처": "contact",
}
CONTRAINDICATED_PROP_MAP = {
    "금기코드": "prohibition_code", "금기유형": "prohibition_type",
    "심각도": "severity", "사유": "reason",
}
SUPPLIES_PROP_MAP = {
    "구매코드": "purchase_code", "구매일": "purchase_date",
    "수량": "quantity", "단가": "unit_price", "총액": "total_amount",
}


class GraphBuilder:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)), KUZU_DB_PATH
        )
        self.db = kuzu.Database(self.db_path)
        self.conn = kuzu.Connection(self.db)

    def _drop_table(self, name: str):
        try:
            self.conn.execute(f"DROP TABLE {name}")
        except Exception:
            pass

    def build(self, schema: dict):
        print("\n[1] 노드 테이블 생성...")
        self._drop_table("CONTRAINDICATED_WITH")
        self._drop_table("SUPPLIES")
        self._drop_table("Drug")
        self._drop_table("Supplier")

        self.conn.execute("""
            CREATE NODE TABLE Drug(
                code STRING PRIMARY KEY,
                name STRING,
                ingredient STRING,
                category STRING,
                indication STRING,
                caution_target STRING,
                drug_type STRING,
                price INT64
            )
        """)
        print("  Drug 노드 테이블 생성 완료")

        self.conn.execute("""
            CREATE NODE TABLE Supplier(
                code STRING PRIMARY KEY,
                name STRING,
                grade STRING,
                category STRING,
                start_date STRING,
                contact STRING
            )
        """)
        print("  Supplier 노드 테이블 생성 완료")

        print("\n[2] 관계 테이블 생성...")
        self.conn.execute("""
            CREATE REL TABLE CONTRAINDICATED_WITH(
                FROM Drug TO Drug,
                prohibition_code STRING,
                prohibition_type STRING,
                severity STRING,
                reason STRING
            )
        """)
        print("  CONTRAINDICATED_WITH 관계 테이블 생성 완료")

        self.conn.execute("""
            CREATE REL TABLE SUPPLIES(
                FROM Supplier TO Drug,
                purchase_code STRING,
                purchase_date STRING,
                quantity INT64,
                unit_price INT64,
                total_amount INT64
            )
        """)
        print("  SUPPLIES 관계 테이블 생성 완료")

        print("\n[3] 노드 데이터 삽입...")
        for node_def in schema["nodes"]:
            if node_def["label"] == "Drug":
                self._insert_drugs(node_def["df"])
            elif node_def["label"] == "Supplier":
                self._insert_suppliers(node_def["df"])

        print("\n[4] 관계 데이터 삽입...")
        for rel_def in schema["relationships"]:
            if rel_def["type"] == "CONTRAINDICATED_WITH":
                self._insert_contraindicated(rel_def["df"])
            elif rel_def["type"] == "SUPPLIES":
                self._insert_supplies(rel_def["df"])

    def _insert_drugs(self, df: pd.DataFrame):
        count = 0
        for _, row in df.iterrows():
            try:
                self.conn.execute(
                    "CREATE (:Drug {code: $code, name: $name, ingredient: $ingredient, "
                    "category: $category, indication: $indication, caution_target: $caution_target, "
                    "drug_type: $drug_type, price: $price})",
                    {
                        "code": str(row["약품코드"]),
                        "name": str(row["약품명"]),
                        "ingredient": str(row["성분"]),
                        "category": str(row["분류"]),
                        "indication": str(row["적응증"]),
                        "caution_target": str(row["주의대상"]),
                        "drug_type": str(row["구분"]),
                        "price": int(row["가격"]),
                    }
                )
                count += 1
            except Exception as e:
                print(f"    Drug 삽입 오류 ({row.get('약품코드')}): {e}")
        print(f"  Drug 노드 삽입: {count}개")

    def _insert_suppliers(self, df: pd.DataFrame):
        count = 0
        for _, row in df.iterrows():
            try:
                self.conn.execute(
                    "CREATE (:Supplier {code: $code, name: $name, grade: $grade, "
                    "category: $category, start_date: $start_date, contact: $contact})",
                    {
                        "code": str(row["업체코드"]),
                        "name": str(row["업체명"]),
                        "grade": str(row["등급"]),
                        "category": str(row["담당분류"]),
                        "start_date": str(row["거래시작일"]),
                        "contact": str(row["연락처"]),
                    }
                )
                count += 1
            except Exception as e:
                print(f"    Supplier 삽입 오류 ({row.get('업체코드')}): {e}")
        print(f"  Supplier 노드 삽입: {count}개")

    def _insert_contraindicated(self, df: pd.DataFrame):
        count = 0
        for _, row in df.iterrows():
            try:
                self.conn.execute(
                    "MATCH (a:Drug {code: $from_code}), (b:Drug {code: $to_code}) "
                    "CREATE (a)-[:CONTRAINDICATED_WITH {prohibition_code: $prohibition_code, "
                    "prohibition_type: $prohibition_type, severity: $severity, reason: $reason}]->(b)",
                    {
                        "from_code": str(row["약품코드A"]),
                        "to_code": str(row["약품코드B"]),
                        "prohibition_code": str(row["금기코드"]),
                        "prohibition_type": str(row["금기유형"]),
                        "severity": str(row["심각도"]),
                        "reason": str(row["사유"]),
                    }
                )
                count += 1
            except Exception as e:
                print(f"    CONTRAINDICATED_WITH 오류: {e}")
        print(f"  CONTRAINDICATED_WITH 관계 삽입: {count}개")

    def _insert_supplies(self, df: pd.DataFrame):
        count = 0
        for _, row in df.iterrows():
            try:
                self.conn.execute(
                    "MATCH (s:Supplier {code: $supplier_code}), (d:Drug {code: $drug_code}) "
                    "CREATE (s)-[:SUPPLIES {purchase_code: $purchase_code, purchase_date: $purchase_date, "
                    "quantity: $quantity, unit_price: $unit_price, total_amount: $total_amount}]->(d)",
                    {
                        "supplier_code": str(row["업체코드"]),
                        "drug_code": str(row["약품코드"]),
                        "purchase_code": str(row["구매코드"]),
                        "purchase_date": str(row["구매일"]),
                        "quantity": int(row["수량"]),
                        "unit_price": int(row["단가"]),
                        "total_amount": int(row["총액"]),
                    }
                )
                count += 1
            except Exception as e:
                print(f"    SUPPLIES 오류: {e}")
        print(f"  SUPPLIES 관계 삽입: {count}개")

    def get_connection(self):
        return self.conn
