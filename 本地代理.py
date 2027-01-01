# -*- coding: utf-8 -*-
"""
期末过过过 · 本地模型代理（Python 标准库，零依赖）

作用：浏览器直连模型接口常被 CORS 拦截，这个小程序在本机转发请求并补上跨域头。
用法：
  1) 命令行设置真实接口（或改下面的 UPSTREAM_BASE 默认值）
     Windows:  set AI_BASE=https://你的接口地址/v1 && python 本地代理.py
     Mac/Linux: AI_BASE=https://你的接口地址/v1 python3 本地代理.py
  2) 保持窗口开着
  3) 网页「设置 → 接口地址」填：
     电脑浏览器   http://127.0.0.1:8787/v1
     手机浏览器   http://电脑的局域网IP:8787/v1   （手机和电脑需同一 WiFi）
     API Key 填你自己的，代理会原样透传，不保存。
"""
import os
import sys
import json
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

UPSTREAM_BASE = os.environ.get("AI_BASE", "https://api.openai.com/v1").rstrip("/")
PORT = int(os.environ.get("AI_PORT", "8787"))
TIMEOUT = 180


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "upstream": UPSTREAM_BASE}).encode())

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            # 前端地址是 .../v1，转发时去掉这层前缀，拼成真实接口的 /chat/completions
            path = self.path.split("?")[0]
            if path.startswith("/v1"):
                path = path[3:]
            url = UPSTREAM_BASE + (path or "/chat/completions")
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            auth = self.headers.get("Authorization")
            if auth:
                req.add_header("Authorization", auth)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                data = r.read()
                status, ctype = r.status, r.headers.get("Content-Type", "application/json")
            print("  → %d  %s  (%d KB)" % (status, url, len(body) // 1024))
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except urllib.error.HTTPError as e:
            data = e.read()
            print("  → 上游 %d：%s" % (e.code, data[:200].decode("utf-8", "ignore")))
            self.send_response(e.code)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            msg = json.dumps({"error": {"message": "代理转发失败：%s" % e}}).encode()
            print("  → 失败：", e)
            self.send_response(502)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

    def log_message(self, fmt, *args):
        print("  " + (fmt % args))


if __name__ == "__main__":
    print("=" * 56)
    print("  期末过过过 · 本地模型代理")
    print("  上游接口：", UPSTREAM_BASE)
    print("  本机地址： http://127.0.0.1:%d/v1" % PORT)
    print("  手机访问： http://<电脑局域网IP>:%d/v1" % PORT)
    print("  关闭窗口或按 Ctrl+C 停止")
    print("=" * 56)
    try:
        ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    except OSError as e:
        print("端口被占用或无法监听：", e)
        sys.exit(1)
