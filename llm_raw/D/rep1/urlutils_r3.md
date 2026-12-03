```python
import re

import pytest

from boltons import urlutils
from boltons.urlutils import URLParseError, parse_url


@pytest.mark.parametrize('text', ['abc', 'http://a.com/x', ''])
def test_parse_url_no_regex_match_message_exact_r3(monkeypatch, text):
    # force the "regex did not match" branch with a pattern that never matches
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    with pytest.raises(URLParseError) as excinfo:
        parse_url(text)
    assert str(excinfo.value) == 'could not parse url: %r' % text
    assert str(excinfo.value) != 'None'


def test_parse_url_no_regex_match_is_urlparseerror_not_typeerror_r3(monkeypatch):
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    try:
        parse_url('zzz')
    except URLParseError as exc:
        assert 'could not parse url' in str(exc)
        assert "'zzz'" in str(exc)
    except Exception as exc:  # pragma: no cover
        pytest.fail('expected URLParseError, got %r' % (exc,))
    else:  # pragma: no cover
        pytest.fail('expected URLParseError')


def test_parse_url_no_regex_match_non_str_input_r3(monkeypatch):
    monkeypatch.setattr(urlutils, '_URL_RE', re.compile(r'(?!)'))
    with pytest.raises(URLParseError) as excinfo:
        parse_url(12345)
    assert str(excinfo.value) == "could not parse url: '12345'"
```
