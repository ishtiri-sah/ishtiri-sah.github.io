"""Isolate model identifiers in displayed text without reserializing HTML."""
import re
from html.parser import HTMLParser

ARABIC = re.compile(r'[\u0621-\u064a\u066e-\u06d3]')
TOKEN = re.compile(r'(?<![A-Za-z0-9_./-])(?:[A-Za-z0-9]+(?:[-./_][A-Za-z0-9]+)+|[A-Za-z]+[0-9][A-Za-z0-9]*|[0-9]+[A-Za-z][A-Za-z0-9]*)(?![A-Za-z0-9_/-]|\.[A-Za-z0-9])')
PLAIN_DATE = re.compile(r'(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}/\d{2,4})\Z')
SKIP = {'head','style','script','title','textarea','template','pre','code','svg','math','bdi','bdo'}
VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}


def wrap_text(text):
    if not ARABIC.search(text):
        return text
    def replace(m):
        token = m[0]
        # Whitespace, prose punctuation, dates and ordinary price figures stay untouched.
        if PLAIN_DATE.fullmatch(token) or token.lower().endswith(('.com','.eg','.html')):
            return token
        if not re.search(r'[A-Za-z/-]', token):
            return token
        # Keep the existing merchant label intact for the price and disclosure parsers.
        if token in {'2B', 'B.TECH'}:
            return token
        return f'<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">{token}</span>'
    return TOKEN.sub(replace, text)


class ModelText(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.stack = []
        self.starts = [0] + [x.end() for x in re.finditer('\n', source)]
        self.patches = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        a = dict(attrs)
        isolated = (a.get('dir') or '').lower() == 'ltr' or 'isolate' in (a.get('style') or '')
        self.stack.append((tag, tag in SKIP or isolated))

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_data(self, data):
        if any(x[1] for x in self.stack):
            return
        replacement = wrap_text(data)
        if replacement != data:
            line, col = self.getpos()
            offset = self.starts[line - 1] + col
            self.patches.append((offset, offset + len(data), replacement))


def isolate_html(source):
    parser = ModelText(source)
    parser.feed(source)
    parser.close()
    for start, end, text in reversed(parser.patches):
        source = source[:start] + text + source[end:]
    return source
