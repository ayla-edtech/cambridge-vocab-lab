import threading
import unittest
from urllib.request import urlopen
from local_app import make_server


class LocalAppTests(unittest.TestCase):
    def test_local_server_serves_home_and_binds_loopback(self):
        with make_server(0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                self.assertEqual(server.server_address[0],"127.0.0.1")
                with urlopen(f"http://127.0.0.1:{server.server_port}/",timeout=5) as response:
                    self.assertEqual(response.status,200)
                    self.assertIn("英语词汇分析",response.read().decode("utf-8"))
                    self.assertEqual(response.headers["Cache-Control"],"no-store")
            finally:
                server.shutdown()
                thread.join()

    def test_local_form_accepts_reading_and_listening(self):
        from urllib.request import Request
        from urllib.parse import urlencode
        with make_server(0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                base=f"http://127.0.0.1:{server.server_port}"
                with urlopen(base+"/",timeout=5) as response:
                    html=response.read().decode("utf-8")
                    self.assertIn('name="reading"',html)
                    self.assertIn('name="listening"',html)
                    self.assertIn('type="file"',html)
                request=Request(base+"/analyze",data=urlencode({"reading":"Book","listening":"Park"}).encode())
                with urlopen(request,timeout=5) as response:
                    self.assertIn("已收到阅读 4 个字符，听力 4 个字符",response.read().decode("utf-8"))
            finally:
                server.shutdown();thread.join()
