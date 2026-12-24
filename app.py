import json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQUESTS = Counter('lab_http_requests_total', 'HTTP requests', ['status'])
REQUESTS.labels(status='200')
REQUESTS.labels(status='503')
LATENCY = Histogram('lab_http_request_duration_seconds', 'Request duration')


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/metrics':
            self.send_response(200)
            self.send_header('Content-Type', CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(generate_latest())
            return
        started = time.monotonic()
        if self.path == '/healthz':
            status, body = 200, {'healthy': True}
        elif self.path == '/version':
            status, body = 200, build_info()
        elif self.path == '/':
            status = 503 if os.getenv('FAIL_MODE') == '1' else 200
            # bounded synthetic CPU work for the HPA demonstration
            for i in range(20000):
                _ = i * i
            body = {'service': 'sre-lab', 'version': os.getenv('APP_VERSION', 'v1')}
            REQUESTS.labels(status=str(status)).inc()
            LATENCY.observe(time.monotonic() - started)
        else:
            status, body = 404, {'error': 'not found'}
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        # one line per request on stdout, read with docker logs / kubectl logs
        print('%s - %s' % (self.address_string(), fmt % args), flush=True)


def build_info():
    """Build details for /version, filled in by the pipeline."""
    commit = os.getenv('GIT_COMMIT', 'unknown')
    build = os.getenv('BUILD_NUMBER', 'local')
    return {'service': 'sre-lab', 'commit': commit[:7], 'build': build}


def make_server(port=8080):
    return ThreadingHTTPServer(('0.0.0.0', port), Handler)


if __name__ == '__main__':
    port = int(os.getenv('PORT', '8080'))
    print(f'sre-lab listening on port {port}', flush=True)
    make_server(port).serve_forever()
