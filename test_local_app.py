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
