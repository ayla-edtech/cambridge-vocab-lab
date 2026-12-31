"""只监听本机的英语词汇分析界面。"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE_START="""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>英语词汇分析</title><style>
body{font:16px system-ui,sans-serif;background:#f3f6f9;color:#243348;max-width:940px;margin:auto;padding:20px}
main{background:#fff;padding:24px;border-radius:14px}label{display:block;font-weight:600;margin:10px 0}textarea{width:100%;box-sizing:border-box}
button{background:#28668d;color:white;border:0;padding:10px 16px;border-radius:6px}p{line-height:1.6}
</style><main><h1>英语词汇分析</h1>"""


def render_page():
    return PAGE_START+"<p>为教师准备的本地工具。仅在本机运行，无需账号或网络服务。</p></main></html>"


class Handler(BaseHTTPRequestHandler):
    def send_html(self,content,status=200):
        data=content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path!="/":
            self.send_error(404)
            return
        self.send_html(render_page())


def make_server(port=8765):
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)


def main():
    import argparse
    p=argparse.ArgumentParser(description="本机英语词汇工具")
    p.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    with make_server(args.port) as server:
        print(f"请打开 http://127.0.0.1:{server.server_port}/ （按 Ctrl+C 停止）")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
