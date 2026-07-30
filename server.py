"""本地简历优化服务：python server.py 后访问 http://localhost:8000。"""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen


API_KEY = os.getenv("DEEPSEEK_API_KEY")
if not API_KEY and Path(".env").exists():
    for line in Path(".env").read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.lstrip("\ufeff").split("=", 1)
            if key.strip() == "DEEPSEEK_API_KEY":
                API_KEY = value.strip().strip('"').strip("'")
                if API_KEY:
                    break


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/optimize":
            self.send_error(404)
            return
        if not API_KEY:
            self.send_error(500, "未设置 DEEPSEEK_API_KEY 环境变量")
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            request_data = json.loads(self.rfile.read(size))
            payload = {
                "model": "deepseek-v4-flash",
                "temperature": 0.35,
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "你是严谨的简历优化助手。根据岗位JD优化简历文本。"
                            "绝不虚构经历、数据、公司、技能或职责；保持模块顺序不变。"
                            "仅输出 JSON，格式为 {\"modules\":[{\"id\":\"模块id\",\"content\":\"优化后的内容\"}],"
                            "\"summary\":\"不超过80字的优化说明\"}。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "job_description": request_data["jd"],
                                "resume_modules": request_data["modules"],
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
            }
            req = Request(
                "https://api.deepseek.com/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urlopen(req, timeout=60) as response:
                answer = json.loads(response.read())
            content = answer["choices"][0]["message"]["content"]
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(content.encode("utf-8"))
        except Exception as error:
            self.send_error(500, str(error))


if __name__ == "__main__":
    print("简历工坊服务已启动：http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
