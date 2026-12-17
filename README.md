# EQAptimpact

**신빙도조사(외부정도관리) 검사결과의 주간 추세 분석 및 시각화 프로그램**

임상검사실의 검사결과 데이터를 입력 받아 마지막으로 신빙도 acceptable을 받은 주부터 unacceptable을 받은 조사주 사이의 검사항목별 **주간(weekly) median·mean 추세**를 그래프와 표로 시각화하는 Windows 데스크톱 프로그램입니다. 나아가 신빙도 조사주와 마지막 acceptable 조사주의 검사결과를 **Wilcoxon rank-sum 검정**으로 비교하여, 신빙도조사 시점 전후의 검사 상태 변화를 통계적으로 확인할 수 있습니다.

---

## 📌 주요 기능

- **엑셀 파일 입력**: `결과일시`·`검사항목`·`검사결과` 열이 있는 엑셀 파일을 불러옵니다.
- **주간 통계 집계**: 일요일~토요일 기준으로 각 주의 median, mean, 검사 건수(n)를 검사항목별로 계산합니다.
- **추세 그래프**: 검사항목마다 weekly median·mean 선과 각각의 **추세선**을 그립니다.
- **신빙도 조사주 강조**: 신빙도 조사일이 포함된 주의 median·mean 지점을 **화살표**로 표시합니다.
- **통계 비교(p-value)**: 신빙도 조사주와 마지막 acceptable 조사주의 검사결과 원자료를 **Wilcoxon rank-sum 검정**으로 비교하여 p-value를 그래프에 표시합니다.
- **결과 저장**: 그래프(PNG)와 주간 통계표(엑셀)를 저장할 수 있습니다.
- **간편 배포**: Python 설치 없이 단일 실행파일(.exe)로 실행됩니다.

---

## 🖥️ 화면 예시

![프로그램 화면](screenshot.png)

> 검사항목별 주간 median·mean 추세와 선형회귀 추세선, 신빙도 조사주·마지막 acceptable 조사주 화살표 표시,
> Wilcoxon rank-sum 검정 p-value, 그리고 하단의 주간 통계표를 한 화면에서 확인할 수 있습니다.

---

## 🚀 사용 방법

### 1. 데이터 준비
엑셀 파일의 **첫 행(제목행)** 에 다음 세 열이 **정확히** 있어야 합니다 (띄어쓰기 주의).

| 결과일시 | 검사항목 | 검사결과 |
|---------|---------|---------|
| 2026-01-05 | Glucose | 100 |
| 2026-01-06 | Na | 140 |

- `결과일시`: 검사 결과 일시(날짜)
- `검사항목`: 검사 항목명 (여러 종류 가능)
- `검사결과`: 숫자 결과값 (숫자가 아닌 값·날짜 오류는 자동 제외)

### 2. 실행 및 분석
1. `WeeklyQCGraph.exe`를 **더블클릭**하여 실행합니다.
   - 첫 실행 시 SmartScreen 경고가 뜨면 **"추가 정보 → 실행"** 을 클릭합니다.
2. **[엑셀 파일 선택]** 으로 데이터 파일을 엽니다.
3. **신빙도 조사일** 을 입력합니다 (예: `2026-03-15`).
4. (선택) **마지막 ACCEPTABLE 신빙도 조사일** 을 입력하면 두 시점을 통계 비교합니다.
5. **검사항목** 을 선택하고 **[분석 실행]** 을 클릭합니다.
6. 화면에서 **그래프와 표** 를 확인하고, 필요하면 **[그래프 저장]** / **[표 저장(엑셀)]** 으로 내보냅니다.

---

## 🛠️ 구현 환경

| 구분 | 기술 | 버전 |
|------|------|------|
| 언어 | Python | 3.14 |
| GUI | tkinter (Tk) | 8.6 |
| 데이터 처리 | pandas | 3.0.3 |
| 수치 연산 | numpy | 2.4.6 |
| 엑셀 입출력 | openpyxl | 3.1.5 |
| 시각화 | matplotlib | 3.10.9 |
| 통계 분석 | scipy | 1.17.1 |
| 배포 패키징 | PyInstaller | 6.21.0 |

**핵심:** Python 3.14 · Windows 데스크톱 GUI(tkinter) · pandas/numpy(데이터 분석) · matplotlib(시각화) · scipy(Wilcoxon 검정) · PyInstaller로 단일 실행파일(.exe) 배포

---

## 📂 프로젝트 구조

```
EQAptimpact/
├── run.py                  # 실행 진입점 (python run.py)
├── requirements.txt        # 의존성 목록
├── src/
│   ├── app.py              # tkinter GUI
│   ├── data_loader.py      # 엑셀 로드·검증·정제
│   ├── weekly_stats.py     # 주간 집계 + Wilcoxon rank-sum 검정
│   ├── plotter.py          # 항목별 그래프 생성
│   └── exporter.py         # PNG / 엑셀 저장
├── tests/                  # pytest 단위 테스트
└── docs/                   # 설계 문서 및 구현 계획
```

---

## 💻 소스코드로 직접 실행하기

```bash
# 1) 의존성 설치
pip install -r requirements.txt

# 2) 실행
python run.py
```

### 실행파일(.exe) 빌드
```bash
python -m PyInstaller --onefile --windowed --name WeeklyQCGraph run.py
# 생성 위치: dist/WeeklyQCGraph.exe
```

### 테스트 실행
```bash
python -m pytest -v
```

---

## 🧪 개발 방식

핵심 로직(데이터 정제, 주간 집계, 통계 검정, 그래프 생성, 저장)은 각각 독립 모듈로 분리하고, **테스트 주도 개발(TDD)** 방식으로 pytest 단위 테스트를 작성하여 검증하였습니다.
