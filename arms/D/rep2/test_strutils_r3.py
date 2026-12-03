from boltons.strutils import (
    args2cmd,
    format_int_list,
    pluralize,
    singularize,
)


def test_pluralize_lady_r3():
    assert pluralize('lady') == 'ladies'
    assert pluralize('Lady') == 'Ladies'


def test_singularize_ladies_r3():
    assert singularize('ladies') == 'lady'
    assert singularize('LADIES') == 'LADY'


def test_format_int_list_two_ranges_r3():
    assert format_int_list([1, 2, 4, 5]) == '1-2,4-5'
    assert format_int_list([1, 2, 4, 5], delim_space=True) == '1-2, 4-5'


def test_args2cmd_mixed_quoting_r3():
    assert args2cmd(['a', 'b c']) == 'a "b c"'
    assert args2cmd(['a', 'b c'], sep='|') == 'a|"b c"'
