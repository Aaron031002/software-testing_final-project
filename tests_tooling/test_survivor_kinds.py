from bt.survivor_kinds import changed_line, raise_lines


def test_changed_line_counts_context_but_not_added_lines():
    diff = "# name: survived\n--- a\n+++ b\n@@ -55,4 +55,4 @@\n a\n b\n-old\n+new\n c\n"
    assert changed_line(diff) == 57


def test_raise_lines_point_at_the_raise_in_daterange():
    from bt.generate import SOURCE
    lines = (SOURCE / "timeutils.py").read_text(encoding="utf-8").splitlines()
    start = next(i for i, text in enumerate(lines) if text.startswith("def daterange("))
    first = min(raise_lines()["timeutils.daterange"])
    assert "raise TypeError" in lines[start + first - 1]
