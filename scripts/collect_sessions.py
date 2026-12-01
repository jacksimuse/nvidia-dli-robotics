#!/usr/bin/env python3
"""오늘(또는 지정한 날) Claude Code 터미널 세션 기록을 모아 요약한다.

Claude Code는 대화를 ~/.claude/projects/<작업폴더>/<세션ID>.jsonl 에 저장한다.
이 스크립트는 그 파일을 읽어 /daily 가 쓸 "세션 요약"을 만든다.
/log 를 깜빡한 세션, ~/twin_ws 같은 다른 폴더에서 한 작업도 빠짐없이 잡기 위함.

  python3 scripts/collect_sessions.py                 # 오늘 (KST)
  python3 scripts/collect_sessions.py --date 2026-12-01
  python3 scripts/collect_sessions.py --json          # 기계용 출력

원문 대화(jsonl)는 저장소에 올리지 않는다 — 이 요약만 쓰고, 토큰처럼 보이는 문자열은 가린다.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

KST = dt.timezone(dt.timedelta(hours=9))
ACTIVE_GAP_MIN = 15          # 메시지 간격이 이보다 길면 쉬는 시간으로 보고 공부 시간에서 뺀다
MAX_PROMPTS, MAX_CMDS = 15, 25

SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|sk-(?:ant-)?[A-Za-z0-9_-]{30,}"
    r"|AKIA[0-9A-Z]{16}|xox[bap]-[A-Za-z0-9-]{20,}|ntn_[A-Za-z0-9]{30,}|secret_[A-Za-z0-9]{30,})")
TAG_RE = re.compile(r"<(command-message|command-args|local-command-stdout|system-reminder)>.*?</\1>", re.S)
CMD_RE = re.compile(r"<command-name>\s*(/[^<\s]+)\s*</command-name>")


def clean(text: str, limit: int) -> str:
    text = SECRET_RE.sub("[가림]", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def parse_ts(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(KST)
    except (AttributeError, ValueError):
        return None


def blocks(content):
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def read_session(path: Path, day: dt.date):
    s = {"file": str(path), "cwd": "", "times": [], "prompts": [], "commands": [],
         "bash": [], "files": [], "last_answer": ""}
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = parse_ts(ev.get("timestamp"))
            if ts is None or ts.date() != day:
                continue
            s["cwd"] = ev.get("cwd") or s["cwd"]
            s["times"].append(ts)
            msg = ev.get("message") or {}
            if ev.get("type") == "user" and not ev.get("isMeta"):
                for b in blocks(msg.get("content")):
                    if b.get("type") != "text":
                        continue          # tool_result 등은 건너뜀
                    raw = b.get("text", "")
                    for c in CMD_RE.findall(raw):
                        s["commands"].append(c)
                    body = TAG_RE.sub("", CMD_RE.sub("", raw)).strip()
                    if body and not body.startswith("Caveat:"):
                        s["prompts"].append(clean(body, 300))
            elif ev.get("type") == "assistant":
                for b in blocks(msg.get("content")):
                    if b.get("type") == "text" and b.get("text", "").strip():
                        s["last_answer"] = clean(b["text"], 500)
                    elif b.get("type") == "tool_use":
                        inp = b.get("input") or {}
                        name = b.get("name", "")
                        if name == "Bash" and inp.get("command"):
                            s["bash"].append(clean(inp["command"], 160))
                        elif name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
                            fp = inp.get("file_path") or inp.get("notebook_path")
                            if fp:
                                s["files"].append(fp)
    if not s["times"]:
        return None
    s["cwd"] = s["cwd"] or f"(폴더 기록 없음: {path.parent.name})"
    s["times"].sort()
    active = sum(min((b - a).total_seconds(), ACTIVE_GAP_MIN * 60)
                 for a, b in zip(s["times"], s["times"][1:])
                 if (b - a).total_seconds() <= ACTIVE_GAP_MIN * 60)
    s["start"], s["end"] = s["times"][0], s["times"][-1]
    s["active_min"] = round(active / 60)
    for k in ("commands", "bash", "files"):
        s[k] = list(dict.fromkeys(s[k]))       # 순서 유지 중복 제거
    del s["times"]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (기본: 오늘, KST)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=os.environ.get("CLAUDE_CONFIG_DIR", str(Path.home() / ".claude")))
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(KST).date()

    base = Path(a.root) / "projects"
    files = []
    if base.is_dir():
        start = dt.datetime.combine(day, dt.time(), KST).timestamp()
        files = [p for p in base.glob("*/*.jsonl") if p.stat().st_mtime >= start]
    sessions = [s for s in (read_session(p, day) for p in sorted(files)) if s]
    sessions.sort(key=lambda s: s["start"])

    if a.json:
        out = [{**s, "start": s["start"].isoformat(), "end": s["end"].isoformat()} for s in sessions]
        print(json.dumps({"date": day.isoformat(), "sessions": out,
                          "total_active_min": sum(s["active_min"] for s in sessions)},
                         ensure_ascii=False, indent=2))
        return

    total = sum(s["active_min"] for s in sessions)
    print(f"# Claude Code 세션 요약 · {day.isoformat()}")
    print(f"\n세션 {len(sessions)}개 · 활동 시간 약 {total}분 (메시지 간격 {ACTIVE_GAP_MIN}분 넘는 구간 제외)\n")
    if not sessions:
        print(f"(이 날짜에 기록된 세션 없음 — 찾은 위치: {base})")
        return
    for i, s in enumerate(sessions, 1):
        print(f"## 세션 {i} · {s['start']:%H:%M}–{s['end']:%H:%M} · 약 {s['active_min']}분")
        print(f"- 작업 폴더: `{s['cwd'] or '알 수 없음'}`")
        if s["commands"]:
            print(f"- 사용한 명령: {' '.join(s['commands'])}")
        if s["prompts"]:
            print("- 내가 요청한 것:")
            for p in s["prompts"][:MAX_PROMPTS]:
                print(f"  - {p}")
            if len(s["prompts"]) > MAX_PROMPTS:
                print(f"  - …외 {len(s['prompts']) - MAX_PROMPTS}개")
        if s["files"]:
            print("- 만들거나 고친 파일:")
            for fp in s["files"][:30]:
                print(f"  - `{fp}`")
        if s["bash"]:
            print("- 실행한 명령어:")
            for c in s["bash"][:MAX_CMDS]:
                print(f"  - `{c}`")
            if len(s["bash"]) > MAX_CMDS:
                print(f"  - …외 {len(s['bash']) - MAX_CMDS}개")
        if s["last_answer"]:
            print(f"- 마지막 답변 요지: {s['last_answer']}")
        print()


if __name__ == "__main__":
    sys.exit(main())
