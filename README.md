# 🎮 VCTNews_discordBot
> **VALORANT Champions Tour(VCT)**의 최신 뉴스 크롤링 및 실시간 경기 결과 스탯을 디스코드 채널로 자동 전달해 주는 비동기 디스코드 봇입니다.
---
## 🚀 주요 기능 (Key Features)

### 1. VCT 최신 뉴스 크롤링 및 자동 번역
* 해외 발로란트 뉴스를 실시간으로 크롤링합니다.
* googletrans 비동기 라이브러리를 활용해 영문 뉴스 제목을 국문으로 자동 번역하여 디스코드 Embed 형태로 송출합니다.

### 2. VCT 경기 결과 및 상세 스탯 시각화
* 종료된 VCT 경기 데이터를 API로부터 파싱하여 스코어와 이벤트를 정리합니다.
* 디스코드 Embed 메시지와 실시간 경기 결과 스탯 이미지를 하나의 채널에 깔끔하게 전송합니다.

### 3. VCT 경기 예정과 결과
* Embed 메시지에 수록된 버튼을 클릭하면 경기 예정과 경기 결과를 간략하게 알려줍니다.
* 해당 메세지는 본인만 볼 수 있는 메시지로 전송되고, 경기 예정 5경기, 경기 결과 5경기를 요약해줍니다.

---
## 🎨 시스템 아키텍처 및 데이터 흐름
``` Plaintext
[API / Web Source] ──(비동기 요청)──> [modules/api.py] 
                                             │ (Data Parsing & 인덱스 방어)
                                             ▼
[main.py (Tasks Loop)] <──(데이터 반환)── [match_result()]
        │
        ├─> [match.py] ──> Playwright 가상 브라우저 구동 ──> 스크린샷 캡처
        │                                                     │
        └─> [Discord API] <─── (Embed + 이미지 버퍼 전송) ────────┘
```

``` Plaintext
[ VLR.gg (원본 소스) ]
          │
          │ (실시간 크롤링 및 JSON 가공)
          ▼
[ Vercel 클라우드 (Bun/TS API) ]
          │
          │ (비동기 HTTP GET 요청)
          ▼
[ modules/api.py ] 
          │ 
          │ (Data Parsing & NoneType 인덱스 방어)
          ▼
[ match_result() / posting_vct_result() ]
          │
          │ (가공된 데이터 반환)
          ▼
[ main.py (Tasks Loop / Interaction) ] ─────────────────────────┐
          │                                                     ▼
          ├───▶ [ modules/match.py ]                       [ news.py ]
          │            │                                        │
          │            │ (가상 브라우저로 구동)                      │
          │            ▼                                        ▼
          │       [ VLR 경기 결과 페이지 접속 ]               [ 뉴스 페이지 번역 ]
          │            │                                        │
          │            │ (디스코드용 스크린샷 크롭 및 캡처)             │
          │            ▼                                        │
          │       [ 이미지 버퍼 (Bytes) 생성 ]                      │
          │            │                                        │
          │            └────────────────────────────────────────┐
          │                                                     │
          └─▶ [ Discord API ] ◀─────────────────────────────────┘
                       │ (Embed + 생성된 이미지 첨부 파일 전송)
                       │ (ephemeral=True / inline=False / timeout=None)
                       ▼
             [ 디스코드 사용자 화면 ]
``` 
---

## 📂 프로젝트 구조 (Project Structure)
``` Plaintext
VCTNews_discordBot/
├── .botvenv/               # 가상 환경
├── modules/
│   ├── __init__.py         # modules 내부 파일 모듈화
│   ├── api.py              # VCT 경기 데이터 호출 및 정제
│   ├── botlogging.py       # Bot 동작 로그들을 기록(보완 필요)
│   ├── main.py             # 디스코드 봇 메인 실행 파일 & 자동화 루프 관리
│   ├── match.py            # Playwright 기반 스크린샷 캡처 로직
│   ├── news.py             # VCT 뉴스 크롤링 로직
│   └── translate.py        # 텍스트 번역 모듈
├── __main__.py             # Bot 구동 시작부분
├── security.json           # 중요 정보 관리
├── requirements.txt        # 프로젝트에 사용한 패키지들
└── README.md               # 프로젝트 레포지토리 설명서
```

## 📝 실행 방법 (How to Run)
의존성 라이브러리 및 브라우저 설치:
```
Bash
pip install -r requirements.txt
playwright install chromium
```

봇 실행:
```
Bash
python modules/main.py
```