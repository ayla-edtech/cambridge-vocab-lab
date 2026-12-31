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


FORM = """<p>可直接粘贴文本，或选择本地 UTF-8 文本文件将内容填入对应文本框。</p>
<form method="post" action="/analyze">
<label for="reading">阅读文本</label><input type="file" accept=".txt,text/plain" data-target="reading">
<textarea id="reading" name="reading" rows="7"></textarea>
<label for="listening">听力文本</label><input type="file" accept=".txt,text/plain" data-target="listening">
<textarea id="listening" name="listening" rows="7"></textarea>
<button type="submit">分析文本</button></form>
<script>
document.querySelectorAll("input[type=file]").forEach(input=>input.addEventListener("change", async ()=>{
const file=input.files[0]; if(file) document.getElementById(input.dataset.target).value=(await file.text()).replace(/^\uFEFF/, "");
}));
</script>"""


def render_page(result=""):
    return PAGE_START+FORM+result+"</main></html>"


def parse_request(body):
    from urllib.parse import parse_qs
    params=parse_qs(body.decode("utf-8"),keep_blank_values=True,max_num_fields=30)
    return {key:values[-1] for key,values in params.items()}



class Handler(BaseHTTPRequestHandler):
    def send_html(self,content,status=200):
        data=content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path!="/analyze":
            self.send_error(404)
            return
        if self.headers.get("Origin") not in (None,f"http://127.0.0.1:{self.server.server_port}"):
            self.send_error(403)
            return
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<=length<=4*1024*1024:
                raise ValueError("输入内容过大。")
            if self.headers.get_content_type()!="application/x-www-form-urlencoded":
                raise ValueError("输入格式不正确。")
            params=parse_request(self.rfile.read(length))
            result=f"<p>已收到阅读 {len(params.get('reading',''))} 个字符，听力 {len(params.get('listening',''))} 个字符。</p>"
            self.send_html(render_page(result))
        except (ValueError,UnicodeError):
            self.send_html(render_page("<p>无法读取文本，请检查输入。</p>"),400)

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
