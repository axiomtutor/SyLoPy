"""The set theory modules are layered.

``ZFC.py`` is the axioms, in the language of ``In`` and ``=`` alone.
``NaiveSetTheory.py`` builds on it: sets by their defining properties, set
operations, definitions, finiteness. ``SetTheory.py`` is the combination that
other theories extend, and defines nothing of its own.

These tests keep the layers apart. The ones about ZFC's vocabulary and imports
are the guard for the rule that ZFC holds nothing but the axioms: a symbol or a
piece of syntax that belongs to the naive layer must not drift down into it.
"""

import ast
import importlib
from pathlib import Path

import pytest

from .support import fl, pl, pp, st, tl

zfc = importlib.import_module("SyLoPy.source.ZFC")
naive = importlib.import_module("SyLoPy.source.NaiveSetTheory")

SOURCE = Path(__file__).resolve().parents[1] / "source"

ZFC_RULE_NAMES = {
    "Separation", "Replacement",
    "PairingAxiom", "UnionAxiom", "PowerSetAxiom", "InfinityAxiom",
    "ExtensionalityAxiom", "FoundationAxiom", "ChoiceAxiom",
}


def _imported_modules(path: Path):
    tree = ast.parse(path.read_text())
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add(node.module or "")
    return modules


# --------------------------------------------------------------------
# ZFC holds the axioms and nothing else
# --------------------------------------------------------------------

def test_zfc_imports_only_the_logic_backend():
    allowed = {
        "__future__",
        "typing",
        "SyLoPy.source.FormulaLogic",
        "SyLoPy.source.ProofLogic",
        "SyLoPy.source.TermLogic",
        "SyLoPy.source.ProofElaboration",
    }
    assert _imported_modules(SOURCE / "ZFC.py") <= allowed


def test_zfc_declares_only_membership():
    declarations = zfc.ZFC_ENVIRONMENT.declarations
    assert [(d.name, d.kind, d.arity) for d in declarations] == [
        ("In", pl.DeclarationKind.PREDICATE, 2)
    ]


def test_zfc_adds_no_surface_syntax_and_no_notation():
    environment = zfc.ZFC_ENVIRONMENT
    assert environment.formula_parsers == []
    assert environment.line_elaborators == []
    assert environment.term_parsers == []
    assert environment.nested_formula_parsers == []
    assert environment.phrase_parsers == []
    assert environment.phrase_spans == []
    assert environment.declaration_recipes == []
    assert environment.citable_titles == []
    assert environment.notation_table == {}


def test_zfc_registers_exactly_the_axiom_rules_and_cites_them_by_name():
    environment = zfc.ZFC_ENVIRONMENT
    assert {rule.name for rule in environment.rules} == ZFC_RULE_NAMES
    # Every axiom is cited by name, so `(Axiom)` lists none and is closed.
    assert environment.axioms == []
    assert environment.axioms_closed is True


def test_a_proof_can_be_checked_in_zfc_alone():
    text = (
        "1. Let a be any set. (Declaration)\n"
        "2. Let b be any set. (Declaration)\n"
        "3. exists Y, forall u, (In(u, Y) iff (u = a or u = b)). (Axiom of pairing)\n"
    )
    entries, _ = pp.parse_proof_text(text, zfc.ZFC_ENVIRONMENT)
    ok, err = pl.Proof(entries).check_detailed()
    assert ok, err


def _parse(text, environment):
    return pp._ElaborationContext(environment).parse_core_formula(text)


def test_naive_phrases_are_not_part_of_zfc():
    # "x is in A" is the naive layer's way of writing In(x, A).
    assert _parse("In(x, A)", zfc.ZFC_ENVIRONMENT) is not None
    with pytest.raises(ValueError, match="Unrecognized formula syntax"):
        _parse("x is in A", zfc.ZFC_ENVIRONMENT)


# --------------------------------------------------------------------
# ZFC's axioms are sentences in In and = alone
# --------------------------------------------------------------------

IN_AND_EQUALS = {("predicate", "In", 2), ("equality",)}


def _vocabulary(node) -> set:
    """The non-logical symbols a formula or term uses: predicates and function
    symbols with their arity, constants, and equality.

    It raises on a node it does not know, so a new kind of formula or term
    cannot pass this guard without being looked at.
    """
    if isinstance(node, fl.AtomicFormula):
        found, children = {("predicate", node.predicate, len(node.args))}, node.args
    elif isinstance(node, fl.Equals):
        found, children = {("equality",)}, [node.left, node.right]
    elif isinstance(node, fl.And):
        found, children = set(), node.conjuncts
    elif isinstance(node, fl.Or):
        found, children = set(), node.disjuncts
    elif isinstance(node, fl.Not):
        found, children = set(), [node.sub]
    elif isinstance(node, fl.Implies):
        found, children = set(), [node.antecedent, node.consequent]
    elif isinstance(node, fl.Iff):
        found, children = set(), [node.left, node.right]
    elif isinstance(node, (fl.ForAll, fl.Exists)):
        found, children = set(), [node.body]
    elif isinstance(node, tl.VariableTerm):
        found, children = set(), []
    elif isinstance(node, tl.ConstantTerm):
        found, children = {("constant", node.name)}, []
    elif isinstance(node, tl.FunctionTerm):
        found, children = {("function", node.symbol, len(node.args))}, node.args
    else:
        raise AssertionError(f"unrecognized node {type(node).__name__}")
    for child in children:
        found |= _vocabulary(child)
    return found


def _axiom_sentences() -> dict:
    """Every fixed axiom sentence ZFC states, by the name of the rule that cites
    it. (Separation and Replacement are schemas: what they mention is whatever
    the formula they are given mentions.)"""
    sentences = {
        "PairingAxiom": [zfc.PAIRING_AXIOM],
        "UnionAxiom": [zfc.UNION_AXIOM],
        "PowerSetAxiom": [zfc.POWER_SET_AXIOM],
    }
    for rule in zfc.ZFC_ENVIRONMENT.rules:
        variants = getattr(rule, "axiom_variants", ())
        if variants:
            sentences[rule.name] = list(variants)
    return sentences


AXIOM_SENTENCES = [
    pytest.param(formula, id=f"{rule}[{index}]")
    for rule, formulas in _axiom_sentences().items()
    for index, formula in enumerate(formulas)
]


def test_the_vocabulary_guard_sees_every_axiom_rule():
    # An axiom rule added to ZFC without its sentence here would escape the
    # guard below.
    axiom_rules = {rule.name for rule in zfc.ZFC_ENVIRONMENT.rules if rule.name.endswith("Axiom")}
    assert set(_axiom_sentences()) == axiom_rules


@pytest.mark.parametrize("formula", AXIOM_SENTENCES)
def test_zfc_axioms_use_only_membership_and_equality(formula):
    # No constant such as EmptySet, no function symbol, no other predicate.
    assert _vocabulary(formula) <= IN_AND_EQUALS


@pytest.mark.parametrize("formula", AXIOM_SENTENCES)
def test_zfc_axioms_are_sentences(formula):
    # A free variable would be a parameter the axiom does not bind: a name
    # standing for something, like the constant it replaced.
    assert fl.free_variables(formula) == set()


def test_zfc_axioms_together_use_both_membership_and_equality():
    # Without this, a walker that found nothing would pass the test above.
    used = set()
    for param in AXIOM_SENTENCES:
        used |= _vocabulary(param.values[0])
    assert used == IN_AND_EQUALS


def test_the_vocabulary_walker_refuses_what_it_does_not_know():
    class Mystery(fl.Formula):
        pass

    with pytest.raises(AssertionError, match="unrecognized node Mystery"):
        _vocabulary(fl.Not(Mystery()))


# --------------------------------------------------------------------
# The naive layer builds on ZFC and adds no axiom
# --------------------------------------------------------------------

def test_the_combined_environment_contains_zfc_itself():
    combined = naive.NAIVE_SET_THEORY_ENVIRONMENT
    for rule in zfc.ZFC_ENVIRONMENT.rules:
        assert any(rule is registered for registered in combined.rules), rule.name
    assert [d.name for d in combined.declarations].count("In") == 1
    assert combined.axioms == []
    assert combined.axioms_closed is True


def test_the_naive_layer_adds_no_axiom():
    additions = naive._NAIVE_ADDITIONS
    assert additions.axioms == []
    zfc_rules = zfc.ZFC_ENVIRONMENT.rules
    naive_rules = [r for r in naive.NAIVE_SET_THEORY_ENVIRONMENT.rules
                   if not any(r is z for z in zfc_rules)]
    assert naive_rules, "the naive layer registers rules of its own"
    assert not [r.name for r in naive_rules if "axiom" in (getattr(r, "citation", None) or "").lower()
                or r.name.endswith("Axiom")]


def test_naive_phrases_are_part_of_the_combined_environment():
    combined = naive.NAIVE_SET_THEORY_ENVIRONMENT
    assert pl._ast_eq(_parse("x is in A", combined), _parse("In(x, A)", zfc.ZFC_ENVIRONMENT))


# --------------------------------------------------------------------
# SetTheory is the combination, and only that
# --------------------------------------------------------------------

def test_set_theory_is_the_naive_environment_under_its_old_name():
    assert st.SET_THEORY_ENVIRONMENT is naive.NAIVE_SET_THEORY_ENVIRONMENT
    assert st.SET_THEORY_ENVIRONMENT.name == "set theory"
    assert st.SET_DECLARATIONS is st.SET_THEORY_ENVIRONMENT.declarations


def test_names_keep_their_meaning_through_set_theory():
    assert st.PairingAxiomRule is zfc.PairingAxiomRule
    assert st.membership_formula is zfc.membership_formula
    assert st.SetPropertyRule is naive.SetPropertyRule
    assert st.UNION_DEFINITION is naive.UNION_DEFINITION


def test_set_theory_defines_nothing_of_its_own():
    tree = ast.parse((SOURCE / "SetTheory.py").read_text())
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            pytest.fail(f"SetTheory.py defines {node.name}; it should only re-export")
    assigned = {t.id for node in tree.body if isinstance(node, ast.Assign)
                for t in node.targets if isinstance(t, ast.Name)}
    assert assigned == {"SET_THEORY_ENVIRONMENT", "SET_DECLARATIONS"}
