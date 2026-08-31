#!/usr/bin/env python3
"""
Multi-company log saver.
Stop/SessionEnd 훅에서 호출되어 세션 로그를 각 회사 폴더의 logs/ 에 동시 저장한다.
"""
import json
import os
import shutil
import sys

ALL_COMPANIES = ["musinsa", "myrealtrip", "kakaopayscurities"]


def _get_active_company(project_dir: str) -> str:
    """active_company.txt 에서 현재 작업 중인 회사명을 읽는다."""
    config_path = os.path.join(project_dir, "tools", "active_company.txt")
    try:
        with open(config_path, encoding="utf-8") as f:
            company = f.read().strip()
        if company in ALL_COMPANIES:
            return company
        print(f"save_log_multi: 알 수 없는 회사명 '{company}', musinsa로 대체", file=sys.stderr)
    except Exception as exc:
        print(f"save_log_multi: active_company.txt 읽기 실패: {exc}", file=sys.stderr)
    return ALL_COMPANIES[0]

_CODEX_CONV_EVENTS = ("user_message", "agent_message")
_CODEX_SYSTEM_PREFIXES = ("<permissions", "<environment_context", "<user_instructions")


def _content_text(content) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [b["text"] for b in content
                 if isinstance(b, dict) and b.get("type") == "text"
                 and isinstance(b.get("text"), str)]
        return "\n".join(parts).strip()
    return ""


def _claude_has_text(obj) -> bool:
    if not isinstance(obj, dict) or obj.get("type") not in ("user", "assistant"):
        return False
    if obj.get("isMeta"):
        return False
    message = obj.get("message")
    return isinstance(message, dict) and bool(_content_text(message.get("content")))


def slim_transcript(raw: str) -> str | None:
    pairs, any_parsed = [], False
    for line in raw.split("\n"):
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
        except (ValueError, TypeError):
            continue
        any_parsed = True
        pairs.append((line, obj))
    if not any_parsed:
        return None
    kept = [line for line, obj in pairs if _claude_has_text(obj)]
    if not kept:
        return None
    return "\n".join(kept) + "\n"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:
        print(f"save_log_multi: stdin 파싱 실패: {exc}", file=sys.stderr)
        return 0

    transcript_path = payload.get("transcript_path")
    project_dir = payload.get("cwd") or os.getcwd()
    session_id = payload.get("session_id") or "session"

    if not transcript_path or not os.path.isfile(transcript_path):
        print(f"save_log_multi: transcript 없음: {transcript_path!r}", file=sys.stderr)
        return 0

    safe_session = os.path.basename(str(session_id))
    if safe_session in ("", ".", ".."):
        safe_session = "session"

    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        slim = slim_transcript(raw)
    except Exception as exc:
        print(f"save_log_multi: transcript 읽기 실패: {exc}", file=sys.stderr)
        return 0

    company = _get_active_company(project_dir)
    print(f"save_log_multi: 활성 회사 = [{company}]", file=sys.stderr)

    for company in [company]:
        dest_dir = os.path.join(project_dir, company, "logs", "claude-code")
        dest = os.path.join(dest_dir, f"{safe_session}.jsonl")
        try:
            os.makedirs(dest_dir, exist_ok=True)
            if slim is None:
                shutil.copyfile(transcript_path, dest)
            else:
                with open(dest, "w", encoding="utf-8") as out:
                    out.write(slim)
            print(f"save_log_multi: [{company}] 저장 완료 → {dest}", file=sys.stderr)
        except Exception as exc:
            print(f"save_log_multi: [{company}] 저장 실패: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
