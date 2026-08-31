"""
codex_agent.py
카카오페이증권 하이브리드 금융 에이전트 - Codex(Claude) 에이전트

plugin.json에 정의된 도구(tool_use)를 Anthropic SDK로 연결하여
백엔드 연산 → Claude 리포트 렌더링을 자동 처리한다.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import anthropic
import httpx
from dotenv import load_dotenv

# 프로젝트 루트의 .env 파일 로드 (없으면 환경변수를 그대로 사용)
load_dotenv(Path(__file__).parent.parent / ".env")

sys.path.insert(0, os.path.dirname(__file__))
from logger import AgentLogger

# ---------------------------------------------------------------------------
# 설정
# ---------------------------------------------------------------------------

PLUGIN_JSON = Path(__file__).parent / ".codex-plugin" / "plugin.json"
SKILL_MD = Path(__file__).parent.parent / "SKILL.md"
API_BASE = "http://localhost:8000"
MODEL = "claude-sonnet-4-6"


# ---------------------------------------------------------------------------
# plugin.json → Anthropic tool 스키마 변환
# ---------------------------------------------------------------------------

def load_tools_from_plugin() -> list[dict]:
    """plugin.json의 tools 배열을 Anthropic tool_use 형식으로 변환한다."""
    with open(PLUGIN_JSON, encoding="utf-8") as f:
        plugin = json.load(f)

    tools = []
    for t in plugin["tools"]:
        tools.append({
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["input_schema"],
        })
    return tools


def load_skill_prompt() -> str:
    """SKILL.md를 읽어 시스템 프롬프트로 반환한다."""
    with open(SKILL_MD, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------------------
# 도구 실행 — plugin.json endpoint 매핑에 따라 FastAPI 서버를 HTTP 호출
# ---------------------------------------------------------------------------

def execute_tool(tool_name: str, tool_input: dict) -> dict:
    """
    Claude가 요청한 tool_name을 plugin.json의 endpoint와 매핑하여 실제 API를 호출한다.
    모든 수치 연산은 백엔드 서버에서 처리되며, 반환값을 그대로 Claude에 전달한다.
    """
    with open(PLUGIN_JSON, encoding="utf-8") as f:
        plugin = json.load(f)

    tool_def = next((t for t in plugin["tools"] if t["name"] == tool_name), None)
    if not tool_def:
        raise ValueError(f"[codex_agent] plugin.json에 '{tool_name}' 도구가 없습니다.")

    endpoint = tool_def["endpoint"]
    method = tool_def["method"].upper()

    # URL 경로 파라미터 치환 (예: /user/{user_id}/profile)
    for key, val in tool_input.items():
        endpoint = endpoint.replace(f"{{{key}}}", str(val))

    url = API_BASE + endpoint

    with httpx.Client(timeout=30) as client:
        if method == "GET":
            resp = client.get(url)
        else:
            resp = client.post(url, json=tool_input)

    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# 메인 에이전트 루프
# ---------------------------------------------------------------------------

def run_codex_agent(user_id: str, spending_logs: list[str]) -> str:
    """
    Codex 에이전트 실행 파이프라인:
      1. SKILL.md → 시스템 프롬프트 로드
      2. plugin.json → Anthropic 도구 목록 로드
      3. Claude에게 유저 메시지 전송
      4. tool_use 루프: Claude가 도구를 호출 → 백엔드 API 실행 → 결과 반환
      5. 최종 리포트 출력 및 로깅
    """
    client = anthropic.Anthropic()
    tools = load_tools_from_plugin()
    system_prompt = load_skill_prompt()

    user_message = (
        f"user_id: {user_id}\n"
        f"이번 달 소비 내역: {spending_logs}\n\n"
        "위 소비 내역을 바탕으로 마이데이터 기반 자산 분석 리포트를 작성해 주세요. "
        "반드시 get_user_investment_profile → analyze_spending_and_match_stocks → "
        "get_cross_selling_benefit 순서로 도구를 호출하여 백엔드 데이터를 확보한 뒤 리포트를 작성하세요."
    )

    messages: list[dict] = [{"role": "user", "content": user_message}]

    with AgentLogger(user_id=user_id) as agent_logger:
        final_report = ""
        portfolio_data = []
        cross_selling_targets = []

        # tool_use 루프 — Claude가 stop_reason="end_turn"을 반환할 때까지 반복
        while True:
            response = client.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=system_prompt,
                tools=tools,
                messages=messages,
            )

            # 어시스턴트 응답을 메시지 히스토리에 추가
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                # 텍스트 블록에서 최종 리포트 추출
                for block in response.content:
                    if hasattr(block, "text"):
                        final_report = block.text
                break

            if response.stop_reason == "tool_use":
                tool_results = []

                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    print(f"  [도구 호출] {block.name}({json.dumps(block.input, ensure_ascii=False)})")

                    try:
                        result = execute_tool(block.name, block.input)
                    except Exception as e:
                        result = {"error": str(e)}

                    # 포트폴리오 / 크로스셀링 데이터 캡처 (로깅용)
                    if block.name == "analyze_spending_and_match_stocks":
                        portfolio_data = result.get("portfolio", [])
                    if block.name == "get_cross_selling_benefit":
                        cross_selling_targets = [b["kakao_service"] for b in result]

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False),
                    })

                messages.append({"role": "user", "content": tool_results})

        # 에이전틱 궤적 로깅
        agent_logger.record(
            risk_grade_verified=True,
            input_spending_keywords=spending_logs,
            allocated_portfolio_array=portfolio_data,
            cross_selling_target_group=cross_selling_targets,
        )

    return final_report


# ---------------------------------------------------------------------------
# 로컬 실행 예시
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    DEMO_USER = "user_001"
    DEMO_SPENDING = ["카카오T 대리", "배달의민족", "넷플릭스 월정액"]

    print("=" * 60)
    print(f"[카카오페이증권 AI] 에이전트 실행 — {DEMO_USER}")
    print(f"소비 내역: {DEMO_SPENDING}")
    print("=" * 60)
    print("(API 서버가 localhost:8000에서 실행 중이어야 합니다)\n")

    report = run_codex_agent(user_id=DEMO_USER, spending_logs=DEMO_SPENDING)

    print("\n" + "=" * 60)
    print("[최종 리포트]")
    print("=" * 60)
    print(report)
