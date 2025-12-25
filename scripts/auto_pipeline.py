"""
Tech Intel 자동화 파이프라인
- 마지막 처리 날짜 확인
- 새 파일에서 미처리 날짜 추출
- Gemini 분석
- 실행가능 항목 추출
- 적용 제안

사용: python auto_pipeline.py [카톡파일경로]
"""

import json
import os
import re
import sys
import time
from pathlib import Path
from datetime import datetime

# Gemini 설정
try:
    import google.generativeai as genai
    GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
    if not GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY 환경변수 필요")
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel('gemini-2.0-flash')
    GEMINI_AVAILABLE = True
except:
    GEMINI_AVAILABLE = False

# 경로 설정
BASE_DIR = Path(r"C:\Users\user\Desktop\gpt\n8n-make\RAG\kakao")
TECH_INTEL_DIR = BASE_DIR / "tech_intel"
KAKAO_DIR = BASE_DIR / "카톡내용"
INDEX_FILE = TECH_INTEL_DIR / "index_analyzed.json"
IMPLEMENTABLE_FILE = TECH_INTEL_DIR / "implementable_items.md"

# 분석 프롬프트
ANALYSIS_PROMPT = """이 카카오톡 대화를 분석해서 다음 형식으로 정리해주세요:

**요구사항**:
1. **제목**: 구체적인 실행 가능한 방법/기술을 명시
2. **맥락별 정리**: 대화에서 논의된 주제를 구분

**출력 형식** (JSON):
{{
  "title": "구체적인 실행 가능한 제목",
  "contexts": [
    {{"context_title": "맥락 제목", "content": "관련 정보"}}
  ]
}}

**대화 원문**:
{text}

위 형식의 JSON만 출력해주세요.
"""

IMPLEMENTABLE_PROMPT = """다음 대화 분석 결과에서 즉시 적용 가능한 기술/팁을 추출해주세요.

**분석 결과**:
{analysis}

**추출 기준**:
- Claude Code에 바로 적용 가능한 설정
- 새로운 Skill/Hook으로 만들 수 있는 것
- MCP 서버 설정
- 프롬프트 개선 팁
- 코딩 패턴

**출력 형식** (JSON):
{{
  "items": [
    {{
      "title": "항목 제목",
      "category": "hooks|skills|mcp|patterns|prompt",
      "description": "설명",
      "implementation": "구현 방법",
      "priority": "high|medium|low"
    }}
  ]
}}

JSON만 출력해주세요.
"""


def get_last_processed_date():
    """마지막 처리 날짜 확인"""
    if not INDEX_FILE.exists():
        return None

    with open(INDEX_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if not data['items']:
        return None

    dates = [item['date'] for item in data['items']]
    return max(dates)


def get_dates_in_file(file_path):
    """파일에서 날짜 목록 추출"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    pattern = r'-+ (\d{4})년 (\d{1,2})월 (\d{1,2})일'
    matches = re.findall(pattern, content)

    dates = []
    for year, month, day in matches:
        date_str = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        dates.append(date_str)

    return sorted(set(dates))


def extract_date_conversation(file_path, target_date):
    """특정 날짜의 대화만 추출"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 대상 날짜 파싱
    year, month, day = target_date.split('-')

    # 시작 패턴
    start_pattern = f'-+ {year}년 {int(month)}월 {int(day)}일'
    start_match = re.search(start_pattern, content)

    if not start_match:
        return None

    # 다음 날짜까지 또는 파일 끝까지
    remaining = content[start_match.end():]
    next_date = re.search(r'-+ \d{4}년 \d{1,2}월 \d{1,2}일', remaining)

    if next_date:
        text = remaining[:next_date.start()]
    else:
        text = remaining

    return text.strip()


def extract_messages(text):
    """메시지 추출"""
    msg_pattern = r'\[(.+?)\] \[(오전|오후) (\d{1,2}):(\d{2})\] (.+?)(?=\n\[|\n----|$)'
    messages = []

    for match in re.finditer(msg_pattern, text, re.DOTALL):
        speaker = match.group(1)
        content = match.group(5).strip()

        if speaker == "오픈채팅봇":
            continue
        if "님이 들어왔습니다" in content or "님이 나갔습니다" in content:
            continue

        messages.append({"speaker": speaker, "text": content[:300]})

    return messages


def analyze_with_gemini(text):
    """Gemini로 분석"""
    if not GEMINI_AVAILABLE:
        return None

    try:
        prompt = ANALYSIS_PROMPT.format(text=text[:25000])
        response = model.generate_content(prompt)
        result = response.text.strip()

        if result.startswith('```'):
            parts = result.split('```')
            if len(parts) >= 2:
                result = parts[1]
                if result.startswith('json'):
                    result = result[4:].strip()

        return json.loads(result)
    except Exception as e:
        print(f"   분석 오류: {e}")
        return None


def extract_implementable(analysis_results):
    """실행가능 항목 추출"""
    if not GEMINI_AVAILABLE or not analysis_results:
        return []

    try:
        prompt = IMPLEMENTABLE_PROMPT.format(analysis=json.dumps(analysis_results, ensure_ascii=False))
        response = model.generate_content(prompt)
        result = response.text.strip()

        if result.startswith('```'):
            parts = result.split('```')
            if len(parts) >= 2:
                result = parts[1]
                if result.startswith('json'):
                    result = result[4:].strip()

        data = json.loads(result)
        return data.get('items', [])
    except:
        return []


def run_pipeline(source_file=None):
    """전체 파이프라인 실행"""
    print("=" * 60)
    print("🔄 Tech Intel 자동화 파이프라인")
    print("=" * 60)

    # Step 1: 마지막 처리 날짜 확인
    print("\n[1/6] 상태 확인...")
    last_date = get_last_processed_date()

    with open(INDEX_FILE, 'r', encoding='utf-8') as f:
        existing_data = json.load(f)
    existing_count = len(existing_data['items'])

    print(f"   마지막 처리: {last_date}")
    print(f"   기존 항목: {existing_count}개")

    # Step 2: 새 파일 감지
    print("\n[2/6] 새 파일 감지...")
    if source_file:
        files = [Path(source_file)]
    else:
        files = sorted(KAKAO_DIR.glob("KakaoTalk_*.txt"), key=lambda x: x.stat().st_mtime, reverse=True)

    if not files:
        print("   ⚠️ 카톡 파일 없음")
        return

    latest_file = files[0]
    print(f"   최신 파일: {latest_file.name}")

    # Step 3: 갭 분석
    print("\n[3/6] 갭 분석...")
    file_dates = get_dates_in_file(latest_file)
    existing_dates = [item['date'] for item in existing_data['items']]
    missing_dates = [d for d in file_dates if d > last_date] if last_date else file_dates

    print(f"   파일 내 날짜: {file_dates[0]} ~ {file_dates[-1]}")
    print(f"   미처리 날짜: {len(missing_dates)}개")

    if not missing_dates:
        print("\n✅ 모든 날짜가 이미 처리되었습니다!")
        return {"status": "up_to_date", "count": existing_count, "last_date": last_date}

    for d in missing_dates:
        print(f"      - {d}")

    # Step 4: 대화 추출 및 분석
    print(f"\n[4/6] 대화 추출 및 Gemini 분석...")
    new_items = []
    all_analyses = []

    for date in missing_dates:
        print(f"\n   📅 {date} 처리 중...")

        text = extract_date_conversation(latest_file, date)
        if not text or len(text) < 500:
            print(f"      스킵 (내용 부족)")
            continue

        messages = extract_messages(text)
        if len(messages) < 10:
            print(f"      스킵 (메시지 {len(messages)}개)")
            continue

        # Gemini 분석
        analysis = analyze_with_gemini(text)
        if analysis:
            print(f"      ✅ 분석 완료: {analysis['title'][:40]}...")
            all_analyses.append(analysis)
        else:
            analysis = {"title": f"{date} 대화", "contexts": []}

        # 항목 생성
        speakers = list(set([m['speaker'] for m in messages]))
        item = {
            "id": f"kakao-{date}-001",
            "source": "kakao",
            "date": date,
            "title": analysis['title'],
            "score": min(len(messages) * 2 + 100, 300),
            "quality": 8,
            "message_count": len(messages),
            "speaker_count": len(speakers),
            "speakers": speakers[:30],
            "full_text": text[:30000],
            "messages": messages[:100],
            "analyzed": {
                "title": analysis['title'],
                "contexts": analysis.get('contexts', []),
                "analyzed_at": time.strftime('%Y-%m-%d %H:%M:%S')
            }
        }
        new_items.append(item)
        time.sleep(2)  # Rate limit

    # Step 5: Index 업데이트
    print(f"\n[5/6] Index 업데이트...")
    existing_data['items'].extend(new_items)
    existing_data['meta']['total_sources'] = len(existing_data['items'])
    existing_data['meta']['analyzed_at'] = time.strftime('%Y-%m-%d %H:%M:%S')

    with open(INDEX_FILE, 'w', encoding='utf-8') as f:
        json.dump(existing_data, f, indent=2, ensure_ascii=False)

    new_count = len(new_items)
    total_count = len(existing_data['items'])
    current_date = max([item['date'] for item in existing_data['items']])

    print(f"   저장 완료: {existing_count} → {total_count}개")

    # Step 6: 실행가능 항목 추출
    print(f"\n[6/6] 실행가능 항목 추출...")
    implementable = extract_implementable(all_analyses) if all_analyses else []

    if implementable:
        print(f"   발견: {len(implementable)}개")
        for item in implementable:
            print(f"      [{item['category']}] {item['title']}")
    else:
        print("   발견된 항목 없음")

    # 결과 반환
    result = {
        "status": "completed",
        "prev_count": existing_count,
        "prev_date": last_date,
        "new_count": new_count,
        "total_count": total_count,
        "current_date": current_date,
        "new_dates": [item['date'] for item in new_items],
        "implementable": implementable
    }

    # 결과 출력
    print("\n" + "=" * 60)
    print("✅ 완료!")
    print("=" * 60)
    print(f"기존: {existing_count}개 (~ {last_date})")
    print(f"추가: {new_count}개")
    print(f"현재: {total_count}개 (~ {current_date})")

    if implementable:
        print(f"\n📌 적용 가능한 항목 {len(implementable)}개:")
        for i, item in enumerate(implementable, 1):
            print(f"   {i}. [{item['priority']}] {item['title']}")
            print(f"      카테고리: {item['category']}")
            print(f"      {item['description'][:60]}...")

    return result


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else None
    run_pipeline(source)
