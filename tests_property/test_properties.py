"""Property-based and differential tests for the core modules (Hypothesis).

AI-drafted; the properties to keep are a human decision (see strategy/).
"""

import itertools
import subprocess
from datetime import date, datetime, timedelta, timezone

from hypothesis import given, settings
from hypothesis import strategies as st

from boltons.strutils import (args2cmd, bytes2human, complement_int_list, ellipsize,
                              format_int_list, int_ranges_from_int_list, iter_splitlines,
                              parse_int_list)
from boltons.timeutils import daterange, dt_to_timestamp, isoparse
from boltons.urlutils import URL, find_all_links, resolve_path_parts, unquote, unquote_to_bytes

settings.register_profile("project", max_examples=500, deadline=None, derandomize=True)
settings.load_profile("project")

DATES = st.dates(date(1900, 1, 1), date(2200, 12, 31))
OFFSETS = st.integers(-(24 * 60 - 1), 24 * 60 - 1).map(lambda m: timezone(timedelta(minutes=m)))
INTS = st.lists(st.integers(0, 60))


# --- timeutils -------------------------------------------------------------

@given(st.datetimes(timezones=st.none() | OFFSETS))
def test_isoparse_agrees_with_fromisoformat(dt):
    """Differential: same result as the standard library on isoformat() output."""
    text = dt.isoformat()
    parsed, expected = isoparse(text), datetime.fromisoformat(text)
    assert parsed == expected == dt
    assert parsed.utcoffset() == expected.utcoffset()


@given(st.datetimes(min_value=datetime(1900, 1, 1), timezones=OFFSETS))
def test_dt_to_timestamp_agrees_with_stdlib(dt):
    assert abs(dt_to_timestamp(dt) - dt.timestamp()) < 1e-4


@given(DATES, st.integers(-400, 400), st.integers(-40, 40).filter(bool), st.booleans())
def test_daterange_matches_range(start, span, step, inclusive):
    """Differential: integer steps behave like range() over ordinals."""
    stop = start + timedelta(days=span)
    end = stop.toordinal() + ((1 if step > 0 else -1) if inclusive else 0)
    expected = [date.fromordinal(n) for n in range(start.toordinal(), end, step)]
    assert list(daterange(start, stop, step, inclusive)) == expected


@given(DATES, st.integers(0, 4000), st.integers(1, 30), st.booleans())
def test_daterange_month_steps_increase_and_stay_in_bounds(start, span, months, inclusive):
    stop = start + timedelta(days=span)
    days = list(daterange(start, stop, (0, months, 0), inclusive))
    assert all(a < b for a, b in itertools.pairwise(days))
    assert all(start <= d <= stop for d in days)
    assert inclusive or stop not in days


# --- urlutils --------------------------------------------------------------

LABEL = st.text("abcdefghijklmnopqrstuvwxyz0123456789", min_size=1, max_size=8)
HOST = st.lists(LABEL, min_size=2, max_size=3).map(lambda p: ".".join(p) + ".com")
PART = st.text(st.characters(codec="utf-8", exclude_categories=["Cc", "Cs"]), max_size=8)
URLS = st.builds(
    lambda scheme, host, port, path, query, frag: (
        f"{scheme}://{host}" + (f":{port}" if port is not None else "")
        + "".join("/" + p for p in path) + (f"?{query}" if query else "")
        + (f"#{frag}" if frag else "")),
    st.sampled_from(["http", "https", "ftp"]), HOST, st.none() | st.integers(0, 65535),
    st.lists(PART, max_size=3), PART, PART)


@given(URLS, st.booleans())
def test_url_to_text_is_idempotent(text, full_quote):
    once = URL(text).to_text(full_quote=full_quote)
    assert URL(once).to_text(full_quote=full_quote) == once


@given(HOST, st.integers(0, 65535))
def test_url_port_survives_round_trip(host, port):
    assert URL(URL(f"http://{host}:{port}/").to_text()).port in (
        {port, None} if port == 80 else {port})


@given(st.text())
def test_unquote_agrees_with_stdlib(text):
    from urllib.parse import unquote as std_unquote
    assert unquote(text) == std_unquote(text)


@given(st.text("%0123456789abcdefABCDEFgz ") | st.binary())
def test_unquote_to_bytes_agrees_with_stdlib(value):
    from urllib.parse import unquote_to_bytes as std
    assert unquote_to_bytes(value) == std(value)


@given(st.lists(st.sampled_from([".", "..", "a", "b", ""]), max_size=8))
def test_resolve_path_parts_removes_dots_and_is_idempotent(parts):
    out = resolve_path_parts(["", *parts])
    assert "." not in out and ".." not in out
    assert out[0] == ""
    assert resolve_path_parts(out) == out


@given(st.lists(st.sampled_from(["see ", "www.a.com", "http://b.org/x", " and ", "!", "ftp://c.net "]),
                max_size=8), st.sampled_from(["https", False]))
def test_find_all_links_with_text_alternates(chunks, default_scheme):
    """with_text output never has two adjacent text blocks ("interleaved")."""
    tokens = find_all_links("".join(chunks), with_text=True, default_scheme=default_scheme)
    assert not any(isinstance(a, str) and isinstance(b, str) for a, b in itertools.pairwise(tokens))


# --- strutils --------------------------------------------------------------

@given(INTS)
def test_int_list_round_trip(ints):
    assert parse_int_list(format_int_list(ints)) == sorted(set(ints))


@given(INTS, st.integers(0, 70), st.integers(0, 70))
def test_complement_is_the_set_difference(ints, start, end):
    got = parse_int_list(complement_int_list(format_int_list(ints), start, end))
    assert got == sorted(set(range(start, end)) - set(ints))


@given(INTS)
def test_int_ranges_cover_exactly_the_input(ints):
    ranges = int_ranges_from_int_list(format_int_list(ints))
    assert {n for a, b in ranges for n in range(a, b + 1)} == set(ints)
    assert all(b + 1 < c for (_, b), (c, _) in itertools.pairwise(ranges))


@given(st.lists(st.text('ab \t"\\', max_size=8), max_size=4))
def test_args2cmd_agrees_with_subprocess(args):
    assert args2cmd(args) == subprocess.list2cmdline(args)


@given(st.text("ab .,;1!\n", max_size=60), st.integers(2, 40))
def test_ellipsize_never_exceeds_max_len(text, max_len):
    out = ellipsize(text, max_len)
    assert len(out) <= max_len
    assert out == text if len(text) <= max_len else out.endswith("…")


@given(st.integers(0, 1024 ** 8 - 1), st.integers(0, 3))
def test_bytes2human_never_shows_1024_of_a_smaller_unit(n, ndigits):
    assert float(bytes2human(n, ndigits)[:-1]) < 1024 or n >= 1024 ** 8 * 0.999


@given(st.text("ab\n\r\x0b\x0c\x85  "))
def test_iter_splitlines_agrees_with_splitlines(text):
    """Same lines as str.splitlines, plus a final '' after a trailing line end."""
    expected = text.splitlines()
    if text and text[-1] in "\n\r\x0b\x0c\x85  ":
        expected.append("")
    assert list(iter_splitlines(text)) == expected
