"""
Tech Intel Hub - Gemini 3.0 Flash Conversation Analyzer

목적:
1. 57개 대화를 Gemini 3 Flash로 분석
2. 구체적인 실행 가능한 제목 생성
3. 맥락별로 정리된 내용 생성 (잡담 제거, 핵심만 유지)

모델: gemini-3-flash-preview
가격: $0.50/1M input, $3/1M output
"""

import json
import os
import time
from pathlib import Path
import google.generativeai as genai

# API 키 설정 (환경변수 필수)
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다.")

genai.configure(api_key=GOOGLE_API_KEY)

# 경로 설정
BASE_DIR = Path(r"C:\Users\user\Desktop\gpt\n8n-make\RAG\kakao\tech_intel")
INDEX_FILE = BASE_DIR / "index.json"
OUTPUT_FILE = BASE_DIR / "index_analyzed.json"

# Gemini 3 Flash 모델 설정
model = genai.GenerativeModel('gemini-3-flash-preview')

# 분석 프롬프트
ANALYSIS_PROMPT = """이 카카오톡 대화를 분석해서 다음 형식으로 정리해주세요:

**요구사항**:
1. **제목**: 구체적인 실행 가능한 방법/기술을 명시 (예: "Claude Code를 MCP 서버로 사용해서 Codex/Gemini에 도구 빌려주기")
   - ❌ 나쁜 예: "claude, api - 트러블슈팅"
   - ✅ 좋은 예: "n8n에서 Gemini 2.5 Flash API를 HTTP Request로 호출하는 방법"

2. **맥락별 정리**: 대화에서 논의된 서로 다른 맥락(주제)를 구분하여 정리
   - 각 맥락마다 `[맥락 N: 구체적 제목]` 형식으로 시작
   - 해당 맥락과 관련된 **모든 정보**를 포함 (요약 금지!)
   - 링크, 코드, 에러 메시지, 해결 방법 등 모두 유지
   - 관련 없는 잡담, 인사, 이모지만 있는 메시지는 제거

**출력 형식** (JSON):
{{
  "title": "구체적인 실행 가능한 제목",
  "contexts": [
    {{
      "context_title": "맥락 1 제목",
      "content": "해당 맥락의 모든 관련 정보 (원문 형식 유지)"
    }},
    {{
      "context_title": "맥락 2 제목",
      "content": "해당 맥락의 모든 관련 정보"
    }}
  ]
}}

**대화 원문**:
{conversation_text}

위 형식의 JSON만 출력해주세요 (다른 설명 없이).
"""

def analyze_conversation(conv_text, conv_id):
    """단일 대화 분석"""
    try:
        prompt = ANALYSIS_PROMPT.format(conversation_text=conv_text)

        print(f"   Analyzing: {conv_id}")
        response = model.generate_content(prompt)

        # JSON 파싱
        result_text = response.text.strip()

        # Markdown code block 제거 (```json ... ```)
        if result_text.startswith('```'):
            parts = result_text.split('```')
            if len(parts) >= 2:
                result_text = parts[1]
                if result_text.startswith('json'):
                    result_text = result_text[4:].strip()

        result = json.loads(result_text)

        print(f"      [OK] Title: {result['title'][:60]}...")
        print(f"      [OK] Contexts: {len(result['contexts'])} found")

        return result

    except json.JSONDecodeError as e:
        print(f"      [ERROR] JSON parsing failed: {e}")
        return None
    except Exception as e:
        print(f"      [ERROR] Analysis failed: {e}")
        return None

def main():
    print("=" * 80)
    print("Gemini 3 Flash Conversation Analyzer")
    print("=" * 80)

    # 인덱스 로드
    print("\n[1/3] Loading index.json...")
    with open(INDEX_FILE, 'r', encoding='utf-8') as f:
        index_data = json.load(f)

    total_items = len(index_data['items'])
    print(f"   [OK] Loaded {total_items} conversations")

    # 분석 실행
    print(f"\n[2/3] Analyzing conversations with Gemini 3 Flash...")
    print(f"   Model: gemini-3-flash-preview")
    print(f"   Rate: ~1 req/sec (안전하게)")
    print("")

    analyzed_count = 0
    failed_count = 0

    # 전체 처리 (이미 분석된 건 스킵)
    for i, item in enumerate(index_data['items'], 1):
        print(f"\n[{i}/{total_items}] Processing: {item['id']}")

        # Gemini 분석
        result = analyze_conversation(item['full_text'], item['id'])

        if result:
            # 분석 결과 추가
            item['analyzed'] = {
                'title': result['title'],
                'contexts': result['contexts'],
                'analyzed_at': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            analyzed_count += 1
        else:
            # 분석 실패 시 원본 제목 유지
            item['analyzed'] = {
                'title': item['title'],
                'contexts': [
                    {
                        'context_title': '원본 대화',
                        'content': item['full_text']
                    }
                ],
                'analyzed_at': None,
                'error': True
            }
            failed_count += 1

        # Rate limiting (1 req/sec)
        if i < total_items:
            time.sleep(1)

    # 결과 저장
    print(f"\n[3/3] Saving analyzed index...")

    # 메타 정보 업데이트
    index_data['meta']['analyzed_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
    index_data['meta']['analysis_model'] = 'gemini-3-flash-preview'
    index_data['meta']['analyzed_count'] = analyzed_count
    index_data['meta']['failed_count'] = failed_count

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(index_data, f, indent=2, ensure_ascii=False)

    print(f"   [OK] Saved: {OUTPUT_FILE}")

    # 통계 출력
    print("\n" + "=" * 80)
    print("Analysis Complete!")
    print("=" * 80)
    print(f"Total: {total_items}")
    print(f"Success: {analyzed_count}")
    print(f"Failed: {failed_count}")
    print(f"\nOutput: {OUTPUT_FILE}")
    print("\nNext step: Update viewer to use analyzed content")

if __name__ == "__main__":
    main()
