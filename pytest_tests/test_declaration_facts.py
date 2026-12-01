"""Declaration facts for nonempty sets, set families, and finite sets."""

import pytest

import SyLoPy.source.FormulaLogic as fl
import SyLoPy.source.ProofParser as pp


@pytest.mark.parametrize(
    ("text", "representations"),
    [
        (
            "1. Let A be a nonempty set. (Declaration)\n",
            ["(∃u. In(u, A))"],
        ),
        (
            "1. Let A, B be nonempty sets. (Declaration)\n",
            ["(∃u. In(u, A))", "(∃u. In(u, B))"],
        ),
        (
            "1. Let A, B be finite sets. (Declaration)\n",
            ["Finite(A)", "Finite(B)"],
        ),
        (
            "1. Let A and B be finite sets. (Declaration)\n",
            ["Finite(A)", "Finite(B)"],
        ),
        (
            "1. Let A, B be infinite sets. (Declaration)\n",
            ["Infinite(A)", "Infinite(B)"],
        ),
        (
            "1. Let A, B be finite sets of cardinality 3. (Declaration)\n",
            ["Finite(A)", "Cardinality(A, 3)", "Finite(B)", "Cardinality(B, 3)"],
        ),
    ],
)
def test_declaration_facts(text, representations):
    entries, _ = pp.parse_proof_text(text)
    claims = entries[0][1]
    claim_list = claims if isinstance(claims, list) else [claims]
    actual = [repr(claim) for claim in claim_list]
    assert actual == representations


def test_family_of_subsets_states_member_subset_fact():
    entries, _ = pp.parse_proof_text(
        "1. Let A be any set, F be a family of subsets of A. (Declaration)\n"
    )
    claim = entries[0][1]
    assert isinstance(claim, fl.ForAll)
    text = repr(claim)
    assert "In(S, F)" in text
    assert "In(" in text
    assert "A" in text


def test_nonempty_element_can_be_obtained_by_existence_from_declaration():
    ok, error = pp.check_proof_text(
        "1. Let A be a nonempty set. (Declaration)\n"
        "2. exists u, In(u, A). (Reiteration from 1)\n"
    )
    assert ok
    assert error is None


def test_family_member_can_be_reiterated_as_a_subset_claim():
    ok, error = pp.check_proof_text(
        "1. Let A be any set, F be a family of subsets of A. (Declaration)\n"
        "2. forall S, (In(S, F) -> (forall u, (In(u, S) -> In(u, A)))). "
        "(Reiteration from 1)\n"
    )
    assert ok
    assert error is None


def test_several_clauses_state_every_fact():
    entries, _ = pp.parse_proof_text(
        "1. Let A, B be sets, C be a nonempty set. (Declaration)\n"
    )
    claim = entries[0][1]
    assert isinstance(claim, fl.Exists)
    assert "C" in repr(claim)


@pytest.mark.parametrize(
    ("text", "missing"),
    [
        (
            "1. Let A be a nonempty set. (Declaration)\n"
            "2. exists u, In(u, B). (Reiteration from 1)\n",
            "B",
        ),
        (
            "1. Let A be a set. (Declaration)\n"
            "2. exists u, In(u, A). (Reiteration from 1)\n",
            "A",
        ),
        (
            "1. Let A be a finite set, B be a set. (Declaration)\n"
            "2. Finite(B). (Reiteration from 1)\n",
            "B",
        ),
    ],
)
def test_declaration_fact_refusals_are_not_parse_errors(text, missing):
    ok, error = pp.check_proof_text(text)
    assert not ok
    assert error is not None
