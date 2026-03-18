# 데이터 → 온톨로지 변환 사례

## 원본 CSV 데이터

### 약품정보.csv → Drug 노드

| 약품코드 | 약품명 | 성분 | 분류 | 적응증 | 주의대상 | 구분 | 가격 |
|---------|--------|------|------|--------|---------|------|------|
| D001 | 타이레놀 | 아세트아미노펜 | 해열진통제 | 두통, 발열 | 간질환자 | 일반 | 8500 |
| D002 | 아스피린 | 아세틸살리실산 | 해열진통제 | 두통, 항혈전 | 임산부 | 일반 | 5000 |
| D008 | 암로디핀 | 암로디핀베실산염 | 혈압약 | 고혈압 | 간질환자 | 전문 | 12000 |

### 공급업체정보.csv → Supplier 노드

| 업체코드 | 업체명 | 등급 | 담당분류 |
|---------|--------|------|---------|
| S001 | 한국제약 | A | 해열진통제 |
| S002 | 메디팜 | B | 항생제 |

### 병용금기.csv → CONTRAINDICATED_WITH 관계

| 약품코드A | 약품코드B | 금기유형 | 심각도 | 사유 |
|---------|---------|---------|-------|------|
| D002 | D003 | NSAIDs 중복 | 높음 | 위장 출혈 위험 |
| D002 | D004 | NSAIDs 중복 | 높음 | 위장 출혈 위험 |

### 구매이력.csv → SUPPLIES 관계

| 업체코드 | 약품코드 | 수량 | 단가 | 총액 |
|---------|---------|------|------|------|
| S001 | D001 | 100 | 8500 | 850000 |
| S001 | D002 | 200 | 5000 | 1000000 |

---

## 그래프 온톨로지 변환 결과

```
[ Drug: 타이레놀 ]                    [ Drug: 아스피린 ]
  code: "D001"                          code: "D002"
  ingredient: "아세트아미노펜"            ingredient: "아세틸살리실산"
  category: "해열진통제"                 category: "해열진통제"
  caution_target: "간질환자"             caution_target: "임산부"
  price: 8500                           price: 5000
        ▲                                     |
        | SUPPLIES                            | CONTRAINDICATED_WITH
        | (quantity: 100,                     | (severity: "높음",
        |  total_amount: 850000)              |  reason: "위장 출혈 위험")
        |                                     ▼
[ Supplier: 한국제약 ]               [ Drug: 이부프로펜 ]
  code: "S001"                          code: "D003"
  grade: "A"                            ingredient: "이부프로펜"
  category: "해열진통제"                 category: "해열진통제"
```

---

## 구축 결과 요약

| 항목 | 수량 |
|------|------|
| Drug 노드 | 20개 |
| Supplier 노드 | 6개 |
| CONTRAINDICATED_WITH 관계 | 15개 |
| SUPPLIES 관계 | 30개 |
| Vector 청크 (ChromaDB) | 16개 |

---

## 그래프가 가능하게 하는 질의 예시

```cypher
-- 아스피린과 병용금기인 약품 조회
MATCH (a:Drug)-[r:CONTRAINDICATED_WITH]->(b:Drug)
WHERE a.name CONTAINS '아스피린'
RETURN b.name, r.severity, r.reason

-- 혈압약을 납품하는 공급업체 조회
MATCH (s:Supplier)-[:SUPPLIES]->(d:Drug)
WHERE d.category = '혈압약'
RETURN DISTINCT d.name, s.name, s.grade
```

관계형 DB에서는 JOIN이 필요한 질의가 그래프 DB에서는 **노드를 따라가는 탐색**으로 자연스럽게 표현됩니다.

---

## 텍스트 문서 목록 (ChromaDB)

| 파일 | 내용 |
|------|------|
| 타이레놀_설명.txt | 성분, 복용법, 과다복용 주의 |
| 아스피린_설명.txt | 항혈전 작용, 금기, 상호작용 |
| 항생제_복용_가이드.txt | 내성 예방, 완료 복용 원칙 |
| 임산부_금기약물_가이드.txt | 임신 중 금기 약물 목록 |
| 당뇨환자_약물_가이드.txt | 혈당 영향 약물 주의사항 |
| 고혈압_약물_가이드.txt | 혈압약 종류, 병용 주의 |
