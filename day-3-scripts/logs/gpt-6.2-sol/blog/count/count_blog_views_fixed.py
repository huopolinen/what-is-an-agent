from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html.parser import HTMLParser
import json
import re
from urllib.request import Request, urlopen

CHANNEL = 'sekta_claude_code'
BASE = 'https://t.me/s/' + CHANNEL

class Posts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.divs = []
        self.spans = []
        self.rows = []
        self.post = None
        self.text = self.views = 0
        self.older = []

    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        classes = set((a.get('class') or '').split())
        if tag == 'a':
            href = a.get('href') or ''
            m = re.fullmatch(r'(?:https://t\.me)?(?:/s/' + CHANNEL + r')?\?before=(\d+)', href)
            if m:
                self.older.append(int(m[1]))
        if tag == 'div':
            role = None
            m = re.fullmatch(CHANNEL + r'/(\d+)', a.get('data-post') or '')
            if m and 'tgme_widget_message' in classes and self.post is None:
                self.post = {'id': int(m[1]), 'has_text': False, 'views': '', 'datetime': None}
                role = 'post'
            elif self.post is not None:
                if 'tgme_widget_message_text' in classes:
                    role = 'text'
                    self.text += 1
                elif 'tgme_widget_message_views' in classes:
                    role = 'views'
                    self.views += 1
            self.divs.append(role)
        if tag == 'span' and self.post is not None:
            is_views = 'tgme_widget_message_views' in classes
            self.spans.append(is_views)
            self.views += is_views
        if tag == 'time' and self.post is not None and a.get('datetime'):
            self.post['datetime'] = a['datetime']

    def handle_data(self, data):
        if self.post is not None:
            if self.text and data.strip():
                self.post['has_text'] = True
            if self.views:
                self.post['views'] += data

    def handle_endtag(self, tag):
        if tag == 'span' and self.post is not None and self.spans:
            self.views -= self.spans.pop()
        if tag != 'div' or not self.divs:
            return
        role = self.divs.pop()
        if role == 'text':
            self.text -= 1
        elif role == 'views':
            self.views -= 1
        elif role == 'post':
            self.rows.append(self.post)
            self.spans.clear()
            self.views = 0
            self.post = None


def count(s):
    s = re.sub(r'\s+', '', s).upper()
    m = re.fullmatch(r'(\d+(?:[.,]\d+)?)([KMB]?)', s)
    if not m:
        return None
    n, suffix = m.groups()
    if not suffix:
        return int(n.replace(',', '').replace('.', ''))
    return int(Decimal(n.replace(',', '.')) * {'K': 1000, 'M': 1000000, 'B': 1000000000}[suffix])

cutoff = datetime.now(timezone.utc) - timedelta(days=2)
seen = set()
ranked = []
before = None
pages = 0
missing = 0
status = 'reached_end_of_public_archive'
while True:
    url = BASE if before is None else f'{BASE}?before={before}'
    try:
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15) as response:
            html = response.read().decode('utf-8', errors='replace')
    except Exception as exc:
        status = 'fetch_failed: ' + str(exc)
        break
    parser = Posts()
    parser.feed(html)
    pages += 1
    if not parser.rows:
        if pages == 1:
            status = 'no_public_posts_found'
        break
    new = [r for r in parser.rows if r['id'] not in seen and (before is None or r['id'] < before)]
    if not new:
        if parser.older and any(x < before for x in parser.older):
            status = 'pagination_incomplete'
        break
    for r in new:
        seen.add(r['id'])
        if not r['has_text']:
            continue
        try:
            dt = datetime.fromisoformat((r['datetime'] or '').replace('Z', '+00:00'))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except ValueError:
            missing += 1
            continue
        if dt > cutoff:
            continue
        value = count(r['views'])
        if value is None:
            missing += 1
            continue
        ranked.append((value, r['id'], dt.date().isoformat(), r['views'].strip()))
    before = min(r['id'] for r in new)
ranked.sort(key=lambda x: (-x[0], x[1]))
print(json.dumps({'status': status, 'pages': pages, 'posts_seen': len(seen), 'eligible': len(ranked), 'missing_data': missing, 'top': [{'views_shown': label, 'date': date, 'link': f'https://t.me/{CHANNEL}/{i}'} for _, i, date, label in ranked[:3]], 'tie_at_cutoff': len(ranked) > 3 and ranked[2][0] == ranked[3][0]}, ensure_ascii=False))