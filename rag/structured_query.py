"""
pandas 기반 구조화 쿼리 - 집계, 필터, 정렬
"""
import os
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

CSV_DIR = os.getenv("CSV_DIR", "data/csv")


def get_csv_path(filename: str) -> str:
    base = os.path.join(os.path.dirname(os.path.dirname(__file__)), CSV_DIR)
    return os.path.join(base, filename)


def load_csv(filename: str) -> pd.DataFrame:
    return pd.read_csv(get_csv_path(filename), encoding="utf-8")


# 질문 라우팅용 키워드
STRUCTURED_KEYWORDS = [
    "재고", "부족", "유통기한", "TOP", "많이", "적게", "순위", "총액",
    "평균", "합계", "몇 개", "몇개", "가장", "분석", "통계", "처방",
    "판매량", "구매량", "금액",
]


def is_structured_query(question: str) -> bool:
    return any(kw in question for kw in STRUCTURED_KEYWORDS)


def query_inventory_shortage() -> pd.DataFrame:
    df = load_csv("재고정보.csv")
    return df[df["재고상태"] == "부족"][["약품명", "현재수량", "최소재고", "유통기한"]]


def query_top_sales(n: int = 5) -> pd.DataFrame:
    df = load_csv("판매이력.csv")
    return (
        df.groupby("약품명")["수량"]
        .sum()
        .reset_index()
        .rename(columns={"수량": "총판매량"})
        .sort_values("총판매량", ascending=False)
        .head(n)
    )


def query_supplier_total(grade: str = None) -> pd.DataFrame:
    구매 = load_csv("구매이력.csv")
    공급업체 = load_csv("공급업체정보.csv")
    merged = 구매.merge(공급업체[["업체코드", "등급"]], on="업체코드")
    if grade:
        merged = merged[merged["등급"] == grade]
    return (
        merged.groupby(["업체명", "등급"])["총액"]
        .sum()
        .reset_index()
        .rename(columns={"총액": "구매총액"})
        .sort_values("구매총액", ascending=False)
    )


def query_expiry_soon(days: int = 180) -> pd.DataFrame:
    df = load_csv("재고정보.csv")
    df["유통기한"] = pd.to_datetime(df["유통기한"])
    cutoff = pd.Timestamp.now() + pd.Timedelta(days=days)
    return df[df["유통기한"] <= cutoff][["약품명", "현재수량", "유통기한", "재고상태"]].sort_values("유통기한")


def query_prescription_ratio() -> pd.DataFrame:
    df = load_csv("판매이력.csv")
    return (
        df.groupby(["약품명", "처방여부"])["수량"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )


def run_query(question: str) -> tuple[str, pd.DataFrame | None]:
    """질문을 분석해서 적절한 쿼리 실행"""

    if "재고" in question and ("부족" in question or "없" in question):
        df = query_inventory_shortage()
        summary = f"재고 부족 약품은 총 {len(df)}개입니다."
        return summary, df

    if "유통기한" in question and ("임박" in question or "곧" in question or "6개월" in question):
        df = query_expiry_soon(180)
        summary = f"6개월 내 유통기한 도래 약품은 {len(df)}개입니다."
        return summary, df

    if "많이" in question and "팔" in question or "TOP" in question or "판매" in question and "순위" in question:
        n = 5
        for token in ["3", "5", "10"]:
            if token in question:
                n = int(token)
                break
        df = query_top_sales(n)
        summary = f"판매량 상위 {n}개 약품입니다."
        return summary, df

    if "총액" in question or "구매" in question and ("금액" in question or "얼마" in question):
        grade = None
        for g in ["A", "B", "C"]:
            if f"{g}등급" in question:
                grade = g
                break
        df = query_supplier_total(grade)
        label = f"{grade}등급 " if grade else "전체 "
        summary = f"{label}공급업체 구매 총액입니다."
        return summary, df

    if "처방" in question and ("비율" in question or "얼마" in question or "몇" in question):
        df = query_prescription_ratio()
        summary = "약품별 처방/비처방 판매량입니다."
        return summary, df

    if "재고" in question:
        df = load_csv("재고정보.csv")[["약품명", "현재수량", "최소재고", "재고상태"]]
        summary = "전체 재고 현황입니다."
        return summary, df

    return None, None
