```python
from boltons import strutils
from boltons.strutils import singularize


def test_singularize_leaves_every_known_singular_unchanged_r2():
    s2p = strutils._IRR_S2P
    p2s = strutils._IRR_P2S
    assert s2p
    for sing in list(s2p):
        for variant in (sing, sing.upper(), sing.title()):
            assert singularize(variant) == variant, (sing, variant)
        # a known singular must be returned as-is, even when it is not
        # also listed as a plural and ends in 's'
        if sing not in p2s:
            assert singularize(sing) == sing, sing


def test_singularize_blank_returned_verbatim_r2():
    assert singularize('') == ''
    assert singularize('  \t ') == '  \t '
```
