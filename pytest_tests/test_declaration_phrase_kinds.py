"""Regression coverage for declaration phrases that imply a symbol kind."""

import pytest

import SyLoPy.source.ProofParser as pp
import SyLoPy.source.ProofLogic as pl


def declarations(text):
    entries, _ = pp.parse_proof_text(text)
    found = []
    for entry in entries:
        payload = entry[2]
        if payload[0] in ("declare", "premise"):
            found.extend(payload[1])
    return found


@pytest.mark.parametrize(
    "descriptor",
    [
        "a proposition",
        "propositions",
        "a statement",
        "statements",
        "a propositional variable",
        "propositional variables",
    ],
)
def test_proposition_phrase_declarations_match_predicates(descriptor):
    phrase = declarations(f"1. Let P be {descriptor}. (Declaration)\n")
    sibling = declarations("1. Let P be a predicate. (Declaration)\n")

    assert [(item.kind, item.arity) for item in phrase] == [
        (pl.DeclarationKind.PREDICATE, 0)
    ]
    assert phrase[0].kind == sibling[0].kind


def test_unknown_descriptor_remains_an_object():
    found = declarations("1. Let a be an integer. (Declaration)\n")
    assert found[0].kind == pl.DeclarationKind.OBJECT


def test_plural_proposition_phrase_declares_each_name_as_predicate():
    found = declarations("1. Let P, Q be propositions. (Declaration)\n")
    assert [(item.name, item.kind, item.arity) for item in found] == [
        ("P", pl.DeclarationKind.PREDICATE, 0),
        ("Q", pl.DeclarationKind.PREDICATE, 0),
    ]


def test_strict_order_phrase_matches_strict_partial_order_recipe():
    entries, _ = pp.parse_proof_text(
        "1. Let X be any set, R be a strict order on X, a, b be in X. "
        "(Declaration)\n"
    )
    declarations_found = [
        item
        for entry in entries
        for item in (
            entry[2][1]
            if entry[2][0] in ("declare", "premise")
            else []
        )
    ]
    relation = next(item for item in declarations_found if item.name == "R")

    assert relation.kind == pl.DeclarationKind.PREDICATE
    assert relation.arity == 2
    assert dict(relation.metadata)["carrier"] == "X"
    assert set(dict(relation.metadata)["properties"]) == {
        "irreflexive",
        "transitive",
    }


def test_bijection_phrase_matches_typed_bijection_recipe():
    entries, _ = pp.parse_proof_text(
        "1. Let A, B be any set, f be a bijection from A to B, "
        "a be in A. (Declaration)\n"
    )
    declarations_found = [
        item
        for entry in entries
        for item in (
            entry[2][1]
            if entry[2][0] in ("declare", "premise")
            else []
        )
    ]
    function = next(item for item in declarations_found if item.name == "f")

    assert function.kind == pl.DeclarationKind.FUNCTION
    assert function.arity == 1
    assert dict(function.metadata)["domain"] == "A"
    assert dict(function.metadata)["codomain"] == "B"
    assert dict(function.metadata)["bijection"] is True


def test_valid_bijection_use_passes_full_pipeline():
    ok, error = pp.check_proof_text(
        "1. Let A, B be any set, f be a bijection from A to B, "
        "a be in A. (Declaration)\n"
        "2. f(a) = f(a). (Reflexivity)\n"
    )
    assert ok
    assert error is None


@pytest.mark.parametrize(
    "text",
    [
        "1. Let P be a proposition. (Declaration)\n"
        "2. P(a). (Premise)\n",
        "1. Let X be any set, R be a strict order on X. (Declaration)\n"
        "2. R = R. (Reflexivity)\n",
    ],
)
def test_new_declaration_kinds_reject_wrong_uses(text):
    ok, error = pp.check_proof_text(text)
    assert not ok
    assert error is not None
