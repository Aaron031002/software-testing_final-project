"""Minimal reproductions of suspected boltons defects. Prints what really happens.

Run: bash scripts/reproduce.sh
"""

from datetime import datetime, timedelta

from boltons.strutils import unwrap_text
from boltons.timeutils import parse_timedelta, relative_time
from boltons.urlutils import URL, find_all_links, register_scheme


def show(label, func):
    try:
        print(f"{label}\n    -> {func()!r}")
    except Exception as exc:
        print(f"{label}\n    -> raises {type(exc).__name__}: {exc}")


show("F1 find_all_links('www.a.com see www.b.com', with_text=True, default_scheme=False)",
     lambda: find_all_links("www.a.com see www.b.com", with_text=True, default_scheme=False))
show("F2 parse_timedelta('5 months')", lambda: parse_timedelta("5 months"))
show("F2 parse_timedelta('5 decades')", lambda: parse_timedelta("5 decades"))
show("F3 parse_timedelta('1h 1h')", lambda: parse_timedelta("1h 1h"))
show("F4 parse_timedelta('1h junk')", lambda: parse_timedelta("1h junk"))
now = datetime(2026, 1, 1)
show("F5 relative_time(now - 59.9s, now)", lambda: relative_time(now - timedelta(seconds=59.9), now))
show("F5 relative_time(now - 23h59m, now)", lambda: relative_time(now - timedelta(hours=23, minutes=59), now))


def port_without_netloc_flag():
    register_scheme("btdemo", default_port=1234)
    return URL("btdemo://host/").default_port


show("F6 register_scheme('btdemo', default_port=1234); URL('btdemo://host/').default_port",
     port_without_netloc_flag)
show(r"F7 unwrap_text('a\n\n\nb', ending=None)", lambda: unwrap_text("a\n\n\nb", ending=None))
