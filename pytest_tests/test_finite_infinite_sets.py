from pathlib import Path

import pytest

from .support import mp, pp, pl, fl, tl, st


def c(name):
    return tl.ConstantTerm(name, name)


def test_finite_and_infinite_declarations_add_core_claims():
    entries, _ = pp.parse_proof_text(
        "1. Let A be a finite set, B be an infinite set. (Declaration)\n"
    )
    claims = entries[0][1]
    assert [repr(claim) for claim in claims] == ["Finite(A)", "Infinite(B)"]
    declarations = {d.name: d for d in entries[0][2][1]}
    assert declarations["A"].type_name == "set"
    assert declarations["B"].type_name == "set"
    assert pl.Proof(entries).check()[0]


def test_typed_bijection_declaration_adds_relation_claim():
    entries, _ = pp.parse_proof_text(
        "1. Let A be a set, B be a set, f: A -> B be a bijection. (Declaration)\n"
    )
    claims = entries[0][1]
    claim_list = claims if isinstance(claims, list) else [claims]
    assert [repr(claim) for claim in claim_list] == ["Bijection(f, A, B)"]
    declarations = {d.name: d for d in entries[0][2][1]}
    function = declarations["f"]
    assert function.kind == pl.DeclarationKind.FUNCTION
    assert function.arity == 1
    assert dict(function.metadata)["domain"] == "A"
    assert dict(function.metadata)["codomain"] == "B"
    assert dict(function.metadata)["bijection"] is True
    assert pl.Proof(entries).check()[0]


def test_surface_finite_infinite_and_bijection_claims():
    assert repr(st.parse_set_formula("A is finite")) == "Finite(A)"
    assert repr(st.parse_set_formula("B is infinite")) == "Infinite(B)"
    assert repr(
        st.parse_set_formula("f is a bijection from A to B")
    ) == "Bijection(f, A, B)"


# Issue 185: a function word is not the name of a set.  The words are listed here
# in full, not read back from the parser, so that dropping one from the parser
# fails a test.
FUNCTION_WORDS = [
    "there",
    "it", "itself", "this", "that",
    "some", "any", "each", "every", "all", "no",
    "something", "anything", "everything", "nothing",
]

# One phrase for each family that reads a name where {} stands: emptiness,
# cardinality, finiteness, subset, membership, the operations, the identity
# phrases, disjointness, the power set, and the three names of the bijection phrase.
NAME_SLOTS = [
    "{} is empty",
    "{} is nonempty",
    "{} has no elements",
    "{} has an element",
    "{} has cardinality 3",
    "{} has 3 elements",
    "{} is finite",
    "{} is a finite set",
    "{} is infinite",
    "{} is a subset of B",
    "B is a subset of {}",
    "x is in {}",
    "x belongs to {}",
    "x does not belong to {}",
    "{} contains x",
    "{} does not contain x",
    "{} union B is empty",
    "B union {} is empty",
    "{} intersection B is empty",
    "B cross {} is empty",
    "{} is the union of B and C",
    "B is the union of {} and C",
    "B is the union of C and {}",
    "{} is disjoint from B",
    "the power set of {} is finite",
    "{} is a bijection from A to B",
    "f is a bijection from {} to B",
    "f is a bijection from A to {}",
]

# A set display reads each element as a set term.
DISPLAY_SLOTS = ["A = {{{}}}", "A = {{e, {}}}", "A = {{{}, e}}"]

# Names that must stay names: an ordinary one, names that contain or start with a
# function word, and the letter a (an article is not a function word here).
ORDINARY_NAMES = ["S", "item", "there2", "some_set", "all_sets", "a"]

FUNCTION_WORD_FIXTURE = (
    Path(__file__).resolve().parents[1] / "tests" / "testSetTheory" / "function_word_names.txt"
)


def _parse_set_theory_line(surface):
    return pp._ElaborationContext(st.SET_THEORY_ENVIRONMENT).parse_core_formula(surface)


def _refusal(surface):
    """The message a line is refused with, or None if it parses."""
    try:
        _parse_set_theory_line(surface)
    except ValueError as error:
        return str(error)
    return None


def _spellings(word):
    # Capitalized is how a word is written at the start of a sentence.
    return [word, word.capitalize(), word.upper()]


@pytest.mark.parametrize("slot", NAME_SLOTS + DISPLAY_SLOTS)
def test_every_name_slot_is_a_real_phrase_for_an_ordinary_name(slot):
    # Without this, a mistake in a slot would make the refusals below pass by themselves.
    for name in ORDINARY_NAMES:
        surface = slot.format(name)
        assert _refusal(surface) is None, (surface, _refusal(surface))


@pytest.mark.parametrize("slot", NAME_SLOTS)
def test_function_word_is_not_the_name_of_a_set_in_any_phrase(slot):
    for word in FUNCTION_WORDS:
        for spelling in _spellings(word):
            surface = slot.format(spelling)
            message = _refusal(surface)
            assert message is not None and "Unrecognized formula syntax" in message, (surface, message)


@pytest.mark.parametrize("slot", DISPLAY_SLOTS)
def test_function_word_is_not_an_element_of_a_set_display(slot):
    for word in FUNCTION_WORDS:
        for spelling in _spellings(word):
            surface = slot.format(spelling)
            message = _refusal(surface)
            assert message is not None and "Unrecognized term syntax" in message, (surface, message)


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("A is finite", "Finite(A)"),
        ("A is a finite set", "Finite(A)"),
        ("B is infinite", "Infinite(B)"),
        ("f is a bijection from A to B", "Bijection(f, A, B)"),
        # A name that contains a function word, or starts with one, is a name.
        ("item is finite", "Finite(item)"),
        ("there2 is infinite", "Infinite(there2)"),
        ("some_set is a finite set", "Finite(some_set)"),
        ("all_sets is infinite", "Infinite(all_sets)"),
        ("f is a bijection from item to some_set", "Bijection(f, item, some_set)"),
        ("there2 is a bijection from A to B", "Bijection(there2, A, B)"),
        ("item is empty", "(∀u. ¬In(u, item))"),
        ("x is in some_set", "In(x, some_set)"),
        ("there2 union all_sets is finite", "Finite(Union(there2, all_sets))"),
        # An article is not a function word here: a is a letter, and a name.
        ("a is finite", "Finite(a)"),
        ("a is a bijection from b to c", "Bijection(a, b, c)"),
        # Core syntax is not a phrase: it names whatever object is declared.
        ("Finite(it)", "Finite(it)"),
    ],
)
def test_other_names_keep_their_formulas(surface, expected):
    assert repr(_parse_set_theory_line(surface)) == expected


def test_issue_185_sentence_is_unrecognized_not_a_claim_about_an_undeclared_name():
    # Before the fix this line was read as Bijection(there, A, B) and the proof
    # was refused later, with "constant 'there' is used but has not been declared".
    with pytest.raises(
        pp.ElaborationError,
        match=r"Line 2: Unrecognized formula syntax: 'there is a bijection from A to B'",
    ):
        pp.parse_proof_text(
            "1. Let A, B be sets. (Declaration)\n"
            "2. there is a bijection from A to B. (Premise)\n"
        )


def test_function_word_fixture_is_refused_as_unrecognized_and_its_controls_pass():
    results = mp.run_multi_proof_file(FUNCTION_WORD_FIXTURE.read_text())
    refused = [str(number) for number in range(1, 9)]
    accepted = [str(number) for number in range(9, 14)]
    assert [(number, expected, ok, crashed) for number, expected, ok, _message, crashed in results] == (
        [(number, False, False, False) for number in refused]
        + [(number, True, True, False) for number in accepted]
    )
    # Refused is not enough: the reason must be that the phrase is not in the
    # proof language, not that an object called there (or it) was never declared.
    for number, expected, _ok, message, _crashed in results:
        if not expected:
            assert "Unrecognized formula syntax" in message, (number, message)
            assert "has not been declared" not in message, (number, message)


def test_bijection_transfers_finite_and_infinite_both_directions():
    f, A, B = c("f"), c("A"), c("B")
    bijection = fl.AtomicFormula("Bijection", [f, A, B])

    finite = st.FiniteUnderBijectionRule()
    assert finite.applies(
        [fl.AtomicFormula("Finite", [A]), bijection],
        fl.AtomicFormula("Finite", [B]),
    )
    assert finite.applies(
        [bijection, fl.AtomicFormula("Finite", [B])],
        fl.AtomicFormula("Finite", [A]),
    )

    infinite = st.InfiniteUnderBijectionRule()
    assert infinite.applies(
        [fl.AtomicFormula("Infinite", [A]), bijection],
        fl.AtomicFormula("Infinite", [B]),
    )
    assert not infinite.applies(
        [fl.AtomicFormula("Finite", [A]), bijection],
        fl.AtomicFormula("Infinite", [B]),
    )


def test_malformed_property_claim_arity_is_rejected_by_symbol_validation():
    entries, _ = pp.parse_proof_text(
        "1. Let A be a set. (Declaration)\n"
        "2. Finite(A, A). (Premise)\n"
    )
    ok, message = pl.Proof(entries).check()
    assert not ok
    assert "arity" in str(message).lower()


def test_bijection_declaration_rejects_sets_not_declared_first():
    with pytest.raises(Exception, match="bijection.*|not.*declared|has not been declared"):
        pp.parse_proof_text(
            "1. f: A -> B be a bijection. (Declaration)\n"
        )


def test_explicit_finite_cardinality_surface_and_declarations():
    assert repr(st.parse_set_formula("A has cardinality 3")) == "Cardinality(A, 3)"
    assert repr(st.parse_set_formula("A has 3 elements")) == "Cardinality(A, 3)"
    assert repr(st.parse_set_formula("Cardinality(A, 3)")) == "Cardinality(A, 3)"

    entries, _ = pp.parse_proof_text(
        "1. Let A be a finite set of cardinality 3. (Declaration)\n"
    )
    claims = entries[0][1]
    claim_list = claims if isinstance(claims, list) else [claims]
    assert [repr(claim) for claim in claim_list] == ["Finite(A)", "Cardinality(A, 3)"]


def test_empty_and_cardinality_closure_rules():
    finite_empty = st.EmptySetFiniteRule()
    assert finite_empty.applies([], fl.AtomicFormula("Finite", [st.EMPTY_SET]))

    cardinality_empty = st.EmptySetCardinalityRule()
    assert cardinality_empty.applies(
        [],
        fl.AtomicFormula("Cardinality", [st.EMPTY_SET, tl.ConstantTerm("0", 0)]),
    )

    implication = st.CardinalityImpliesFiniteRule()
    A = c("A")
    assert implication.applies(
        [fl.AtomicFormula("Cardinality", [A, tl.ConstantTerm("3", 3)])],
        fl.AtomicFormula("Finite", [A]),
    )


def test_cardinality_arithmetic_rules():
    A, B = c("A"), c("B")
    power = tl.FunctionTerm("PowerSet", [A])
    assert st.CardinalityPowerSetRule().applies(
        [fl.AtomicFormula("Cardinality", [A, tl.ConstantTerm("3", 3)])],
        fl.AtomicFormula("Cardinality", [power, tl.ConstantTerm("8", 8)]),
    )

    product = tl.FunctionTerm("CartesianProduct", [A, B])
    assert st.CardinalityCartesianProductRule().applies(
        [
            fl.AtomicFormula("Cardinality", [A, tl.ConstantTerm("3", 3)]),
            fl.AtomicFormula("Cardinality", [B, tl.ConstantTerm("4", 4)]),
        ],
        fl.AtomicFormula("Cardinality", [product, tl.ConstantTerm("12", 12)]),
    )


def test_finite_operations_are_closed():
    A, B = c("A"), c("B")
    union = tl.FunctionTerm("Union", [A, B])
    assert st.FiniteUnionRule().applies(
        [
            fl.AtomicFormula("Finite", [A]),
            fl.AtomicFormula("Finite", [B]),
        ],
        fl.AtomicFormula("Finite", [union]),
    )

    product = tl.FunctionTerm("CartesianProduct", [A, B])
    assert st.FiniteCartesianProductRule().applies(
        [
            fl.AtomicFormula("Finite", [A]),
            fl.AtomicFormula("Finite", [B]),
        ],
        fl.AtomicFormula("Finite", [product]),
    )
