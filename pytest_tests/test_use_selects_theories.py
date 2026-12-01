"""`Use` chooses the theories a file is checked with.

A file of proofs may begin with `Use NAME.` lines (`source/Theories.py`, and
`source/validate_all_proofs.py` for the files). A NAME that is a theory pulls it
in together with the theories it is built on, a file may name several theories, and
a file with no `Use` line is checked with every theory, as every file was before.
Using a file pulls in what that file was checked with. The language and the rules of
a file are those of what its `Use` lines pull in, on the common logic backend, and
of nothing else: `Use ZFC.` makes a file speak of `In` and `=` and cite the nine
axioms, and a proof in it that says "x is in A", or cites `Set property`, is refused.

The tests write small files to a temporary directory and run the whole checker over
them, so each claim is about what the checker does with a file.
"""
from __future__ import annotations

import importlib
from typing import NamedTuple, Optional

import pytest

from .file_fixtures import PAIR_TRANSPORT, citing, record_checks, uses, verdicts, write
from .support import mp as vap, pp

theories = importlib.import_module("SyLoPy.source.Theories")


# ---------------------------------------------------------------------------
# What there is to say, and which theory has it
# ---------------------------------------------------------------------------

class Snippet(NamedTuple):
    lines: str
    owner: Optional[str]  # the title of the theory whose language the lines need; None: the base logic


VOCABULARY = {
    "a propositional letter": Snippet(
        "1. Let P, Q be propositions. (Declaration)\n"
        "2. P or not P. (Premise)\n", None),
    "the rule Algebra": Snippet(
        "1. Let a, b be any object. (Declaration)\n"
        "2. a = b. (Premise)\n"
        "3. b = a. (Algebra from 2)\n", None),
    "the phrase are equal": Snippet(
        "1. Let a, b be any object. (Declaration)\n"
        "2. a and b are equal. (Premise)\n", None),
    "an axiom of ZFC": Snippet(
        "1. Let a, b be any object. (Declaration)\n"
        "2. exists Y, forall u, (In(u, Y) iff (u = a or u = b)). (Axiom of pairing)\n", "ZFC"),
    "the phrase is in": Snippet(
        "1. Let x be any object. (Declaration)\n"
        "2. Let A be any set. (Declaration)\n"
        "3. x is in A. (Premise)\n", "set theory"),
    "the phrase is a subset of": Snippet(
        "1. Let A, B be any set. (Declaration)\n"
        "2. A is a subset of B. (Premise)\n", "set theory"),
    "the function Union": Snippet(
        "1. Let A, B be any set. (Declaration)\n"
        "2. In(A, Union(A, B)). (Premise)\n", "set theory"),
    "the rule Set property": Snippet(
        "1. Let A be any set. (Declaration)\n"
        "2. exists Y, forall u, (In(u, Y) iff (In(u, A) and not u = u)). (Separation)\n"
        "3. Let Y be such a set. (Existence from 2)\n"
        "4. In(Y, Y). (Premise)\n"
        "5. In(Y, A) and not Y = Y. (Set property, 3, 4)\n", "set theory"),
    "the integers": Snippet(
        "1. Let a be any object. (Declaration)\n"
        "2. Int(a). (Premise)\n", "number theory"),
    "an axiom of the integers": Snippet(
        "1. forall x, forall y, ((Int(x) and Int(y)) -> Int(Times(x, y))). (Axiom)\n", "number theory"),
    "the order Less": Snippet(
        "1. Let a, b be any object. (Declaration)\n"
        "2. Less(a, b). (Premise)\n", "order theory"),
    "the phrase is less than": Snippet(
        "1. Let a, b be any object. (Declaration)\n"
        "2. a is less than b. (Premise)\n", "order theory"),
    "a relation": Snippet(
        "1. Let X be any set, R be a reflexive relation on X, a be in X. (Declaration)\n"
        "2. R(a,a). (Relation Reflexivity from 1)\n", "discrete math"),
}


def proof(lines: str, number: int = 1) -> str:
    return f"# {number}: Test {number}\n## Proof that\n### x\n\n{lines}"


def check(tmp_path, use, lines):
    """`(accepted, message, implementation_error)` for a proof of `lines` in a file with the `Use` lines `use`."""
    (result,) = vap.check_file(write(tmp_path, "F", uses(*use), proof(lines)))
    return result.ok, result.message, result.implementation_error


def pulled_in(selection):
    """The titles of the theories that naming `selection` pulls in."""
    chosen = theories.theories_named(selection)
    return {theory.title for theory in chosen} | {lower.title for theory in chosen for lower in theories.built_on(theory)}


# ---------------------------------------------------------------------------
# A file has what its Use lines pull in, and nothing else
# ---------------------------------------------------------------------------

SELECTIONS = [
    None,  # no `Use` line
    ["ZFC"], ["set theory"], ["number theory"], ["order theory"], ["discrete math"],
    ["ZFC", "number theory"], ["number theory", "discrete math"], ["discrete math", "number theory"],
    ["set theory", "order theory"], ["ZFC", "discrete mathematics"], ["Number  Theory", "zfc"],
]


def selection_id(selection):
    return "no Use line" if selection is None else " + ".join(selection)


@pytest.mark.parametrize("selection", SELECTIONS, ids=selection_id)
@pytest.mark.parametrize("name", VOCABULARY)
def test_a_file_has_what_its_use_lines_pull_in_and_nothing_else(tmp_path, selection, name):
    snippet = VOCABULARY[name]
    ok, message, crashed = check(tmp_path, selection or (), snippet.lines)
    assert not crashed, message
    if selection is None:
        expected = True  # every theory
    else:
        expected = snippet.owner is None or snippet.owner in pulled_in(selection)
    assert ok == expected, message


@pytest.mark.parametrize("name, reason", [
    ("the phrase is in", "Unrecognized formula syntax: 'x is in A'"),
    ("the phrase is a subset of", "Unrecognized formula syntax: 'A is a subset of B'"),
    ("the function Union", "function 'Union' is used but has not been declared"),
    ("the rule Set property", "no rule named 'SetProperty'"),
    ("the integers", "'Int' is used but has not been declared"),
    ("the order Less", "'Less' is used but has not been declared"),
    ("the phrase is less than", "Unrecognized formula syntax: 'a is less than b'"),
    ("a relation", "Unrecognized formula syntax"),
])
def test_zfc_refuses_what_it_does_not_have_and_says_why(tmp_path, name, reason):
    ok, message, _ = check(tmp_path, ["ZFC"], VOCABULARY[name].lines)
    assert not ok
    assert reason in message, message


def test_a_theory_built_on_zfc_refuses_what_it_is_not_built_on(tmp_path):
    ok, message, _ = check(tmp_path, ["set theory"], VOCABULARY["a relation"].lines)
    assert not ok and "no rule named 'RelationReflexivity'" in message, message
    ok, message, _ = check(tmp_path, ["discrete math"], VOCABULARY["the integers"].lines)
    assert not ok and "'Int' is used but has not been declared" in message, message
    ok, message, _ = check(tmp_path, ["number theory"], VOCABULARY["the order Less"].lines)
    assert not ok and "'Less' is used but has not been declared" in message, message


def test_an_axiom_of_zfc_is_cited_by_name_in_every_theory_that_has_it(tmp_path):
    for selection in (["ZFC"], ["set theory"], ["number theory"], ["order theory"], ["discrete math"]):
        ok, message, _ = check(tmp_path, selection, VOCABULARY["an axiom of ZFC"].lines)
        assert ok, (selection, message)


def test_the_order_of_the_use_lines_does_not_matter(tmp_path):
    for name, snippet in VOCABULARY.items():
        forward = check(tmp_path, ["number theory", "discrete math"], snippet.lines)
        backward = check(tmp_path, ["discrete math", "number theory"], snippet.lines)
        assert forward == backward, name
        assert forward[0] == (snippet.owner is None or snippet.owner in pulled_in(["number theory", "discrete math"])), name


# ---------------------------------------------------------------------------
# The theories
# ---------------------------------------------------------------------------

def keys(environment):
    return (
        {(type(rule).__name__, getattr(rule, "name", "")) for rule in environment.rules},
        {declaration.name for declaration in environment.declarations},
    )


def test_a_name_is_one_theory_and_every_title_is_a_name():
    seen = {}
    for theory in theories.THEORIES:
        assert theories.normalize(theory.title) in theory.names
        for name in theory.names:
            assert name == theories.normalize(name)
            assert name not in seen, f"{name!r} names two theories"
            seen[name] = theory
    assert theories.THEORY_NAMES == frozenset(seen)


@pytest.mark.parametrize("name, title", [
    ("ZFC", "ZFC"), ("zfc", "ZFC"), ("  Zfc ", "ZFC"),
    ("set theory", "set theory"), ("SET   THEORY", "set theory"),
    ("number theory", "number theory"), ("order theory", "order theory"),
    ("discrete math", "discrete math"), ("Discrete Mathematics", "discrete math"),
])
def test_a_use_line_names_a_theory_in_any_case_and_spacing(name, title):
    assert theories.theory_named(name).title == title


def test_every_theory_together_is_what_a_file_with_no_use_line_has():
    """The environment of a file with no `Use` line is made without the registry; the two
    agree on what there is, so naming every theory loses nothing that the default has."""
    assert keys(theories.environment_for(theories.THEORIES)) == keys(pp.default_theory_environment())


def test_the_theories_named_are_each_once_in_the_order_of_the_theories():
    named = theories.theories_named(["discrete math", "ZFC", "zfc", "Discrete Mathematics", "set theory"])
    assert [theory.title for theory in named] == ["ZFC", "set theory", "discrete math"]


def test_an_unknown_name_is_refused_and_the_theories_there_are_are_listed():
    with pytest.raises(theories.UnknownTheory) as refused:
        theories.theory_environment(["ZFC", "topology"])
    message = str(refused.value)
    assert "'topology'" in message
    for theory in theories.THEORIES:
        assert theory.title in message


def test_a_theory_comes_after_the_theories_it_is_built_on():
    titles = [theory.title for theory in theories.THEORIES]
    for theory in theories.THEORIES:
        for lower in theory.builds_on:
            assert titles.index(lower) < titles.index(theory.title), (theory.title, lower)


@pytest.mark.parametrize("theory", theories.THEORIES, ids=lambda theory: theory.title)
def test_a_theory_has_the_rules_and_the_symbols_of_what_it_is_built_on(theory):
    rules, symbols = keys(theory.environment())
    for lower in theories.built_on(theory):
        lower_rules, lower_symbols = keys(lower.environment())
        assert lower_rules <= rules, (theory.title, lower.title)
        assert lower_symbols <= symbols, (theory.title, lower.title)


def test_the_same_theories_give_the_same_environment_however_they_are_named():
    two = theories.theory_environment(["number theory", "discrete math"])
    assert two is theories.theory_environment(["discrete mathematics", "NUMBER theory", "number theory"])
    # A theory that another is built on adds nothing to it.
    assert theories.theory_environment(["ZFC", "set theory"]) is theories.theory_environment(["set theory"])
    assert theories.theory_environment(["ZFC"]) is not theories.theory_environment(["set theory"])


def test_no_theory_is_the_base_logic_alone():
    environment = theories.theory_environment([])
    assert not any(declaration.name == "In" for declaration in environment.declarations)
    assert environment.name == "base logic"


# ---------------------------------------------------------------------------
# A file that uses a file
# ---------------------------------------------------------------------------

NAIVE = proof(VOCABULARY["the phrase is in"].lines, number=2)


def test_a_file_that_uses_a_file_has_the_theories_that_file_was_checked_with(tmp_path):
    a = write(tmp_path, "A", uses("ZFC"), PAIR_TRANSPORT)
    b = write(tmp_path, "B", uses("A"), citing("Use pair transport"), NAIVE)
    # The theorem of A is cited; B is checked with ZFC only, which does not have "is in".
    assert verdicts(vap.check_files([a, b])) == [("A.txt", "1", True), ("B.txt", "1", True), ("B.txt", "2", False)]


def test_a_file_may_name_a_theory_besides_the_file_it_uses(tmp_path):
    a = write(tmp_path, "A", uses("ZFC"), PAIR_TRANSPORT)
    b = write(tmp_path, "B", uses("A", "set theory"), citing("Use pair transport"), NAIVE)
    assert verdicts(vap.check_files([a, b])) == [("A.txt", "1", True), ("B.txt", "1", True), ("B.txt", "2", True)]


def test_a_file_that_uses_a_file_with_every_theory_has_every_theory(tmp_path):
    d = write(tmp_path, "D", PAIR_TRANSPORT)
    c = write(tmp_path, "C", uses("ZFC", "D"), citing("Use pair transport"), NAIVE)
    assert verdicts(vap.check_files([d, c])) == [("D.txt", "1", True), ("C.txt", "1", True), ("C.txt", "2", True)]


def test_a_file_that_only_uses_a_file_has_what_that_file_was_checked_with(tmp_path):
    a = write(tmp_path, "A", uses("ZFC"), PAIR_TRANSPORT)
    b = write(tmp_path, "B", uses("A"), citing("Use pair transport"))
    c = write(tmp_path, "C", uses("B"), NAIVE)
    results = vap.check_files([a, b, c])
    assert verdicts(results)[-1] == ("C.txt", "2", False)  # ZFC came through B from A
    assert "Unrecognized formula syntax" in results[-1].message


def test_a_file_with_no_use_line_is_checked_as_every_file_was_before(tmp_path, monkeypatch):
    """The resources of the bare proofs and the default environment; a file with `Use`
    lines gets the environment of the theories they pull in, and no resource besides."""
    calls = []
    run = vap.run_multi_proof_file

    def spy(text, *arguments, **keywords):
        calls.append(keywords)
        return run(text, *arguments, **keywords)

    monkeypatch.setattr(vap, "run_multi_proof_file", spy)
    vap.check_file(write(tmp_path, "plain", PAIR_TRANSPORT))
    vap.check_file(write(tmp_path, "zfc", uses("ZFC"), PAIR_TRANSPORT))
    plain, selected = calls
    assert plain.get("environment") is None
    assert plain["axioms"] is vap.BARE_PROOF_AXIOMS
    assert plain["rules"] is vap.BARE_PROOF_RULES
    assert plain["declarations"] is vap.BARE_PROOF_DECLARATIONS
    assert selected["environment"] is theories.theory_environment(["ZFC"])
    assert not {"axioms", "rules", "declarations"} & set(selected)


def test_the_theories_of_a_file_are_found_from_the_use_lines(tmp_path):
    plain = write(tmp_path, "plain", PAIR_TRANSPORT)
    zfc_only = write(tmp_path, "zfc_only", uses("ZFC"), PAIR_TRANSPORT)
    several = write(tmp_path, "several", uses("discrete math", "ZFC", "zfc"), PAIR_TRANSPORT)
    refused_line = write(tmp_path, "refused_line", uses("ZFC", "no such file"), PAIR_TRANSPORT)
    all_five = write(tmp_path, "all_five", uses(
        "discrete math", "order theory", "number theory", "ZFC", "set theory"), PAIR_TRANSPORT)
    only_a_file = write(tmp_path, "only_a_file", uses("plain"), PAIR_TRANSPORT)
    through_a_file = write(tmp_path, "through_a_file", uses("zfc_only"), PAIR_TRANSPORT)

    def found(path):
        chosen = vap.file_theories(path, path.read_text())
        return None if chosen is None else [theory.title for theory in chosen]

    assert found(plain) is None                      # no `Use` line: every theory
    assert found(zfc_only) == ["ZFC"]
    assert found(several) == ["ZFC", "discrete math"]  # each once, in the order of the theories
    assert found(all_five) == [theory.title for theory in theories.THEORIES]
    assert found(refused_line) == ["ZFC"]            # a line that is refused pulls in nothing
    assert found(only_a_file) is None                # it uses a file that has every theory
    assert found(through_a_file) == ["ZFC"]


def test_finding_the_theories_of_files_that_use_each_other_ends(tmp_path):
    a = write(tmp_path, "A", uses("B"), PAIR_TRANSPORT)
    write(tmp_path, "B", uses("A", "ZFC"), PAIR_TRANSPORT)
    assert vap.file_theories(a, a.read_text()) is not None


# ---------------------------------------------------------------------------
# The files of this repository
# ---------------------------------------------------------------------------

ZFC_DIRECTORY = vap.ROOT / "tests" / "testZFC"


def test_the_zfc_fixtures_are_checked_by_the_runner():
    assert "tests/testZFC" in vap.ENFORCED_DIRS
    for name, proofs in (("zfc_theorems", 9), ("zfc_alone_refuses", 11)):
        results = vap.check_file(ZFC_DIRECTORY / f"{name}.txt")
        assert len(results) == proofs
        assert all(result.passed for result in results), [r for r in results if not r.passed]


def test_the_proofs_of_zfc_alone_are_refused_by_the_use_line_and_by_nothing_else(tmp_path):
    """Take the `Use ZFC.` line off the file of what ZFC leaves out and every proof but
    the ninth, which states an axiom without citing it by name, is accepted."""
    text = (ZFC_DIRECTORY / "zfc_alone_refuses.txt").read_text()
    assert text.count("Use ZFC.\n") == 1
    results = vap.check_file(write(tmp_path, "F", text.replace("Use ZFC.\n", "")))
    assert {result.proof_id: result.ok for result in results} == {
        str(number): number != 9 for number in range(1, 12)
    }


def test_the_two_theory_fixture_needs_both_use_lines(tmp_path):
    text = (vap.ROOT / "tests" / "testDiscreteMath" / "use_two_theories.txt").read_text()
    (result,) = vap.check_file(write(tmp_path, "both", text))
    assert result.passed, result.message
    for dropped in ("Use number theory.\n", "Use discrete math.\n"):
        assert text.count(dropped) == 1
        (result,) = vap.check_file(write(tmp_path, "one", text.replace(dropped, "")))
        assert not result.passed, f"still accepted without {dropped.strip()}"


# ---------------------------------------------------------------------------
# Saved results
# ---------------------------------------------------------------------------

PAIR_OF_OBJECTS = """\
# 1: Any two objects have a pair
## Proof that
### there is a set whose members are a and b,
### then exists Y, forall u, (In(u, Y) iff (u = a or u = b)).

1. Let a, b be any object. (Declaration)
2. exists Y, forall u, (In(u, Y) iff (u = a or u = b)). (Axiom of pairing)
"""

CITING_THE_PAIR = """\
# 1: A pair of two other objects
## Proof that
### then exists Y, forall u, (In(u, Y) iff (u = c or u = d)).

1. Let c, d be any object. (Declaration)
2. exists Y, forall u, (In(u, Y) iff (u = c or u = d)). (Any two objects have a pair)
"""


def test_a_file_that_uses_zfc_is_saved_and_a_later_run_cites_its_theorem(tmp_path, monkeypatch):
    a = write(tmp_path, "A", uses("ZFC"), PAIR_OF_OBJECTS)
    b = write(tmp_path, "B", uses("A"), CITING_THE_PAIR)
    first = vap.open_saved_results(tmp_path / "saved")
    assert all(result.passed for result in vap.check_files([a, b], first))
    assert first.stored == ["A.txt", "B.txt"]

    names = record_checks(monkeypatch)
    later = vap.open_saved_results(first.directory)
    assert all(result.passed for result in vap.check_files([a, b], later))
    assert names == [] and later.replayed == ["A.txt", "B.txt"]

    # Only B is checked, with A's theorem as an earlier run saved it.
    names.clear()
    again = vap.open_saved_results(first.directory)
    b.write_text(b.read_text() + "\n")  # a new text for B, a saved result for A
    assert verdicts(vap.check_files([b], again)) == [("B.txt", "1", True)]
    assert names == ["B.txt"] and again.replayed == []
