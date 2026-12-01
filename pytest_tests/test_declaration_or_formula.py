"""Regression coverage for deciding plain `are` clauses by formula parsing."""

import pytest

import SyLoPy.source.FormulaLogic as fl
import SyLoPy.source.ProofParser as pp
import SyLoPy.source.SetTheory as st


@pytest.mark.parametrize(
    ("phrase", "negated"),
    [
        ("equal", False),
        ("not equal", True),
        ("different", True),
        ("distinct", True),
    ],
)
def test_are_equality_phrases_parse_as_their_symbolic_twin(phrase, negated):
    surface = f"1. Let A, B be sets. (Declaration)\n2. A and B are {phrase}. (Premise)\n"
    symbolic = (
        "1. Let A, B be sets. (Declaration)\n"
        + ("2. not (A = B). (Premise)\n" if negated else "2. A = B. (Premise)\n")
    )

    entries, _ = pp.parse_proof_text(surface)
    twin, _ = pp.parse_proof_text(symbolic)
    assert repr(entries[1][1]) == repr(twin[1][1])
    assert pp.check_proof_text(surface)[0]


def test_undeclared_equality_names_are_refused_by_the_kernel():
    ok, error = pp.check_proof_text("1. A and B are equal. (Premise)\n")
    assert not ok
    assert error is not None
    assert "A" in str(error)
    assert "has not been declared" in str(error)


def test_compound_let_can_declare_names_then_state_equality():
    entries, _ = pp.parse_proof_text(
        "1. Let A and B be sets, and A and B are equal. (Declaration)\n"
    )
    assert isinstance(entries[0][1], fl.Equals)
    assert [item.name for item in entries[0][2][1]] == ["A", "B"]


def test_disjointness_stays_an_active_theory_formula():
    text = "1. Let A, B be sets. (Declaration)\n2. A and B are disjoint. (Premise)\n"
    entries, _ = pp.parse_proof_text(text)
    assert isinstance(entries[1][1], fl.ForAll)
    assert pp.check_proof_text(text, environment=st.SET_THEORY_ENVIRONMENT)[0]


def test_unknown_are_descriptor_remains_a_declaration():
    entries, _ = pp.parse_proof_text(
        "1. Let A and B be integers. (Declaration)\n"
    )
    payload = entries[0][2]
    assert payload[0] in ("declare", "premise")
    assert [item.name for item in payload[1]] == ["A", "B"]
