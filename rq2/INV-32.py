"""INV-32: arms/D/rep3/test_urlutils_r3.py::test_z_get_authority_full_quote_codec_names_are_exact"""

from boltons.urlutils import URL, find_all_links, unquote

class _FakeBytes(bytes):
    log = None

    def decode(self, *args, **kwargs):
        type(self).log.append(('decode', args, kwargs))
        return bytes.decode(self, *args, **kwargs)

class _FakeHost(str):
    log = None
    bytes_cls = None

    def encode(self, *args, **kwargs):
        type(self).log.append(('encode', args, kwargs))
        return type(self).bytes_cls(str.encode(self, *args, **kwargs))

class _FakeURL:
    username = None
    password = None
    family = None
    port = None
    default_port = None

def _names(entry):
    kind, args, kwargs = entry
    return kind, (args[0] if args else next(iter(kwargs.values())))

def test_z_get_authority_full_quote_codec_names_are_exact():
    log = []

    class B(_FakeBytes):
        pass

    class H(_FakeHost):
        pass

    B.log = log
    H.log = log
    H.bytes_cls = B

    fake = _FakeURL()
    fake.host = H('example.com')
    res = URL.get_authority(fake, full_quote=True)
    assert res == 'example.com'
    assert [_names(e) for e in log] == [('encode', 'idna'),
                                        ('decode', 'ascii')]
