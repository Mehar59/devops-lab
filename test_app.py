import json
import os
import threading
import unittest
import urllib.error
import urllib.request

import app


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.make_server(0)          # port 0 = any free port
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def get(self, path):
        url = f'http://127.0.0.1:{self.port}{path}'
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_healthz(self):
        status, body = self.get('/healthz')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {'healthy': True})

    def test_root_returns_version(self):
        os.environ.pop('FAIL_MODE', None)
        status, body = self.get('/')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['service'], 'sre-lab')

    def test_metrics_exposed(self):
        self.get('/')
        status, body = self.get('/metrics')
        self.assertEqual(status, 200)
        self.assertIn('lab_http_requests_total', body)

    def test_version_reports_build(self):
        os.environ['BUILD_NUMBER'] = '42'
        status, body = self.get('/version')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['build'], '42')


if __name__ == '__main__':
    unittest.main()
