import http.client
import io
import json
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from unittest.mock import patch

import openpyxl

from jcredit.web.__main__ import Handler
from tests.test_precheck import clean_book


class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, register=None))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def ask(self, method, path, body=None, **headers):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        self.addCleanup(connection.close)
        connection.request(method, path, body, {name.replace("_", "-"): value for name, value in headers.items()})
        reply = connection.getresponse()
        return reply.status, reply.read()

    def test_page_and_status(self):
        status, page = self.ask("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("事前チェック", page.decode())
        self.assertEqual(json.loads(self.ask("GET", "/status")[1]), {"register": False})

    def test_findings_are_returned(self):
        with patch("jcredit.web.__main__.load", return_value=clean_book()):
            status, body = self.ask("POST", "/check", b"x", X_JCredit="1")
        self.assertEqual((status, json.loads(body)["plots"]), (200, 3))

    def test_unreadable_files_get_a_japanese_message(self):
        other = io.BytesIO()
        openpyxl.Workbook().save(other)
        for body in (b"not a workbook", other.getvalue()):
            status, reply = self.ask("POST", "/check", body, X_JCredit="1")
            self.assertEqual(status, 422)
            self.assertIn("読み取れませんでした", json.loads(reply)["error"])

    def test_other_sites_and_host_names_are_refused(self):
        self.assertEqual(self.ask("POST", "/check", b"x")[0], 403)
        self.assertEqual(self.ask("GET", "/", Host="example.com")[0], 403)


if __name__ == "__main__":
    unittest.main()
