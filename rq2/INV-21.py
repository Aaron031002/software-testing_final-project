"""INV-21: arms/D/rep1/test_strutils_r3.py::test_pluralize_vowel_y_and_sibilants_r3"""

from boltons.strutils import (
    args2cmd,
    ellipsize,
    format_int_list,
    pluralize,
    singularize,
)

def test_pluralize_vowel_y_and_sibilants_r3():
    assert pluralize('toy') == 'toys'
    assert pluralize('quiz') == 'quizes'
    assert pluralize('wish') == 'wishes'
