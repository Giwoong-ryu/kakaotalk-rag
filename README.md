# KakaoTalk RAG Pipeline

카카오톡 대화를 자동 분석하여 실행 가능한 기술 인텔리전스를 추출하고 Claude Code에 자동 적용하는 시스템

## 핵심 기능

- **자동 분석**: 카카오톡 대화를 Gemini로 분석하여 제목/맥락 생성
- **실행가능 항목 추출**: 분석 결과에서 바로 적용 가능한 기술/팁 자동 추출
- **Claude Code 통합**: hooks, skills, MCP, patterns에 자동 적용
- **트리거 기반**: "카톡 작업해줘" 한마디로 전체 파이프라인 실행

## 빠른 시작

### 1. 설치

```bash
git clone https://github.com/Giwoong-ryu/kakaotalk-rag.git
cd kakaotalk-rag

# 시스템 파일 복사
cp systems/* ~/.claude/systems/
```

### 2. 환경 변수

```bash
export GOOGLE_API_KEY="your-gemini-api-key"
```

### 3. 사용

Claude Code에서:
```
> 카톡 작업해줘
```

또는 직접 실행:
```bash
python scripts/auto_pipeline.py path/to/kakaotalk.txt
```

## 워크플로우

```
[1] 상태 확인 → 마지막 처리 날짜 확인
[2] 새 파일 감지 → 카톡 내보내기 파일 찾기
[3] 갭 분석 → 미처리 날짜 식별
[4] 대화 추출 → 날짜별 분리
[5] Gemini 분석 → 제목/맥락 생성
[6] 실행가능 항목 추출 → 적용 가능한 팁 찾기
[7] 적용 제안 → "적용하시겠습니까?"
```

## 프로젝트 구조

```
kakaotalk-rag/
├── README.md
├── systems/                    # Claude 시스템 설정
│   ├── index.json             # 트리거 매핑
│   └── tech-intel.json        # 파이프라인 설정
├── scripts/                    # 자동화 스크립트
│   ├── auto_pipeline.py       # 메인 파이프라인
│   └── analyze_with_gemini.py # Gemini 분석
├── prompts/                    # AI 프롬프트 템플릿
│   └── analysis_prompt.md
└── examples/                   # 예제
    └── sample_output.json
```

## 실행가능 항목 카테고리

| 카테고리 | 설명 | 적용 대상 |
|----------|------|-----------|
| `hooks` | Claude Code Hook 설정 | `~/.claude/state/routing.json` |
| `skills` | 새로운 Skill 추가 | `~/.claude/commands/` |
| `mcp` | MCP 서버 설정 | `~/.mcp.json` |
| `patterns` | 코딩 패턴 | `~/.claude/state/patterns.json` |
| `prompt` | 프롬프트 개선 | `~/.claude/CLAUDE.md` |

## 카카오톡 내보내기 방법

1. 카카오톡 > 채팅방 > 설정(⋮) > 채팅방 설정
2. 대화 내보내기 > 텍스트로 저장
3. 저장된 `.txt` 파일을 `카톡내용/` 폴더에 복사

## 요구사항

- Python 3.10+
- google-generativeai
- Claude Code CLI

## 출력 예시

```
## 카톡 작업 완료

### 진행 상황
- 기존: 73개 (~ 2025-12-24)
- 추가: 1개
- 현재: 74개 (~ 2025-12-25)

### 새로 발견된 실행가능 항목
1. [hooks] Claude Code 완료 시 자동 커밋 설정
2. [skills] Gemini 3 Flash 코딩 비교 스킬

적용하시겠습니까? (전체/선택/스킵)
```

## 라이선스

MIT
