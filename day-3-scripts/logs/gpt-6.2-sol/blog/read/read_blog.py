import urllib.request
from html.parser import HTMLParser

class Posts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.post = None
        self.depth = 0
        self.parts = []
        self.posts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'div':
            if self.depth:
                self.depth += 1
            else:
                if attrs.get('data-post', '').startswith('sekta_claude_code/'):
                    self.post = attrs['data-post']
                if 'tgme_widget_message_text' in attrs.get('class', '').split():
                    self.depth = 1
                    self.parts = []
        elif tag == 'br' and self.depth:
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag == 'div' and self.depth:
            self.depth -= 1
            if not self.depth and self.post:
                self.posts.append((self.post, ''.join(self.parts).strip()))

    def handle_data(self, data):
        if self.depth:
            self.parts.append(data)

req = urllib.request.Request('https://t.me/s/sekta_claude_code', headers={'User-Agent':'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=20) as response:
    html = response.read().decode('utf-8', errors='replace')
parser = Posts()
parser.feed(html)
for post, text in parser.posts[-7:]:
    print('https://t.me/' + post, text, sep='\n', end='\n\n')
if not parser.posts:
    print('No posts extracted.')
