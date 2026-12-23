from pathlib import Path
import runpy

p = Path('count_blog_views.py')
s = p.read_text(encoding='utf-8')
s = s.replace('        if tag == \'time\' and self.post is not None and a.get(\'datetime\'):\n', '        if tag == \'span\' and self.post is not None:\n            is_views = \'tgme_widget_message_views\' in classes\n            self.spans.append(is_views)\n            self.views += is_views\n        if tag == \'time\' and self.post is not None and a.get(\'datetime\'):\n')
s = s.replace('        self.divs = []', '        self.divs = []\n        self.spans = []')
s = s.replace('    def handle_endtag(self, tag):\n', '    def handle_endtag(self, tag):\n        if tag == \'span\' and self.post is not None and self.spans:\n            self.views -= self.spans.pop()\n')
s = s.replace('            self.rows.append(self.post)\n', '            self.rows.append(self.post)\n            self.spans.clear()\n            self.views = 0\n')
compile(s, str(p), 'exec')
out = p.with_name('count_blog_views_fixed.py')
out.write_text(s, encoding='utf-8')
runpy.run_path(str(out), run_name='__main__')