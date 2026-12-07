from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import evaluate


ROOT = Path(__file__).resolve().parents[1]


class EvaluationTests(unittest.TestCase):
    def test_dashscope_uses_native_format_for_both_models(self):
        with patch.object(evaluate, "post_json", return_value={
            "request_id": "cloud-1",
            "choices": [{"message": {"content": "云端回答"}, "finish_reason": "stop"}],
        }) as post:
            base = evaluate.Target("base", "qwen3.8-27b", "https://example.com", "test-key")
            tuned = evaluate.Target("tuned", "deployment-1", "https://example.com", "test-key")
            for target in (base, tuned):
                response = evaluate.ask(target, "测试题")
                self.assertEqual(response["answer"], "云端回答")
                self.assertEqual(response["request_id"], "cloud-1")
            first, last = [call.args for call in post.call_args_list]
            self.assertEqual(first[0], "https://example.com")
            self.assertEqual(first[1], "test-key")
            self.assertEqual(first[2]["model"], "qwen3.8-27b")
            self.assertEqual(last[2]["model"], "deployment-1")
            self.assertEqual(first[2]["input"], last[2]["input"])
            self.assertEqual(first[2]["parameters"], last[2]["parameters"])
            self.assertFalse(first[2]["parameters"]["enable_thinking"])
            self.assertEqual(first[2]["input"]["messages"][-1]["content"], [{"text": "测试题"}])
            self.assertTrue(first[2]["parameters"]["incremental_output"])
            self.assertTrue(all(call.kwargs["stream"] for call in post.call_args_list))

    def test_dashscope_http_stream_joins_deltas_and_rejects_partial_answers(self):
        events = [
            {"request_id": "cloud-42", "output": {"choices": [
                {"message": {"content": [], "reasoning_content": "思考"}, "finish_reason": "null"}
            ]}},
            {"request_id": "cloud-42", "output": {"choices": [
                {"message": {"content": [{"text": "完整"}]}, "finish_reason": None}
            ]}},
            {"request_id": "cloud-42", "output": {"choices": [
                {"message": {"content": [{"text": "回答"}]}, "finish_reason": "stop"}
            ]}},
        ]

        def stream(frames):
            return BytesIO("".join(f"event:result\ndata:{json.dumps(frame)}\n\n"
                                   for frame in frames).encode())

        target = evaluate.Target("tuned", "deployment-1", "https://example.com", "token")
        with patch.object(evaluate, "urlopen", return_value=stream(events)) as open_url:
            result = evaluate.ask(target, "测试题")
            request = open_url.call_args.args[0]
            self.assertEqual(request.get_header("X-dashscope-sse"), "enable")
            body = json.loads(request.data)
            self.assertTrue(body["parameters"]["incremental_output"])
            self.assertEqual(result["answer"], "完整回答")
            self.assertEqual(result["finish_reason"], "stop")
            self.assertEqual(result["request_id"], "cloud-42")
        with patch.object(evaluate, "urlopen", return_value=stream(events[:-1])):
            with self.assertRaisesRegex(RuntimeError, "ended"):
                evaluate.ask(target, "测试题")
        error = {"request_id": "cloud-err", "code": "InvalidParameter"}
        with patch.object(evaluate, "urlopen", return_value=stream([error])):
            with self.assertRaisesRegex(RuntimeError, "InvalidParameter.*cloud-err"):
                evaluate.ask(target, "测试题")

    def test_local_cli_calls_api_and_preserves_previous_report_on_error(self):
        requests = []
        class Studio(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append((self.path, self.headers.get("Authorization"), body))
                if len(requests) == 1:
                    self.send_response(200)
                    response = {"id": "local-1", "choices": [
                        {"message": {"content": "本地回答"}, "finish_reason": "stop"}
                    ]}
                else:
                    self.send_response(503)
                    response = {"error": "unavailable"}
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Studio) as server, tempfile.TemporaryDirectory() as directory:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                report = Path(directory) / "report.json"
                command = [sys.executable, str(ROOT / "evaluate.py"), "--local-model", "qwen/qwen3-8b",
                           "--local-url", f"http://127.0.0.1:{server.server_port}/v1",
                           "--limit", "1", "--out", str(report)]
                env = {**os.environ, "DASHSCOPE_API_KEY": "cloud-key-must-not-leak", "LM_STUDIO_API_KEY": ""}
                result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                original = report.read_bytes()
                saved = json.loads(original)
                self.assertEqual(saved["cases"][0]["responses"]["local"]["answer"], "本地回答")
                self.assertIsNone(saved["cases"][0]["responses"]["local"]["passed"])
                self.assertEqual(saved["targets"]["local"]["model"], "qwen/qwen3-8b")
                self.assertEqual(requests[0][0:2], ("/v1/chat/completions", None))
                self.assertEqual(requests[0][2]["model"], "qwen/qwen3-8b")
                result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("503", result.stderr)
                self.assertEqual(report.read_bytes(), original)
            finally:
                server.shutdown()
                thread.join()

    def test_invalid_or_duplicate_case_is_rejected(self):
        row = {"id": "one", "prompt": "请求", "expected": "ask", "criterion": "问一项"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "eval.jsonl"
            path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                evaluate.read_cases(path)
            path.write_text(json.dumps({**row, "expected": "neither"}) + "\n")
            with self.assertRaisesRegex(ValueError, "expected"):
                evaluate.read_cases(path)


if __name__ == "__main__":
    unittest.main()
