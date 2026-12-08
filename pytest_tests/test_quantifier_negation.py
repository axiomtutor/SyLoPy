"""Quantifier Negation, a law of the kernel's equivalence rule:

    not (forall x, B)  <->  exists x, not B
    not (exists x, B)  <->  forall x, not B

The laws work anywhere inside a formula, in both directions, with the bound
variable keeping its name; one law applies at each position of a line, so the
duality forms take two lines.  Beside the shapes the rule accepts and refuses, the
tests check each law against a finite-model oracle (every interpretation of the
predicates over domains of up to three objects), so that the accepted steps are
equivalences and the refused ones that are not equivalences really are not.
"""
import itertools
from pathlib import Path

import pytest

from .support import mp, pp, pl, fl, v, atom, A

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "testProofs" / "quantifier_negation.txt"

x, y = v("x"), v("y")


def P(t):
    return atom("P", t)


def Q(t):
    return atom("Q", t)


def R(s, t):
    return atom("R", s, t)


Not, ForAll, Exists = fl.Not, fl.ForAll, fl.Exists
And, Or, Implies = fl.And, fl.Or, fl.Implies


def applies(old, new):
    return pl.PropositionalEquivalenceRule().applies([old], new)


# Steps the rule accepts: each is one application of a law, at one or more positions.
ACCEPTED = [
    ("not forall to exists not", Not(ForAll("x", P(x))), Exists("x", Not(P(x)))),
    ("exists not to not forall", Exists("x", Not(P(x))), Not(ForAll("x", P(x)))),
    ("not exists to forall not", Not(Exists("x", P(x))), ForAll("x", Not(P(x)))),
    ("forall not to not exists", ForAll("x", Not(P(x))), Not(Exists("x", P(x)))),
    ("a compound body", Not(ForAll("x", Implies(P(x), Q(x)))), Exists("x", Not(Implies(P(x), Q(x))))),
    ("a body without the variable", Not(ForAll("x", A)), Exists("x", Not(A))),
    ("a body with a free variable", Not(Exists("x", R(x, y))), ForAll("x", Not(R(x, y)))),
    ("a quantified body", Not(ForAll("x", Exists("y", R(x, y)))), Exists("x", Not(Exists("y", R(x, y))))),
    ("the inner quantifier, one step later",
     Exists("x", Not(Exists("y", R(x, y)))), Exists("x", ForAll("y", Not(R(x, y))))),
    ("under a quantifier", ForAll("y", Not(ForAll("x", R(x, y)))), ForAll("y", Exists("x", Not(R(x, y))))),
    ("under a conjunction", And(A, Not(Exists("x", P(x)))), And(A, ForAll("x", Not(P(x))))),
    ("under a conditional", Implies(A, Not(ForAll("x", P(x)))), Implies(A, Exists("x", Not(P(x))))),
    ("under a negation", Not(Not(ForAll("x", P(x)))), Not(Exists("x", Not(P(x))))),
    ("two positions in one line",
     Or(Not(ForAll("x", P(x))), Not(Exists("x", Q(x)))), Or(Exists("x", Not(P(x))), ForAll("x", Not(Q(x))))),
]

# Steps the rule refuses and that are not equivalences: refusing them is a matter of soundness.
REFUSED_NOT_EQUIVALENT = [
    ("negation moved in, forall kept", Not(ForAll("x", P(x))), ForAll("x", Not(P(x)))),
    ("negation moved in, exists kept", Not(Exists("x", P(x))), Exists("x", Not(P(x)))),
    ("negation dropped", Not(ForAll("x", P(x))), Exists("x", P(x))),
    ("the body changes", Not(ForAll("x", P(x))), Exists("x", Not(Q(x)))),
    ("a free variable is captured", Not(ForAll("x", R(x, y))), Exists("y", Not(R(y, y)))),
    ("a variable of the body changes", Not(ForAll("x", P(x))), Exists("x", Not(P(y)))),
    # The body is the same formula, but the quantifier binds another variable, so the x
    # of the new line is free: this is the case in which the bound-variable check is
    # what keeps the step sound, since the two bodies alone are equal.
    ("the new quantifier binds another variable", Not(ForAll("x", P(x))), Exists("y", Not(P(x)))),
    ("the old quantifier binds another variable", Exists("y", Not(P(x))), Not(ForAll("x", P(x)))),
]

# Steps the rule refuses although they are equivalences: the rule applies one law at each
# position and keeps the bound variable's name, and it does not repeat a line.
REFUSED_BUT_EQUIVALENT = [
    ("the bound variable is renamed", Not(ForAll("x", P(x))), Exists("y", Not(P(y)))),
    ("a bound variable the body never uses is renamed", Not(ForAll("x", A)), Exists("y", Not(A))),
    ("the duality form of forall needs two lines", ForAll("x", P(x)), Not(Exists("x", Not(P(x))))),
    ("the duality form of exists needs two lines", Exists("x", P(x)), Not(ForAll("x", Not(P(x))))),
    ("two laws at nested positions need two lines",
     Not(ForAll("x", Exists("y", R(x, y)))), Exists("x", ForAll("y", Not(R(x, y))))),
    ("a negated quantifier and a double negation", Not(ForAll("x", Not(P(x)))), Exists("x", P(x))),
    ("the same line again", Not(ForAll("x", P(x))), Not(ForAll("x", P(x)))),
]


@pytest.mark.parametrize("label,old,new", ACCEPTED, ids=[case[0] for case in ACCEPTED])
def test_quantifier_negation_is_accepted(label, old, new):
    assert applies(old, new)


@pytest.mark.parametrize(
    "label,old,new",
    REFUSED_NOT_EQUIVALENT + REFUSED_BUT_EQUIVALENT,
    ids=[case[0] for case in REFUSED_NOT_EQUIVALENT + REFUSED_BUT_EQUIVALENT],
)
def test_other_steps_are_refused(label, old, new):
    assert not applies(old, new)


def test_a_step_accepted_one_way_is_accepted_the_other_way_too():
    # Each law is an equivalence, so every accepted step is accepted in the other direction too.
    for label, old, new in ACCEPTED:
        assert applies(new, old), label


def test_the_duality_forms_take_double_negation_and_then_quantifier_negation():
    for first, middle, last in [
        (ForAll("x", P(x)), ForAll("x", Not(Not(P(x)))), Not(Exists("x", Not(P(x))))),
        (Exists("x", P(x)), Exists("x", Not(Not(P(x)))), Not(ForAll("x", Not(P(x))))),
    ]:
        assert applies(first, middle) and applies(middle, last)
        assert not applies(first, last)


# ---- a finite-model oracle ---------------------------------------------------------

def _predicates_in(formula, found):
    """Collect `{predicate name: arity}` from the atoms of a formula."""
    if isinstance(formula, fl.AtomicFormula):
        found[formula.predicate] = len(formula.args)
    elif isinstance(formula, fl.And):
        for part in formula.conjuncts:
            _predicates_in(part, found)
    elif isinstance(formula, fl.Or):
        for part in formula.disjuncts:
            _predicates_in(part, found)
    elif isinstance(formula, fl.Not):
        _predicates_in(formula.sub, found)
    elif isinstance(formula, fl.Implies):
        _predicates_in(formula.antecedent, found)
        _predicates_in(formula.consequent, found)
    elif isinstance(formula, (fl.ForAll, fl.Exists)):
        _predicates_in(formula.body, found)
    else:
        raise AssertionError(f"the oracle does not read {formula!r}")
    return found


def _models(old, new, largest_domain=3):
    """Every interpretation of the predicates of two formulas over the domains `range(0)`
    to `range(largest_domain)`, with every assignment to their free variables: yields
    `(schema, domain)` for `fl.evaluate_formula`."""
    predicates = _predicates_in(new, _predicates_in(old, {}))
    free = sorted(fl.free_variables(old) | fl.free_variables(new))
    names = sorted(predicates)
    for size in range(largest_domain + 1):
        domain = list(range(size))
        extensions = []
        for name in names:
            tuples = list(itertools.product(domain, repeat=predicates[name]))
            extensions.append([
                frozenset(chosen)
                for count in range(len(tuples) + 1)
                for chosen in itertools.combinations(tuples, count)
            ])
        for chosen in itertools.product(*extensions):
            for values in itertools.product(domain, repeat=len(free)):
                schema = {name: (lambda *args, ext=ext: args in ext) for name, ext in zip(names, chosen)}
                schema.update(zip(free, values))
                yield schema, {"_": domain}


def _truth(formula, schema, domains):
    return fl.evaluate_formula(formula, schema, domains)


@pytest.mark.parametrize("label,old,new", ACCEPTED, ids=[case[0] for case in ACCEPTED])
def test_every_accepted_step_is_an_equivalence_in_all_small_models(label, old, new):
    checked = 0
    for schema, domains in _models(old, new):
        assert _truth(old, schema, domains) == _truth(new, schema, domains), (label, domains, sorted(schema))
        checked += 1
    assert checked > 0


@pytest.mark.parametrize(
    "label,old,new", REFUSED_NOT_EQUIVALENT, ids=[case[0] for case in REFUSED_NOT_EQUIVALENT]
)
def test_the_refused_non_equivalences_are_separated_by_a_small_model(label, old, new):
    assert any(
        _truth(old, schema, domains) != _truth(new, schema, domains)
        for schema, domains in _models(old, new)
    ), label


@pytest.mark.parametrize(
    "label,old,new", REFUSED_BUT_EQUIVALENT, ids=[case[0] for case in REFUSED_BUT_EQUIVALENT]
)
def test_the_refused_equivalences_are_equivalences_in_all_small_models(label, old, new):
    # They are refused because the rule takes one law per position, not because they are unsound.
    checked = 0
    for schema, domains in _models(old, new):
        assert _truth(old, schema, domains) == _truth(new, schema, domains), (label, domains)
        checked += 1
    assert checked > 0


# ---- names -------------------------------------------------------------------------

@pytest.mark.parametrize(
    "name",
    [
        "Quantifier Negation",
        "Quantifier Negation Rule",
        "Quantifier De Morgan",
        "Negation of Quantifiers",
        "quantifier negation",
        "Quantifier-Negation",
    ],
)
def test_quantifier_negation_names_cite_the_equivalence_rule(name):
    tag, rule, indices = pp.parse_justification(f"{name} from 3")[:3]
    assert tag == "rule"
    assert isinstance(rule, pl.PropositionalEquivalenceRule)
    assert indices == ["3"]


@pytest.mark.parametrize(
    "name",
    ["De Morgans", "Double Negation", "Distribution", "Equivalence", "Quantifier Negation"],
)
def test_every_name_of_the_equivalence_rule_cites_the_quantifier_laws(name):
    # One rule checks all its laws whichever law the justification names.
    rule = pp.parse_justification(f"{name} from 1")[1]
    assert rule.applies([Not(ForAll("x", P(x)))], Exists("x", Not(P(x))))
    assert rule.applies([Exists("x", Not(P(x)))], Not(ForAll("x", P(x))))


# ---- a proof checked end to end ---------------------------------------------------

def test_quantifier_negation_in_a_proof_checks_end_to_end():
    entries, _ = pp.parse_proof_text(
        "1. Let P be a predicate such that: not (forall x, P(x)). (Premise)\n"
        "2. exists x, not P(x). (Quantifier Negation from 1)\n"
    )
    assert pl.Proof(entries).check()[0]


def test_quantifier_negation_is_refused_in_a_proof_when_the_quantifier_is_kept():
    entries, _ = pp.parse_proof_text(
        "1. Let P be a predicate such that: not (forall x, P(x)). (Premise)\n"
        "2. forall x, not P(x). (Quantifier Negation from 1)\n"
    )
    ok, message = pl.Proof(entries).check()
    assert not ok
    assert "'PropositionalEquivalence' does not justify" in str(message)


# ---- the fixture ----------------------------------------------------------------------

# Each Invalid proof is refused by the equivalence rule, and the message says which line
# the rule would not justify; an Invalid fixture passes for any refusal, so the reason is pinned here.
REFUSED_LINES = {
    "11": "(∀x. ¬P(x))",
    "12": "(∃x. ¬P(x))",
    "13": "(∃y. ¬P(y))",
    "14": "(∃y. ¬R(y, y))",
    "15": "(∃x. ¬Q(x))",
    "16": "¬(∃x. ¬P(x))",
    "17": "(∃x. P(x))",
}


def test_fixture_outcomes_and_the_reason_for_each_refusal():
    results = mp.run_multi_proof_file(FIXTURE.read_text())
    accepted = [str(number) for number in range(1, 11)]
    assert [(number, expected, ok, crashed) for number, expected, ok, _message, crashed in results] == (
        [(number, True, True, False) for number in accepted]
        + [(number, False, False, False) for number in REFUSED_LINES]
    )
    messages = {number: " ".join(str(message).split()) for number, _e, _ok, message, _c in results}
    for number, formula in REFUSED_LINES.items():
        assert messages[number] == (
            f"Line 2: 'PropositionalEquivalence' does not justify {formula} from the cited line(s) ['1']"
        ), (number, messages[number])
