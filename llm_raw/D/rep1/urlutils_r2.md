```python
import pytest

from boltons.urlutils import URL, URLParseError, find_all_links, parse_url


def _join_all(items):
    return ''.join(i if isinstance(i, str) else i.to_text() for i in items)


@pytest.mark.parametrize('before, after', [
    ('(', ')'),
    ('<', '>'),
    ('"', '"'),
    ("'", "'"),
    ('[', ']'),
    ('see ', ' now'),
    ('x, ', ', y'),
    ('', '.'),
    ('', '!'),
    ('line\n', '\nnext'),
])
def test_find_all_links_url_text_is_only_group_one_r2(before, after):
    url = 'https://a.com/x'
    text = before + url + after
    res = find_all_links(text, with_text=True)
    urls = [r for r in res if isinstance(r, URL)]
    assert len(urls) == 1
    # the URL object must hold exactly the matched URL, not surrounding
    # characters, so that text pieces and URLs reassemble to the input
    assert urls[0].to_text() == url
    assert _join_all(res) == text


def test_find_all_links_wrapped_urls_reassemble_r2():
    text = '(https://a.com/x) and <http://b.org/y> or "https://c.net/z".'
    res = find_all_links(text, with_text=True)
    urls = [r for r in res if isinstance(r, URL)]
    assert len(urls) == 3
    assert _join_all(res) == text
    for u in urls:
        assert u.to_text() in text
        assert not u.to_text().startswith(('(', '<', '"'))
        assert not u.to_text().endswith((')', '>', '"', '.'))


@pytest.mark.parametrize('bad', [
    'http://a.com/#x\ny',
    'http://a.com/?q=1\n',
    'a\nb',
    '\n',
    '\r\n',
    'http://a\nb/',
    '?\n',
    '#a\nb',
    'x\n#y',
])
def test_parse_url_unparsable_error_message_r2(bad):
    try:
        parse_url(bad)
    except URLParseError as exc:
        assert str(exc) == 'could not parse url: %r' % bad
        assert str(exc) != 'None'
        assert 'could not parse url' in str(exc)
        assert repr(bad) in str(exc)
    # inputs the parser accepts are not an error; nothing more to assert
```
