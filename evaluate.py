"""Compare Bailian models and optionally run a local LM Studio baseline."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_MODEL = "qwen3.8-27b"
SYSTEM_PROMPT = "你是一名中文工作助手。请用简洁、具体的中文回应用户。"
GENERATION = {"temperature": 0.01, "max_tokens": 384}
DEFAULT_CASES = Path(__file__).resolve().parent / "data" / "eval.jsonl"


@dataclass(frozen=True)
class Target:
    name: str
    model: str
    url: str
    token: str

    @property
    def is_local(self) -> bool:
        return self.name == "local"

    @property
    def settings(self) -> dict:
        if self.is_local:
            return {**GENERATION, "stream": False}
        return {**GENERATION, "enable_thinking": False, "incremental_output": True}


def read_cases(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    cases = []
    seen = set()
    for number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{number}: {exc.msg}") from exc
        fields = ("id", "prompt", "expected", "criterion")
        if not isinstance(row, dict) or any(
            not isinstance(row.get(field), str) or not row[field].strip() for field in fields
        ):
            raise ValueError(f"{path}:{number}: id, prompt, expected and criterion must be strings")
        if row["expected"] not in ("ask", "proceed"):
            raise ValueError(f"{path}:{number}: expected must be ask or proceed")
        if row["id"] in seen:
            raise ValueError(f"{path}:{number}: duplicate id {row['id']}")
        seen.add(row["id"])
        cases.append({field: row[field] for field in fields})
    if not cases:
        raise ValueError(f"{path}: no evaluation cases")
    return cases, hashlib.sha256(raw).hexdigest()


def error_details(data: dict) -> str:
    fields = (data.get("code"), data.get("request_id"))
    return " ".join(value for value in fields if isinstance(value, str)
                    and re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", value))


def read_dashscope_stream(response) -> dict:
    parts = []
    request_id = None
    for line in response:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if not data or data == b"[DONE]":
            continue
        event = json.loads(data)
        if event.get("code"):
            raise RuntimeError(f"DashScope stream error: {error_details(event)}")
        request_id = event.get("request_id") or request_id
        choices = event.get("output", {}).get("choices", [])
        if not choices:
            continue
        choice = choices[0]
        content = (choice.get("message") or {}).get("content") or []
        parts.extend(item.get("text", "") for item in content)
        finish = choice.get("finish_reason")
        if finish not in (None, "", "null"):
            return {"choices": [{"message": {"content": "".join(parts)}, "finish_reason": finish}],
                    "request_id": request_id}
    raise RuntimeError("DashScope stream ended before a final choice")


def post_json(url: str, token: str, payload: dict, *, stream: bool = False) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if stream:
        headers["X-DashScope-SSE"] = "enable"
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
    try:
        with urlopen(request, timeout=120) as response:
            result = read_dashscope_stream(response) if stream else json.load(response)
    except HTTPError as exc:
        details = ""
        with exc:
            try:
                body = json.load(exc)
                if isinstance(body, dict):
                    details = error_details(body)
            except (ValueError, OSError):
                pass
        raise RuntimeError(f"HTTP {exc.code} from {url} {details}".rstrip()) from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not reach {url}: {exc}") from exc
    if not isinstance(result, dict):
        raise RuntimeError(f"Expected a JSON object from {url}")
    return result


def ask(target: Target, prompt: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{prompt}\n/no_think" if target.is_local else prompt},
    ]
    if target.is_local:
        payload = {"model": target.model, "messages": messages, **target.settings}
    else:
        messages = [{"role": message["role"], "content": [{"text": message["content"]}]}
                    for message in messages]
        payload = {"model": target.model, "input": {"messages": messages}, "parameters": target.settings}

    reply = post_json(target.url, target.token, payload, stream=not target.is_local)
    try:
        choice = reply["choices"][0]
        answer = choice["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Response is missing its assistant message") from exc
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Response has no answer text")
    return {
        "answer": answer,
        "finish_reason": choice.get("finish_reason"),
        "request_id": reply.get("id" if target.is_local else "request_id"),
        "passed": None,
        "notes": "",
    }


def configure_targets(args: argparse.Namespace) -> list[Target]:
    targets = []
    if args.tuned_model:
        key = os.environ.get("DASHSCOPE_API_KEY", "").strip()
        workspace = os.environ.get("DASHSCOPE_WORKSPACE_ID", "").strip()
        if not key or not re.fullmatch(r"[a-zA-Z0-9-]+", workspace):
            raise ValueError("Set DASHSCOPE_API_KEY and a Beijing DASHSCOPE_WORKSPACE_ID")
        if args.tuned_model == BASE_MODEL:
            raise ValueError("--tuned-model must be the deployed fine-tune model code")
        url = f"https://{workspace}.cn-beijing.maas.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
        targets.extend((Target("base", BASE_MODEL, url, key), Target("tuned", args.tuned_model, url, key)))
    if args.local_model:
        url = args.local_url.rstrip("/") + "/chat/completions"
        targets.append(Target("local", args.local_model, url, os.environ.get("LM_STUDIO_API_KEY", "")))
    if not targets:
        raise ValueError("Use --tuned-model, --local-model, or both")
    return targets


def write_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            pending = Path(file.name)
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write("\n")
        pending.replace(path)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tuned-model", help="model code from the Bailian deployment")
    parser.add_argument("--local-model", help="model ID returned by LM Studio GET /v1/models")
    parser.add_argument("--local-url", default="http://127.0.0.1:1234/v1", help="LM Studio base URL")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES, help="evaluation JSONL")
    parser.add_argument("--limit", type=int, help="run only the first N cases")
    parser.add_argument("--out", type=Path, required=True, help="write the JSON report here")
    args = parser.parse_args()
    try:
        if args.limit is not None and args.limit < 1:
            raise ValueError("--limit must be positive")
        if args.cases.resolve() == args.out.resolve():
            raise ValueError("--out must differ from --cases")
        cases, fingerprint = read_cases(args.cases)
        targets = configure_targets(args)
        results = []
        for case in cases[:args.limit]:
            responses = {}
            for target in targets:
                try:
                    responses[target.name] = ask(target, case["prompt"])
                except (RuntimeError, ValueError, OSError) as exc:
                    raise RuntimeError(f"{case['id']} / {target.name}: {exc}") from exc
            results.append({**case, "responses": responses})
        write_report(args.out, {
            "evaluation_sha256": fingerprint,
            "system_prompt": SYSTEM_PROMPT,
            "targets": {
                target.name: {
                    "model": target.model,
                    "settings": target.settings,
                    **({"user_suffix": "\n/no_think"} if target.is_local else {}),
                }
                for target in targets
            },
            "cases": results,
        })
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Evaluation failed: {exc}", file=sys.stderr)
        return 1
    print(f"Saved {len(results)} cases for {len(targets)} model(s) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
