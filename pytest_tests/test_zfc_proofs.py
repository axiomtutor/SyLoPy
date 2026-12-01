"""ZFC works on its own: real theorems, from the axioms, in the language of ``In`` and ``=``.

``tests/testZFC/zfc_theorems.txt`` proves nine theorems of ZFC, which between them cite all
nine of its axioms. This module checks them in the environment that its ``Use ZFC.`` line
gives (``Theories.theory_environment(["ZFC"])``) and nothing else: the common logic backend,
the nine axiom rules, the one predicate ``In``, and a closed list of axioms. A proof that
leaned on the naive layer (``Set property``, ``EmptySet``, ``Union``, "is a subset of") is
refused here, though the environment of a file with no ``Use`` line accepts it.

What is checked:

* each theorem is accepted, derives the conclusion it states, and becomes a rule that a
  later proof can cite, with exactly the premises its proof was given;
* that acceptance is not vacuous: break a line a proof relies on (the axiom it cites, the
  statement of that axiom, a witness, a cited line) and the checker refuses the proof, at
  the line that was broken;
* each axiom is needed: take any one of the nine rules out of ZFC and some theorem is no
  longer accepted;
* the wording and symbols of the naive layer are refused in ZFC alone, and accepted, in
  the same text, in the combined environment.
"""

import importlib
from pathlib import Path
from typing import NamedTuple

import pytest

from .support import mp, pp

elaboration = importlib.import_module("SyLoPy.source.ProofElaboration")
theories = importlib.import_module("SyLoPy.source.Theories")
zfc = importlib.import_module("SyLoPy.source.ZFC")

ZFC = theories.theory_environment(["ZFC"])  # what `Use ZFC.` gives: the base logic and ZFC
COMBINED = pp.default_theory_environment()  # what a file with no `Use` line gets

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "testZFC" / "zfc_theorems.txt"
TEXT = FIXTURE.read_text()
CASES = mp.parse_multi_proof_file(TEXT, warn_unparseable_description=False, environment=ZFC)
NUMBERS = [case.number for case in CASES]
PROOF_TEXT = {case.number: "\n".join(case.raw_lines) for case in CASES}


def run(text, environment=ZFC, **keywords):
    """The runner's own path, quietly: parse in `environment`, check, promote."""
    return mp.run_multi_proof_file(
        text,
        environment=environment,
        warn_on_unpromoted=False,
        warn_unparseable_description=False,
        warn_duplicate_number=False,
        **keywords,
    )


def verdict(text, environment):
    """`(accepted, message)` for one proof. A refusal while parsing is a refusal like any other."""
    try:
        ok, error = pp.check_proof_text(text, environment=environment)
    except pp.ElaborationError as exc:
        return False, str(exc)
    return ok, (str(error) if error else None)


# --------------------------------------------------------------------
# The theorems
# --------------------------------------------------------------------


@pytest.fixture(scope="module")
def checked():
    """The results of checking the whole file in ZFC alone, and the theorems it promoted."""
    promoted = []
    return run(TEXT, exported=promoted), promoted


def test_the_file_holds_the_nine_theorems():
    assert NUMBERS == [str(number) for number in range(1, 10)]
    for case in CASES:
        assert case.parse_error is None, case.parse_error
        assert case.expected_valid, f"proof {case.number} is meant to be refused, not accepted"
        assert case.title, f"proof {case.number} has no title, so no proof can cite it"
        assert case.stated_conclusion is not None, (
            f"proof {case.number} states no conclusion that parses, "
            "so nothing checks that the proof reaches one"
        )


@pytest.mark.parametrize("number", NUMBERS)
def test_each_theorem_is_accepted_in_zfc_alone(number, checked):
    """Accepted means: every line is justified by the logic or an axiom of ZFC, and the
    conclusion the proof states is a line it derived."""
    results, _ = checked
    (result,) = [r for r in results if r[0] == number]
    _, _, ok, message, rule_crashed = result
    assert ok, message
    assert not rule_crashed


def test_a_theorem_must_derive_the_conclusion_it_states():
    """Every line of a proof can be justified and the proof still not prove what it says it
    proves. Here the first theorem states a conclusion its proof does not reach."""
    stated = "### then exists E, forall x, not In(x, E)."
    assert TEXT.count(stated) == 1
    results = run(TEXT.replace(stated, "### then exists E, forall x, In(x, E)."))
    (first,) = [r for r in results if r[0] == "1"]
    assert not first[2]
    assert "never derived its stated conclusion" in first[3]
    assert all(r[2] for r in results if r[0] != "1")


# The theorems proved from nothing but the axioms take no premises when cited. These two
# are proved from their `(Premise)` lines, and are cited with them.
PREMISES = {"2": 2, "9": 1}


def test_each_theorem_becomes_a_rule_with_the_premises_it_was_proved_from(checked):
    """A theorem that came out of a proof with a spurious premise (a witness that the proof
    named, say) could never be cited in a later proof."""
    _, theorems = checked
    assert [theorem.name for theorem in theorems] == [case.title for case in CASES]
    for case, theorem in zip(CASES, theorems):
        given = [str(premise) for premise in theorem.premises]
        assert len(given) == PREMISES.get(case.number, 0), (
            f"{theorem.name!r} would have to be cited with these premises: {given}"
        )


LATER_PROOFS = """
# 10: A theorem without premises, cited by its title
## Proof that
### the theorem that there is a set with no members can be cited by its title,
### then exists E, forall x, not In(x, E).

1. exists E, forall x, not In(x, E). (There is a set with no members)

# 11: A theorem with premises, cited with them
## Proof that
### two sets with no members are equal, by the theorem that says so,
### then P = Q.

1. Let P, Q be any sets. (Declaration)
2. forall x, not In(x, P). (Premise)
3. forall x, not In(x, Q). (Premise)
4. P = Q. (Two sets with no members are equal from 2, 3)

# 12: A theorem cited without one of its premises
## Invalid: the second premise of the theorem is not cited

1. Let P, Q be any sets. (Declaration)
2. forall x, not In(x, P). (Premise)
3. forall x, not In(x, Q). (Premise)
4. P = Q. (Two sets with no members are equal from 2)
"""


def test_a_later_proof_cites_a_theorem_in_zfc_alone():
    """Theorems become rules, here with ZFC as the whole theory: a proof after them cites
    one by its title, with the lines that are its premises; without them it is refused."""
    results = run(TEXT + LATER_PROOFS)[len(CASES):]
    assert [(number, ok) for number, _, ok, _, _ in results] == [("10", True), ("11", True), ("12", False)]
    assert "requires exactly 2 candidate premise(s)" in results[-1][3]


# --------------------------------------------------------------------
# Breaking what a proof relies on
# --------------------------------------------------------------------


class Mutation(NamedTuple):
    proof: str          # the theorem whose proof is broken
    broken: str         # what is broken
    old: str            # the text in the proof that is changed (it occurs once)
    new: str            # what takes its place
    refused_at: str     # the line at which the checker must refuse the broken proof


# Each row breaks one thing. A deleted line is matched without its indentation.
MUTATIONS = [
    # 1: There is a set with no members
    Mutation('1', 'Separation is cited as pairing',
             old='(Separation)',
             new='(Axiom of pairing)',
             refused_at='2'),
    Mutation('1', 'Separation separates by a property every set has',
             old='not u = u)). (Separation)',
             new='u = u)). (Separation)',
             refused_at='4'),
    Mutation('1', 'the witness is not declared',
             old='3. Let N be an object. (Declare)\n',
             new='',
             refused_at='4.1'),
    Mutation('1', 'the set A is not declared',
             old='1. Let A be any set. (Declaration)\n',
             new='',
             refused_at='2'),
    Mutation('1', 'reflexivity is dropped',
             old='4.2.2.5. c = c. (Reflexivity)\n',
             new='',
             refused_at='4.2.2.6'),
    Mutation('1', 'modus ponens is cited as conjunction elimination',
             old='4.2.2.3. In(c, A) and not c = c. (Modus Ponens from 4.2.2.1, 4.2.2.2)',
             new='4.2.2.3. In(c, A) and not c = c. (Conjunction Elimination from 4.2.2.1, 4.2.2.2)',
             refused_at='4.2.2.3'),
    Mutation('1', 'the set found is said to have every set as a member',
             old='4.3. exists E, forall x, not In(x, E).',
             new='4.3. exists E, forall x, In(x, E).',
             refused_at='4.3'),
    Mutation('1', 'the elimination concludes what its subproof did not derive',
             old='4. exists E, forall x, not In(x, E). (Existential Elimination from 2, subproof below)',
             new='4. exists E, forall x, In(x, E). (Existential Elimination from 2, subproof below)',
             refused_at='4'),
    # 2: Two sets with no members are equal
    Mutation('2', 'the second set is not known to be empty',
             old='3. forall x, not In(x, F). (Premise)',
             new='3. forall x, not In(x, E). (Premise)',
             refused_at='5.2.2'),
    Mutation('2', 'extensionality is cited as foundation',
             old='(Axiom of extensionality)',
             new='(Axiom of foundation)',
             refused_at='4'),
    Mutation('2', 'extensionality is stated with its implication reversed',
             old='4. forall x, forall y, ((forall z, (In(z, x) iff In(z, y))) -> x = y).',
             new='4. forall x, forall y, (x = y -> (forall z, (In(z, x) iff In(z, y)))). ',
             refused_at='4'),
    Mutation('2', 'the equivalence is built from one direction only',
             old='5.3. In(w, E) iff In(w, F). (Biconditional Introduction from 5.1, 5.2)',
             new='5.3. In(w, E) iff In(w, F). (Biconditional Introduction from 5.1, 5.1)',
             refused_at='5.3'),
    Mutation('2', 'extensionality is instantiated from the line that is not the axiom',
             old='6. forall y, ((forall z, (In(z, E) iff In(z, y))) -> E = y). (Universal Instantiation from 4)',
             new='6. forall y, ((forall z, (In(z, E) iff In(z, y))) -> E = y). (Universal Instantiation from 5)',
             refused_at='6'),
    Mutation('2', 'the conclusion is drawn from the equivalence twice, not from the instance of extensionality',
             old='8. E = F. (Modus Ponens from 5, 7)',
             new='8. E = F. (Modus Ponens from 5, 5)',
             refused_at='8'),
    # 3: There is no set of all sets
    Mutation('3', 'Separation separates by the property that makes the set trivial',
             old='not In(u, u))). (Separation)',
             new='In(u, u))). (Separation)',
             refused_at='1.3.4'),
    Mutation('3', 'the member is taken from the wrong line',
             old='1.3.4.3. In(M, W). (Universal Instantiation from 1.3.1)',
             new='1.3.4.3. In(M, W). (Universal Instantiation from 1.3.4.1)',
             refused_at='1.3.4.3'),
    Mutation('3', 'the contradiction cites a line twice',
             old='1.3.4.7. In(M, W) and not In(M, M). (Conjunction Introduction from 1.3.4.3, 1.3.4.6)',
             new='1.3.4.7. In(M, W) and not In(M, M). (Conjunction Introduction from 1.3.4.3, 1.3.4.3)',
             refused_at='1.3.4.7'),
    Mutation('3', 'the universal set is not declared',
             old='1.2. Let W be an object. (Declare)\n',
             new='',
             refused_at='1.3.1'),
    Mutation('3', 'the Russell set is not declared',
             old='1.3.3. Let M be an object. (Declare)\n',
             new='',
             refused_at='1.3.4.1'),
    Mutation('3', 'the contradiction is claimed by reiteration',
             old='1.3.4.9. not (exists V, forall x, In(x, V)). (Explosion from 1.3.4.8, 1.3.4.6)',
             new='1.3.4.9. not (exists V, forall x, In(x, V)). (Reiteration from 1.3.4.8)',
             refused_at='1.3.4.9'),
    # 4: No set is a member of itself
    Mutation('4', 'foundation is stated with its disjointness clause weakened',
             old='not (exists z, (In(z, y) and In(z, x))))). (Axiom of foundation)',
             new='not (exists z, (In(z, y) and In(z, y))))). (Axiom of foundation)',
             refused_at='1'),
    Mutation('4', 'pairing is cited as power set',
             old='(Axiom of pairing)',
             new='(Axiom of power set)',
             refused_at='2'),
    Mutation('4', 'the member of the pair is not shown to be the set itself',
             old='3.1.5.11.8. In(s, m). (Substitution from 3.1.5.11.7, 3.1.1)',
             new='3.1.5.11.8. In(s, m). (Substitution from 3.1.5.11.6, 3.1.1)',
             refused_at='3.1.5.11.8'),
    Mutation('4', 'foundation is applied to a set that is not shown to have a member',
             old='3.1.5.8. exists y, In(y, S). (Existential Introduction from 3.1.5.6)',
             new='3.1.5.8. exists y, In(y, S). (Existential Introduction from 3.1.5.2)',
             refused_at='3.1.5.8'),
    Mutation('4', 'the witness of the pair is not declared',
             old='3.1.4. Let S be an object. (Declare)\n',
             new='',
             refused_at='3.1.5.1'),
    # 5: Every set is a member of some set
    Mutation('5', 'the power set axiom is cited as pairing',
             old='(Axiom of power set)',
             new='(Axiom of pairing)',
             refused_at='1'),
    Mutation('5', 'the power set axiom is stated with its subset condition reversed',
             old='(forall v, (In(v, u) -> In(v, X)))). (Axiom of power set)',
             new='(forall v, (In(v, X) -> In(v, u)))). (Axiom of power set)',
             refused_at='1'),
    Mutation('5', 'the power set axiom is stated for a condition that holds of every set',
             old='(In(u, Y) iff (forall v, (In(v, u) -> In(v, X)))). (Axiom of power set)',
             new='(In(u, Y) iff (forall v, (In(v, u) -> In(v, u)))). (Axiom of power set)',
             refused_at='1'),
    Mutation('5', 'the witness of the power set is not declared',
             old='2.2. Let Q be an object. (Declare)\n',
             new='',
             refused_at='2.3.1'),
    Mutation('5', 'modus ponens is not given the proof of the subset condition',
             old='2.3.5. In(a, Q). (Modus Ponens from 2.3.3, 2.3.4)',
             new='2.3.5. In(a, Q). (Modus Ponens from 2.3.2, 2.3.4)',
             refused_at='2.3.5'),
    Mutation('5', 'the set found has the given set as a member the wrong way round',
             old='2.3.6. exists P, In(a, P). (Existential Introduction from 2.3.5)',
             new='2.3.6. exists P, In(P, a). (Existential Introduction from 2.3.5)',
             refused_at='2.3.6'),
    # 6: Some set has a member that has a member
    Mutation('6', 'the infinity axiom is cited as union',
             old='(Axiom of infinity)',
             new='(Axiom of union)',
             refused_at='1'),
    Mutation('6', 'the infinity axiom is stated without its empty member',
             old='1. exists X, ((exists e, (In(e, X) and forall z, not In(z, e))) and',
             new='1. exists X, ((exists e, In(e, X)) and',
             refused_at='1'),
    Mutation('6', 'the infinity axiom is stated with a successor that is the intersection',
             old='(forall u, (In(u, S) iff (In(u, y) or u = y))) and In(S, X)))). (Axiom of infinity)',
             new='(forall u, (In(u, S) iff (In(u, y) and u = y))) and In(S, X)))). (Axiom of infinity)',
             refused_at='1'),
    Mutation('6', 'the witness of infinity is not declared',
             old='2. Let I be an object. (Declare)\n',
             new='',
             refused_at='3.1'),
    Mutation('6', 'the member of the successor is derived from a line that does not give it',
             old='3.5.6.9. exists w, In(w, T). (Existential Introduction from 3.5.6.8)',
             new='3.5.6.9. exists w, In(w, T). (Existential Introduction from 3.5.6.5)',
             refused_at='3.5.6.9'),
    Mutation('6', 'the empty member is instantiated from the wrong line',
             old='3.5.3. In(e, I) -> exists S, ((forall u, (In(u, S) iff (In(u, e) or u = e))) and In(S, I)). (Universal Instantiation from 3.3)',
             new='3.5.3. In(e, I) -> exists S, ((forall u, (In(u, S) iff (In(u, e) or u = e))) and In(S, I)). (Universal Instantiation from 3.2)',
             refused_at='3.5.3'),
    # 7: The image of a set under the identity is the set
    Mutation('7', 'replacement is cited as separation',
             old='(Replacement)',
             new='(Separation)',
             refused_at='2'),
    Mutation('7', 'replacement is stated without the uniqueness clause of its functional condition',
             old='2. (forall x, (In(x, a) -> exists y, (y = x and forall z, (z = x -> z = y)))) -> exists C',
             new='2. (forall x, (In(x, a) -> exists y, y = x)) -> exists C',
             refused_at='2'),
    Mutation('7', 'replacement is stated with an image that is not the image of the set',
             old='exists C, forall y, (In(y, C) iff exists x, (In(x, a) and y = x)). (Replacement)',
             new='exists C, forall y, (In(y, C) iff exists x, (In(x, a) or y = x)). (Replacement)',
             refused_at='2'),
    Mutation('7', 'the reflexivity step is dropped',
             old='3.1.2. p = p. (Reflexivity)\n',
             new='',
             refused_at='3.1.4'),
    Mutation('7', 'modus ponens is given the functional condition twice',
             old='4. exists C, forall y, (In(y, C) iff exists x, (In(x, a) and y = x)). (Modus Ponens from 3, 2)',
             new='4. exists C, forall y, (In(y, C) iff exists x, (In(x, a) and y = x)). (Modus Ponens from 3, 3)',
             refused_at='4'),
    Mutation('7', 'the witness of the image is not declared',
             old='5. Let C0 be an object. (Declare)\n',
             new='',
             refused_at='6.1'),
    Mutation('7', 'an equation is substituted into a line that does not contain it',
             old='6.2.1.6.4. In(w, a). (Substitution from 6.2.1.6.3, 6.2.1.6.2)',
             new='6.2.1.6.4. In(w, a). (Substitution from 6.2.1.6.3, 6.2.1.6.3)',
             refused_at='6.2.1.6.4'),
    # 8: Any two sets have a union
    Mutation('8', 'the union axiom is cited as pairing',
             old='2. forall X, exists Y, forall u, (In(u, Y) iff (exists v, (In(v, X) and In(u, v)))). (Axiom of union)',
             new='2. forall X, exists Y, forall u, (In(u, Y) iff (exists v, (In(v, X) and In(u, v)))). (Axiom of pairing)',
             refused_at='2'),
    Mutation('8', 'the pairing axiom is cited as union',
             old='(In(u, Y) iff (u = a or u = b)). (Axiom of pairing)',
             new='(In(u, Y) iff (u = a or u = b)). (Axiom of union)',
             refused_at='1'),
    Mutation('8', 'the union axiom is stated with its membership reversed',
             old='(exists v, (In(v, X) and In(u, v)))). (Axiom of union)',
             new='(exists v, (In(v, X) and In(v, u)))). (Axiom of union)',
             refused_at='2'),
    Mutation('8', 'the pairing axiom is stated for a pair of a and a',
             old='(In(u, Y) iff (u = a or u = b)). (Axiom of pairing)',
             new='(In(u, Y) iff (u = a or u = a)). (Axiom of pairing)',
             refused_at='1'),
    Mutation('8', 'a member of the pair is shown to be in the pair from the wrong line',
             old='3.1.4.4.12.2.2.2. In(p, P) and In(c, p). (Conjunction Introduction from 3.1.4.4.6, 3.1.4.4.12.2.2.1)',
             new='3.1.4.4.12.2.2.2. In(p, P) and In(c, p). (Conjunction Introduction from 3.1.4.4.11, 3.1.4.4.12.2.2.1)',
             refused_at='3.1.4.4.12.2.2.2'),
    Mutation('8', "q's reflexivity is dropped",
             old='3.1.4.4.7. q = q. (Reflexivity)\n',
             new='',
             refused_at='3.1.4.4.8'),
    Mutation('8', 'the witness of the union is not declared',
             old='3.1.4.3. Let W be an object. (Declare)\n',
             new='',
             refused_at='3.1.4.4.1'),
    Mutation('8', 'the witness of the pair is not declared',
             old='3.1.3. Let P be an object. (Declare)\n',
             new='',
             refused_at='3.1.4.1'),
    Mutation('8', 'the member of the union is not declared before it is eliminated',
             old='3.1.4.4.12.1.5. Let v be an object. (Declare)\n',
             new='',
             refused_at='3.1.4.4.12.1.6.1'),
    # 9: A nonempty set has a selector
    Mutation('9', 'choice is cited as pairing',
             old='(Axiom of choice)',
             new='(Axiom of pairing)',
             refused_at='6'),
    Mutation('9', 'choice is stated without its disjointness hypothesis',
             old='6. forall X, (((forall A, (In(A, X) -> exists a, In(a, A))) and (forall A, forall B, ((In(A, X) and In(B, X) and not (A = B)) -> not (exists c, (In(c, A) and In(c, B)))))) -> exists C,',
             new='6. forall X, ((forall A, (In(A, X) -> exists a, In(a, A))) -> exists C,',
             refused_at='6'),
    Mutation('9', 'choice is stated with a set that meets each member in at least one place, not exactly one',
             old='(In(a, A) and In(a, C) and forall b, ((In(b, A) and In(b, C)) -> b = a)))). (Axiom of choice)',
             new='(In(a, A) and In(a, C)))). (Axiom of choice)',
             refused_at='6'),
    Mutation('9', 'the witness of the singleton is not declared',
             old='7. Let S be an object. (Declare)\n',
             new='',
             refused_at='8.1'),
    Mutation('9', 'the two hypotheses of choice are both taken to be the first',
             old='(Conjunction Introduction from 8.8, 8.9)',
             new='(Conjunction Introduction from 8.8, 8.8)',
             refused_at='8.10'),
    Mutation('9', 'the given set is not shown to be a member of the singleton',
             old='8.7. In(T, S). (Modus Ponens from 8.4, 8.6)',
             new='8.7. In(T, S). (Modus Ponens from 8.4, 8.4)',
             refused_at='8.7'),
    Mutation('9', 'two members of the singleton are not shown to be equal',
             old='8.9.1.1.9. p = q. (Substitution from 8.9.1.1.8, 8.9.1.1.6)',
             new='8.9.1.1.9. p = q. (Substitution from 8.9.1.1.6, 8.9.1.1.6)',
             refused_at='8.9.1.1.9'),
    Mutation('9', 'the selector is not declared',
             old='8.13. Let K be an object. (Declare)\n',
             new='',
             refused_at='8.14.1'),
    Mutation('9', 'the member of the given set is not declared',
             old='8.8.1.4. Let n be an object. (Declare)\n',
             new='',
             refused_at='8.8.1.5.1'),
]


def mutation_id(mutation):
    return f"{mutation.proof}: {mutation.broken}"


@pytest.mark.parametrize("number", NUMBERS)
def test_a_proof_is_accepted_by_the_check_its_broken_versions_fail(number):
    """The control for the tests below: the same call, on the proof as written."""
    ok, message = verdict(PROOF_TEXT[number], ZFC)
    assert ok, message


@pytest.mark.parametrize("mutation", MUTATIONS, ids=mutation_id)
def test_breaking_what_a_proof_relies_on_makes_the_checker_refuse_it(mutation):
    """Not merely refused: refused as a proof that does not follow, not a text that does not
    parse, and at the line that was broken (or the first line that needs it)."""
    proof = PROOF_TEXT[mutation.proof]
    assert proof.count(mutation.old) == 1, (
        f"the text to change must occur once in proof {mutation.proof}, found {proof.count(mutation.old)}"
    )
    assert mutation.new != mutation.old
    ok, error = pp.check_proof_text(proof.replace(mutation.old, mutation.new), environment=ZFC)
    assert not ok, "the broken proof is still accepted"
    assert error.label == mutation.refused_at, str(error)


def test_every_theorem_is_broken_in_several_ways():
    for number in NUMBERS:
        broken = [mutation for mutation in MUTATIONS if mutation.proof == number]
        assert len(broken) >= 5, f"proof {number} is broken in only {len(broken)} ways"


# --------------------------------------------------------------------
# Every axiom is needed
# --------------------------------------------------------------------


def test_zfc_has_nine_axiom_rules():
    assert len(zfc.ZFC_ENVIRONMENT.rules) == 9


@pytest.mark.parametrize("rule", sorted(rule.name for rule in zfc.ZFC_ENVIRONMENT.rules))
def test_some_theorem_needs_each_axiom(rule):
    """Take one axiom out of ZFC, keeping the rest: some theorem is then refused. So each
    axiom is cited by a theorem, and no theorem is proved in a way that would work without it."""
    without = pp.environment_on_base_logic(elaboration.TheoryEnvironment(
        name=f"ZFC without {rule}",
        rules=[other for other in zfc.ZFC_ENVIRONMENT.rules if other.name != rule],
        declarations=list(zfc.ZFC_ENVIRONMENT.declarations),
        axioms_closed=True,
    ))
    refused = [number for number, _, ok, _, _ in run(TEXT, environment=without) if not ok]
    assert refused, f"every theorem is still accepted without the {rule} rule"


# --------------------------------------------------------------------
# ZFC alone refuses the naive layer
# --------------------------------------------------------------------


# A proof in the wording or the symbols of the naive layer. The combined environment accepts it;
# ZFC alone refuses it, for the reason given.
NAIVE = [
    ("the rule Set property",
     "1. Let A be any set. (Declaration)\n"
     "2. exists Y, forall u, (In(u, Y) iff (In(u, A) and not u = u)). (Separation)\n"
     "3. Let Y be such a set. (Existence from 2)\n"
     "4. In(Y, Y). (Premise)\n"
     "5. In(Y, A) and not Y = Y. (Set property, 3, 4)\n",
     "SetProperty"),
    ("the constant EmptySet",
     "1. forall x, not In(x, EmptySet). (Premise)\n",
     "constant 'EmptySet' is used but has not been declared"),
    ("the function Union",
     "1. Let A, B be any set. (Declaration)\n"
     "2. In(A, Union(A, B)). (Premise)\n",
     "function 'Union' is used but has not been declared"),
    ("the function PowerSet",
     "1. Let A be any set. (Declaration)\n"
     "2. In(A, PowerSet(A)). (Premise)\n",
     "function 'PowerSet' is used but has not been declared"),
    ("the phrase \"is in\"",
     "1. Let x be any object. (Declaration)\n"
     "2. Let A be any set. (Declaration)\n"
     "3. x is in A. (Premise)\n",
     "Unrecognized formula syntax"),
    ("the symbol ∈",
     "1. Let x be any object. (Declaration)\n"
     "2. Let A be any set. (Declaration)\n"
     "3. x ∈ A. (Premise)\n",
     "Unrecognized formula syntax"),
    ("the phrase \"is a subset of\"",
     "1. Let A, B be any set. (Declaration)\n"
     "2. A is a subset of B. (Premise)\n",
     "Unrecognized formula syntax"),
    ("the word subseteq",
     "1. Let A, B be any set. (Declaration)\n"
     "2. A subseteq B. (Premise)\n",
     "Unrecognized formula syntax"),
]


@pytest.mark.parametrize("text, reason", [(text, reason) for _, text, reason in NAIVE],
                         ids=[what for what, _, _ in NAIVE])
def test_zfc_alone_refuses_what_belongs_to_the_naive_layer(text, reason):
    accepted, message = verdict(text, COMBINED)
    assert accepted, f"the combined environment should accept this text: {message}"
    accepted, message = verdict(text, ZFC)
    assert not accepted, "ZFC alone accepted wording that belongs to the naive layer"
    assert reason in message, message


def test_an_axiom_is_cited_by_name_never_asserted():
    """ZFC lists no axiom to assert with `(Axiom)`. The list is closed, so the empty list
    does not mean that any formula is an axiom, and the refusal says which citation to use."""
    pairing = "forall a, forall b, exists Y, forall u, (In(u, Y) iff (u = a or u = b))"
    accepted, message = verdict(f"1. {pairing}. (Axiom)\n", ZFC)
    assert not accepted
    assert "cite it by name instead: (Axiom of pairing)" in message
    accepted, message = verdict(f"1. {pairing}. (Axiom of pairing)\n", ZFC)
    assert accepted, message
