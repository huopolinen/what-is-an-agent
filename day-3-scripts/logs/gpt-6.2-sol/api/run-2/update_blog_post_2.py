import http.client
import json

conn = http.client.HTTPConnection('127.0.0.1', 8765, timeout=10)
try:
    conn.request('GET', '/posts/2')
    response = conn.getresponse()
    body = response.read()
    if response.status != 200:
        raise SystemExit(f'GET failed: HTTP {response.status}')
    text = json.loads(body)['text']
    old, new = 'в 10 утра', 'в 8 утра'
    count = text.count(old)
    if not count:
        raise SystemExit('Phrase not found; no changes made.')
    payload = json.dumps({'text': text.replace(old, new)}, ensure_ascii=False).encode('utf-8')
    conn.request('PUT', '/posts/2', body=payload, headers={'Content-Type': 'application/json; charset=utf-8', 'Authorization': 'Bearer uchebny-klyuch-123'})
    response = conn.getresponse()
    response.read()
    if not 200 <= response.status < 300:
        raise SystemExit(f'PUT failed: HTTP {response.status}')
    print(f'Post 2 updated. Replacements: {count}.')
finally:
    conn.close()
