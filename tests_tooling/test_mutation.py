from bt.mutation import WORK, located, mutant_patterns, split_mutant, stored, summarise


def test_split_mutant_function_and_method():
    assert split_mutant("boltons.timeutils.x_daterange__mutmut_12") == ("timeutils", "daterange")
    assert split_mutant("boltons.urlutils.xǁURLǁto_text__mutmut_3") == ("urlutils", "URL.to_text")
    assert split_mutant("boltons.urlutils.x__private__mutmut_1") == ("urlutils", "_private")


def test_patterns_match_the_names_mutmut_uses():
    targets = [{"module": "urlutils", "mutate": ["parse_host", "URL.to_text"]}]
    assert mutant_patterns(targets) == [
        "boltons.urlutils.x_parse_host__mutmut_*",
        "boltons.urlutils.xǁURLǁto_text__mutmut_*",
    ]


def test_untested_mutants_count_as_alive():
    s = summarise({
        "boltons.timeutils.x_a__mutmut_1": "killed",
        "boltons.timeutils.x_a__mutmut_2": "timeout",
        "boltons.timeutils.x_a__mutmut_3": "survived",
        "boltons.timeutils.x_b__mutmut_1": "no tests",
    })
    assert s["overall"]["total"] == 4
    assert s["overall"]["killed"] == 2
    assert s["overall"]["score"] == 0.5
    assert s["functions"]["timeutils.b"]["score"] == 0


def test_stored_run_directory_is_relative_and_can_be_located():
    name = stored(WORK / "runs" / "mut-x")
    assert name == "runs/mut-x"
    assert located(name) == str(WORK / "runs" / "mut-x")
