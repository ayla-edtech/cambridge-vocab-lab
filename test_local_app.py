import threading
import unittest
from urllib.request import urlopen
from local_app import make_server


class LocalAppTests(unittest.TestCase):
    def test_local_csv_protects_formula_after_leading_whitespace(self):
        from local_app import csv_bytes
        import csv,io
        data=csv_bytes([{"word":"book","sources":"  =1+1"}])
        row=next(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        self.assertEqual(row["sources"],"'  =1+1")


    def test_form_search_can_select_reading_or_listening(self):
        from local_app import analyze_form,render_page
        params={"reading":"We walked.","listening":"I walk.","query":"walk","query_skill":"reading"}
        self.assertEqual([r["skill"] for r in analyze_form(params)],["reading"])
        self.assertIn('value="reading" selected',render_page(params=params))


    def test_form_merge_context_finds_complete_compound(self):
        from local_app import analyze_form
        rows=analyze_form({"reading":"A part‑time job. Take part.","query":"part-time","merge":"yes"})
        self.assertEqual([r["highlighted_sentence"] for r in rows],["A 【part‑time】 job."])
        rows=analyze_form({"reading":"A part‑time job. Take part.","query":"part","merge":"yes"})
        self.assertEqual([r["highlighted_sentence"] for r in rows],["Take 【part】."])


    def test_file_picker_has_utf8_validation_and_visible_error(self):
        from local_app import render_page
        page=render_page()
        self.assertIn('TextDecoder("utf-8",{fatal:true})',page)
        self.assertIn('id="file-error"',page)
        self.assertIn("另存为 UTF-8",page)


    def test_local_server_rejects_unexpected_host_header(self):
        from urllib.request import Request
        from urllib.error import HTTPError
        with make_server(0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                request=Request(f"http://127.0.0.1:{server.server_port}/",headers={"Host":"external.invalid"})
                with self.assertRaises(HTTPError) as err:
                    urlopen(request,timeout=5)
                self.assertEqual(err.exception.code,403)
            finally:
                server.shutdown();thread.join()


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
                    self.assertIn("已分析 2 个实际词形，2 个不同词",response.read().decode("utf-8"))
            finally:
                server.shutdown();thread.join()

    def test_form_options_use_existing_lexicon_and_filter(self):
        from local_app import analyze_form
        rows=analyze_form({"reading":"Reading Part 1\nwalk walked part-time",
                           "listening":"walking","lemmatize":"yes","merge":"yes","clean":"yes"})
        by_word={r["word"]:r for r in rows}
        self.assertEqual(by_word["walk"]["frequency"],3)
        self.assertIn("part-time",by_word)
        self.assertNotIn("reading",by_word)

    def test_form_search_context_preserves_actual_forms(self):
        from local_app import analyze_form
        rows=analyze_form({"reading":"I saw it. I see it.","listening":"She sees it.",
                           "query":"see","confirmed":"yes"})
        self.assertEqual([r["word_form"] for r in rows],["see","sees"])
        self.assertTrue(all("highlighted_sentence" in r for r in rows))

    def test_result_table_csv_and_input_errors(self):
        from urllib.request import Request
        from urllib.parse import urlencode
        from urllib.error import HTTPError
        from local_app import render_table
        self.assertIn("&lt;script&gt;",render_table([{"word":"<script>"}]))
        with make_server(0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                url=f"http://127.0.0.1:{server.server_port}/analyze"
                params={"reading":"A book. A park.","listening":""}
                with urlopen(Request(url,data=urlencode(params).encode()),timeout=5) as response:
                    html=response.read().decode("utf-8")
                    self.assertIn("<table>",html)
                    self.assertIn("<td>book</td>",html)
                    self.assertIn("A book. A park.</textarea>",html)
                with urlopen(Request(url,data=urlencode({**params,"format":"csv"}).encode()),timeout=5) as response:
                    self.assertIn("attachment",response.headers["Content-Disposition"])
                    self.assertIn("book",response.read().decode("utf-8-sig"))
                with self.assertRaises(HTTPError) as err:
                    urlopen(Request(url,data=urlencode({"reading":"","listening":""}).encode()),timeout=5)
                self.assertEqual(err.exception.code,400)
                self.assertIn("请提供阅读或听力文本",err.exception.read().decode("utf-8"))
            finally:
                server.shutdown();thread.join()
