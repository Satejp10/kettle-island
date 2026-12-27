"""The website on a plain web server, in a folder called kettle-island, as GitHub Pages has it: does every file arrive, and does anything point elsewhere?
python3 serve.py   needs nothing but Python. With the Node packages installed it also starts the page from that server."""
import http.server, threading, functools, os, re, shutil, sys, urllib.request, urllib.parse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); from paths import SITE, work
HOME = 'https://satejp10.github.io/kettle-island/'                       # where the page lives; shared links need this full address
R = work('web'); shutil.rmtree(R, ignore_errors=True); shutil.copytree(SITE, os.path.join(R, 'kettle-island'))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 8123), functools.partial(Q, directory=R)); threading.Thread(target=s.serve_forever, daemon=True).start()
B = 'http://127.0.0.1:8123/kettle-island/'; seen = {}; todo = ['']; bad = 0
while todo:
    u = todo.pop()
    if u in seen: continue
    try: r = urllib.request.urlopen(B + u); b = r.read(); seen[u] = (r.status, r.headers['content-type'], len(b))
    except urllib.error.HTTPError as e: seen[u] = (e.code, 'MISSING', 0); bad += 1; continue
    if u == '' or u.endswith('.js'):
        t = b.decode()
        if u == '': f = re.findall(r'(?:src|href)="([^"#][^"]*)"', t) + re.findall(r'url\(([^)#]+)\)', t) + re.findall(r'(?:og:image|og:url)" content="([^"]+)"', t)
        else: f = re.findall(r"from '([^']+)'", t) + re.findall(r"new URL\('([^']+)'", t)
        for x in f:
            if x.startswith(HOME): x = x[len(HOME):]                     # a full address of our own: the file behind it has to be here too
            if re.match(r'(/|https?:|//)', x): print('POINTS ELSEWHERE', u, x); bad += 1
            else: todo.append(urllib.parse.urljoin('http://x/' + u, x)[9:])
for k, v in seen.items(): print((k or '(index)').ljust(28), *v)
alls = {os.path.relpath(os.path.join(d, f), os.path.join(R, 'kettle-island')).replace(os.sep, '/'): os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(R) for f in fs}
print('files not used by the page:', [f for f in alls if f not in seen and f != 'index.html']); print('total MB', round(sum(alls.values()) / 1e6, 2), 'largest', max((v, k) for k, v in alls.items()))
if os.path.isdir(os.path.join(HERE, 'node_modules', 'gl')): print(subprocess.run([os.path.join(HERE, 'draw.sh'), 'web.mjs'], capture_output=True, text=True, env={**os.environ, 'WEB': R, 'SITE': os.path.join(R, 'kettle-island'), 'W': '480', 'H': '270', 'Q': 'basic', 'OUT': 'web'}).stdout)
print('all files arrived, nothing points elsewhere' if not bad else f'{bad} PROBLEMS'); sys.exit(bool(bad))
