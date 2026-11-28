"""ZFC: the axioms of set theory, in the language of ``In`` and ``=`` alone.

This is the axiomatic layer of set theory and nothing else.  It declares the
one non-logical symbol of the language, the binary predicate ``In``, and
registers the axioms as named, zero-premise rules.  Extensionality, Foundation
and Choice compare the cited sentence with the axiom; Pairing, Union, Power Set
and Infinity compare it with the axiom or with an instance of it; Separation and
Replacement are schemas, so each rule checks one cited instance.  A proof cites
an axiom by name -- ``(Axiom of pairing)``, ``(Separation)`` -- and goes on by
ordinary inference.

There is no surface syntax here and no defined symbol: no set-builder or
enumeration forms, no set operations, no empty set, no ``Finite``.  Those are
the naive layer, ``NaiveSetTheory.py``, which builds on this environment: a set
that layer defines by a property is a set because an axiom here says so.
``subset_formula`` is the only piece of notation, and it is an abbreviation: it
writes "u is a subset of X" as the ``In`` formula it stands for, because the
Power Set axiom needs it.

This module imports only the logic backend, and a test keeps it that way.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import SyLoPy.source.FormulaLogic as fl
import SyLoPy.source.ProofLogic as pl
import SyLoPy.source.TermLogic as tl
from SyLoPy.source.ProofElaboration import TheoryEnvironment


# TEMPORARY SEAM.  The empty set is not a symbol of this language, but
# `INFINITY_AXIOM` and `InfinityAxiomRule` still state "the empty set" with the
# constant below.  The next commit restates Infinity with `In` and `=` alone and
# moves these two names to `NaiveSetTheory.py`, where `EmptySet` is declared.
EMPTY_SET_SYMBOL = "EmptySet"

MEMBERSHIP_SYMBOL = "In"

SUBSET_BOUND_VARIABLE = "__subset_element"

EMPTY_SET = tl.ConstantTerm(EMPTY_SET_SYMBOL, EMPTY_SET_SYMBOL)


def membership_formula(element: tl.Term, set_term: tl.Term) -> fl.Formula:
    return fl.AtomicFormula(MEMBERSHIP_SYMBOL, [element, set_term])


def subset_formula(left: tl.Term, right: tl.Term, var_name: str = SUBSET_BOUND_VARIABLE) -> fl.Formula:
    # The generated element variable must not capture a variable occurring in
    # either set term, even when a caller uses the default name explicitly.
    used_names = fl.term_names(left) | fl.term_names(right)
    var_name = _fresh_generated_variable_name(used_names, var_name)
    variable = tl.VariableTerm(var_name)
    return fl.ForAll(
        var_name,
        fl.Implies(
            membership_formula(variable, left),
            membership_formula(variable, right),
        ),
    )


def _fresh_generated_variable_name(used_names: set, preferred: str, candidates=()) -> str:
    """Pick an unused generated binder name, including when candidates are exhausted."""
    for candidate in candidates:
        if candidate not in used_names:
            return candidate
    name = preferred
    suffix = 1
    while name in used_names:
        name = f"{preferred}_{suffix}"
        suffix += 1
    return name


def _membership_parts(formula: fl.Formula) -> Optional[Tuple[tl.Term, tl.Term]]:
    """`(element, set)` if `formula` is exactly `In(element, set)`; else `None`."""
    if (isinstance(formula, fl.AtomicFormula) and formula.predicate == MEMBERSHIP_SYMBOL
            and len(formula.args) == 2):
        return formula.args[0], formula.args[1]
    return None


# ---------------------------------------------------------------------------
# The axioms (Jech's presentation, "Set Theory").  Pairing through Infinity
# are plain formulas (`SET_AXIOMS`), each cited by name -- "(Axiom of pairing)",
# "(Axiom of union)", "(Axiom of power set)", "(Axiom of infinity)" -- through a
# zero-premise rule that checks the cited formula's shape against the axiom
# (the formula in full, or, for Pairing, Union and Power Set, the instance for
# particular sets of the proof), after which a proof works with it by ordinary
# inference (Universal Instantiation, Existential Elimination, ...). They are
# not cited with the generic "(Axiom)" that NumberTheory's axioms use: the owner
# retired that path on 2026-10-30, so `ZFC_ENVIRONMENT` lists no axiom
# for "(Axiom)" and says so by closing the list (`axioms_closed`), which makes an
# empty list mean "nothing may be cited that way" instead of "anything may".
# Separation and Replacement are *schemas* -- "for every property" ranges
# over formulas, which this theory has no way to quantify over -- so each is
# a zero-premise rule instead: a proof asserts one concrete instance
# outright and cites "(Separation)"/"(Replacement)" directly.
#
# Equality reasoning provides the mutual-subset direction directly
# (`SetEqualityRule`, a derived rule of `NaiveSetTheory.py`), while
# `ExtensionalityAxiomRule` provides a named citation for the standard full
# extensionality axiom in proofs that state or instantiate it explicitly.
# ---------------------------------------------------------------------------

_a = tl.VariableTerm('a')

_b = tl.VariableTerm('b')

_u = tl.VariableTerm('u')

_v = tl.VariableTerm('v')

_X = tl.VariableTerm('X')

_Y = tl.VariableTerm('Y')

_y = tl.VariableTerm('y')

_S = tl.VariableTerm('S')

PAIRING_AXIOM = fl.ForAll('a', fl.ForAll('b', fl.Exists('Y', fl.ForAll(
    'u', fl.Iff(membership_formula(_u, _Y), fl.Or(fl.Equals(_u, _a), fl.Equals(_u, _b)))
))))

"""For any a, b, there is a set Y = {a, b} containing exactly a and b.
Jech's Axiom 2. No function symbol for "the pair of a and b" is introduced
here -- that waits until a proof has actually derived the pair's existence
*and* uniqueness (the latter follows from `SetEqualityRule`) and promotes it,
the project's own standing mechanism for turning a proven fact into reusable
notation, rather than building the shortcut speculatively ahead of it.
"""

UNION_AXIOM = fl.ForAll('X', fl.Exists('Y', fl.ForAll(
    'u', fl.Iff(
        membership_formula(_u, _Y),
        fl.Exists('v', fl.And(membership_formula(_v, _X), membership_formula(_u, _v))),
    )
)))

"""For any X, there is a set Y = union(X) = {u : exists v in X, u in v}.
Jech's Axiom 4 (the empty_set_subset.txt comment's "{u in U: U in X}" is
Jech's informal shorthand for exactly this -- U ranges over members of X,
it is not a separately-declared set). Same "existential only, no function
symbol yet" stance as Pairing.
"""

POWER_SET_AXIOM = fl.ForAll('X', fl.Exists('Y', fl.ForAll(
    'u', fl.Iff(membership_formula(_u, _Y), subset_formula(_u, _X, var_name='v'))
)))

"""For any X, there is a set Y = P(X) = {u : u subset X}. Jech's Axiom 5.
Reuses `subset_formula` directly rather than re-deriving subset notation,
overriding its default (synthetic, `__subset_element`) bound-variable name
to the natural `v`. `PowerSetAxiomRule` accepts this full formula and the
intended instance form.
"""

INFINITY_AXIOM = fl.Exists('X', fl.And(
    membership_formula(EMPTY_SET, _X),
    fl.ForAll('y', fl.Implies(
        membership_formula(_y, _X),
        fl.Exists('S', fl.And(
            fl.ForAll('u', fl.Iff(
                membership_formula(_u, _S),
                fl.Or(membership_formula(_u, _y), fl.Equals(_u, _y)),
            )),
            membership_formula(_S, _X),
        )),
    )),
))

"""There is a set X containing the empty set and closed under
y |-> y union {y}. Jech's Axiom 6. "S = y union {y}" is stated directly by
its membership condition -- (forall u, (u in S <-> (u in y or u = y))) and
S in X -- rather than built from separate Pairing/Union function symbols,
for the same "no function symbols yet" reason as above: it needs nothing
beyond what is already primitive (`In`, `Equals`).
"""

SET_AXIOMS = [PAIRING_AXIOM, UNION_AXIOM, POWER_SET_AXIOM, INFINITY_AXIOM]

"""The four axioms in full, in the order of their named rules
(`PairingAxiomRule`, `UnionAxiomRule`, `PowerSetAxiomRule`,
`InfinityAxiomRule`). Each rule accepts exactly its own. This is not the
theory's list of axioms for `(Axiom)`, which is empty and closed: the axioms are
cited by name.
"""


class SeparationSchemaRule(pl.InferenceRule):
    """Jech's Axiom 3 (axiom *schema* of separation): for any set X and any
    formula B(u) -- Jech's "property P with parameter p", parameters already
    closed over by whatever B mentions freely -- there exists
    Y = {u in X : B(u)}.

    This is a schema, not a single formula: "for every property" ranges over
    formulas, and this theory cannot bind a formula with a quantifier (that
    would be second-order). So there is no single `fl.Formula` to add to
    `SET_AXIOMS` the way Pairing/Union/Power-Set are above. Instead, *each
    instance* -- each concrete choice of B -- is itself a zero-premise fact a
    proof can assert outright, exactly the way `EmptySetPropertyRule` already
    does for a different zero-premise fact: `premise_arity = 0`, nothing is
    cited, a proof writes the specific instance it needs and cites
    "(Separation)" directly.

    `phi` must have the exact shape::

        exists Y, forall u, (u in Y <-> (u in X and B(u)))

    for some term X and some formula B(u). B may be any formula about `u` and
    whatever parameters it mentions freely -- that is the schema's content --
    but the instance is only an instance of Separation, rather than an
    unbounded or self-referential comprehension, under three side conditions,
    all checked here:

      * `u` and `Y` are distinct variables;
      * X is a term outside both binders (no free `u` or `Y`). An X that
        mentioned `u` would let the "bounding" set vary with the element, so
        the instance could define `{u : B(u)}` outright;
      * `Y` is not free in B. Otherwise B can refer to the set being defined:
        with `B := u not in Y`, any X that has an element gives
        `Y = {u in X : u not in Y}`, which is contradictory and makes the
        whole theory inconsistent.

    That X is actually a set already in scope is `ProofValidator`'s job, not
    this rule's.

    Example::

        1. Let X be any set. (Declaration)
        2. exists Y, forall u, (u in Y <-> (u in X and u is not in X)).
           (Separation)

    (a deliberately trivial B -- this instance asserts the existence of a
    subset of X cut out by a condition no element can satisfy, i.e. the empty
    set; true, but not the point. The point is that B ranges over formulas.)
    """
    name = "Separation"
    premise_arity = 0

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if candidates or not isinstance(phi, fl.Exists):
            return False
        Y = tl.VariableTerm(phi.var)
        inner = phi.body
        if not isinstance(inner, fl.ForAll):
            return False
        u = tl.VariableTerm(inner.var)
        biconditional = inner.body
        if not isinstance(biconditional, fl.Iff):
            return False
        membership_in_Y, right = biconditional.left, biconditional.right
        if not (isinstance(membership_in_Y, fl.AtomicFormula) and membership_in_Y.predicate == MEMBERSHIP_SYMBOL
                and len(membership_in_Y.args) == 2
                and pl._ast_eq(membership_in_Y.args[0], u) and pl._ast_eq(membership_in_Y.args[1], Y)):
            return False
        if not (isinstance(right, fl.And) and len(right.conjuncts) == 2):
            return False
        membership_in_X, B = right.conjuncts
        if not (isinstance(membership_in_X, fl.AtomicFormula) and membership_in_X.predicate == MEMBERSHIP_SYMBOL
                and len(membership_in_X.args) == 2 and pl._ast_eq(membership_in_X.args[0], u)):
            return False
        # Side conditions that make this Separation rather than a self-referential
        # or unbounded comprehension: u and Y are distinct binders, the bounding
        # set X lies outside both binders, and the new set Y is not free in B
        # (otherwise B can say "u is not in Y" and the instance is contradictory).
        if u.name == Y.name:
            return False
        X_term = membership_in_X.args[1]
        if fl.term_free_variables(X_term) & {u.name, Y.name}:
            return False
        return Y.name not in fl.free_variables(B)

    def explain_in_context(self, candidates, phi, context):
        if candidates:
            return "Separation takes no cited premises."
        if not isinstance(phi, fl.Exists) or not isinstance(phi.body, fl.ForAll):
            return "Separation requires exists Y, forall u, (In(u, Y) iff (In(u, X) and B(u)))"
        Y = tl.VariableTerm(phi.var)
        inner = phi.body
        u = tl.VariableTerm(inner.var)
        if not isinstance(inner.body, fl.Iff):
            return "Separation requires a membership biconditional."
        membership_in_Y, right = inner.body.left, inner.body.right
        if not (isinstance(membership_in_Y, fl.AtomicFormula)
                and membership_in_Y.predicate == MEMBERSHIP_SYMBOL
                and len(membership_in_Y.args) == 2
                and pl._ast_eq(membership_in_Y.args[0], u)
                and pl._ast_eq(membership_in_Y.args[1], Y)):
            return "the left side of the Separation biconditional must be In(u, Y)"
        if not (isinstance(right, fl.And) and len(right.conjuncts) == 2):
            return "the right side of Separation must be In(u, X) and B(u)"
        membership_in_X, B = right.conjuncts
        if not (isinstance(membership_in_X, fl.AtomicFormula)
                and membership_in_X.predicate == MEMBERSHIP_SYMBOL
                and len(membership_in_X.args) == 2
                and pl._ast_eq(membership_in_X.args[0], u)):
            return "the first conjunct must be In(u, X)"
        if u.name == Y.name:
            return "u and Y must be distinct variables"
        X_term = membership_in_X.args[1]
        free_in_X = fl.term_free_variables(X_term)
        if u.name in free_in_X:
            return "the bounding set X must not mention u"
        if Y.name in free_in_X:
            return "the bounding set X must not mention Y"
        if Y.name in fl.free_variables(B):
            return "the defining property B must not mention Y"
        return "formula does not have the exact Separation instance shape"


class PairingAxiomRule(pl.InferenceRule):
    """Axiom of pairing: for any a, b, there is a set Y containing exactly a and b.
    
    This is a zero-premise rule (like `SeparationSchemaRule` and 
    `ReplacementSchemaRule`) that asserts a concrete instance outright,
    cited as "(Axiom of pairing)".
    
    `phi` can have one of two shapes:
    1. Universal form (matching the full axiom):
        forall a, forall b, exists Y, forall u, (u in Y <-> (u = a or u = b))
    
    2. Instance form (instantiated with context variables):
        exists Y, forall u, (u in Y <-> (u = a or u = b))
       where a and b are specific variables from context.
    """
    name = "PairingAxiom"
    citation = "Axiom of pairing"
    premise_arity = 0

    def __init__(self, witness_name: Optional[str] = None):
        self.witness_name = witness_name

    def same_configuration(self, other: object) -> bool:
        """The ordinary axiom-instance rule, or the rule for one particular
        direct witness line (`There is a set Y = {a, b}`): not interchangeable.
        The witness form checks the defining property of the constant it names,
        so it is registered by that name -- the elaborator registers the one it
        builds for each such line (`elaborate_pairing_witness`)."""
        return type(other) is type(self) and self.witness_name == other.witness_name

    def as_requirement(self) -> "PairingAxiomRule":
        """A theorem proved through a direct witness line asks for the Pairing
        rule, not for a rule named after that line's witness: the line's
        defining property is already one of the theorem's premises, and the
        proof that cites the theorem has its own witness, or none."""
        return PairingAxiomRule() if self.witness_name is not None else self

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if candidates:
            return False

        if self.witness_name is not None:
            return self._check_witness_form(phi)

        # Preserve the ordinary zero-premise axiom-instance behavior.
        if isinstance(phi, fl.ForAll):
            return self._check_universal_form(phi)

        if isinstance(phi, fl.Exists):
            return self._check_instance_form(phi)

        return False

    def _check_witness_form(self, phi: fl.Formula) -> bool:
        """Check the defining property produced by direct witness syntax.

        The witness has already been introduced as an ordinary constant by
        the elaborator. This rule therefore checks only the defining property:
        forall u, (In(u, Y) iff (u = a or u = b)).
        """
        if not isinstance(phi, fl.ForAll):
            return False
        u_name = phi.var
        body = phi.body
        if not isinstance(body, fl.Iff):
            return False
        membership, right = body.left, body.right
        if not (
            isinstance(membership, fl.AtomicFormula)
            and membership.predicate == MEMBERSHIP_SYMBOL
            and len(membership.args) == 2
            and pl._ast_eq(membership.args[0], tl.VariableTerm(u_name))
            and pl._ast_eq(membership.args[1], tl.ConstantTerm(self.witness_name, self.witness_name))
        ):
            return False
        if not isinstance(right, fl.Or) or len(right.disjuncts) != 2:
            return False
        eq1, eq2 = right.disjuncts
        if not (isinstance(eq1, fl.Equals) and isinstance(eq2, fl.Equals)):
            return False

        u_term = tl.VariableTerm(u_name)

        def other_side(eq: fl.Equals) -> Optional[tl.Term]:
            if pl._ast_eq(eq.left, u_term):
                return eq.right
            if pl._ast_eq(eq.right, u_term):
                return eq.left
            return None

        first, second = other_side(eq1), other_side(eq2)
        if first is None or second is None:
            return False
        witness = self.witness_name
        return not (
            witness in fl.term_names(first)
            or witness in fl.term_names(second)
        )

    def _check_universal_form(self, phi: fl.ForAll) -> bool:
        """Check the fully universal form: forall a, forall b, exists Y, forall u, ..."""
        a_name = phi.var
        inner1 = phi.body
        
        if not isinstance(inner1, fl.ForAll):
            return False
        b_name = inner1.var
        if b_name == a_name:
            return False
        inner2 = inner1.body
        
        if not isinstance(inner2, fl.Exists):
            return False
        Y_name = inner2.var
        if Y_name in (a_name, b_name):
            return False
        inner3 = inner2.body
        
        if not isinstance(inner3, fl.ForAll):
            return False
        u_name = inner3.var
        if u_name in (a_name, b_name, Y_name):
            return False
        biconditional = inner3.body
        
        if not isinstance(biconditional, fl.Iff):
            return False
        membership_u_Y, right = biconditional.left, biconditional.right
        
        if not (isinstance(membership_u_Y, fl.AtomicFormula) and 
                membership_u_Y.predicate == MEMBERSHIP_SYMBOL and
                len(membership_u_Y.args) == 2 and
                pl._ast_eq(membership_u_Y.args[0], tl.VariableTerm(u_name)) and
                pl._ast_eq(membership_u_Y.args[1], tl.VariableTerm(Y_name))):
            return False
        
        if not isinstance(right, fl.Or) or len(right.disjuncts) != 2:
            return False
        eq1, eq2 = right.disjuncts
        
        if not (isinstance(eq1, fl.Equals) and isinstance(eq2, fl.Equals)):
            return False
        
        a_term = tl.VariableTerm(a_name)
        b_term = tl.VariableTerm(b_name)
        u_term = tl.VariableTerm(u_name)
        
        return ((pl._ast_eq(eq1.left, u_term) and pl._ast_eq(eq1.right, a_term) and
                 pl._ast_eq(eq2.left, u_term) and pl._ast_eq(eq2.right, b_term)) or
                (pl._ast_eq(eq1.left, u_term) and pl._ast_eq(eq1.right, b_term) and
                 pl._ast_eq(eq2.left, u_term) and pl._ast_eq(eq2.right, a_term)))
    
    def _check_instance_form(self, phi: fl.Exists) -> bool:
        """Check an instantiated form: exists Y, forall u, (u in Y <-> (u = a or u = b))
        where a and b are specific terms (not bound variables)."""
        Y_name = phi.var
        inner1 = phi.body
        
        if not isinstance(inner1, fl.ForAll):
            return False
        u_name = inner1.var
        if u_name == Y_name:
            return False
        biconditional = inner1.body
        
        if not isinstance(biconditional, fl.Iff):
            return False
        membership_u_Y, right = biconditional.left, biconditional.right
        
        if not (isinstance(membership_u_Y, fl.AtomicFormula) and 
                membership_u_Y.predicate == MEMBERSHIP_SYMBOL and
                len(membership_u_Y.args) == 2 and
                pl._ast_eq(membership_u_Y.args[0], tl.VariableTerm(u_name)) and
                pl._ast_eq(membership_u_Y.args[1], tl.VariableTerm(Y_name))):
            return False
        
        if not isinstance(right, fl.Or) or len(right.disjuncts) != 2:
            return False
        eq1, eq2 = right.disjuncts
        
        if not (isinstance(eq1, fl.Equals) and isinstance(eq2, fl.Equals)):
            return False
        
        u_term = tl.VariableTerm(u_name)

        def other_side(eq: fl.Equals) -> Optional[tl.Term]:
            """The term `u` is equated with, if one side is exactly `u`."""
            if pl._ast_eq(eq.left, u_term):
                return eq.right
            if pl._ast_eq(eq.right, u_term):
                return eq.left
            return None

        a_term, b_term = other_side(eq1), other_side(eq2)
        if a_term is None or b_term is None:
            return False
        # The paired terms must be genuinely outside the quantifiers: if one
        # mentioned the bound Y or u, this would not be an instance of
        # Pairing at all (e.g. `u = Y` would make Y a member of itself).
        bound = {u_name, Y_name}
        return not (fl.term_free_variables(a_term) & bound or fl.term_free_variables(b_term) & bound)



def _split_defined_set(phi: fl.Formula) -> Optional[Tuple[Optional[str], str, str, fl.Formula]]:
    """Split ``[forall x,] exists y, forall u, (u in y <-> R)`` into
    ``(x, y, u, R)``, or return `None` if `phi` is not of that shape.

    `x` is the variable the leading ``forall`` binds, and `None` when there is
    no leading ``forall`` -- the form of an axiom already instantiated at a set
    of the proof. Union and Power Set both define the new set `y` by what `u`
    must satisfy to belong to it, and differ only in `R`.
    """
    parameter = None
    if isinstance(phi, fl.ForAll):
        parameter, phi = phi.var, phi.body
    if not isinstance(phi, fl.Exists) or not isinstance(phi.body, fl.ForAll):
        return None
    y_name, u_name = phi.var, phi.body.var
    iff = phi.body.body
    if not isinstance(iff, fl.Iff):
        return None
    parts = _membership_parts(iff.left)
    if parts is None or not (pl._ast_eq(parts[0], tl.VariableTerm(u_name))
                             and pl._ast_eq(parts[1], tl.VariableTerm(y_name))):
        return None
    return parameter, y_name, u_name, iff.right


def _is_the_axioms_set(parameter: Optional[str], binders: List[str], term: tl.Term) -> bool:
    """Is `term` the set a Union or Power Set formula is about, with `binders`
    (the names its quantifiers bind, apart from the leading ``forall x``)?

    The names bound anywhere in the formula must all differ. In the axiom in
    full the set is the variable `parameter`, the leading ``forall`` binds. In
    an instance there is no such variable and the set is any term, provided no
    binder captures it: a free `y`, `u` or the like in the term would make the
    formula say something else (see the two rules' docstrings). A constant is
    never captured, whatever it is called.
    """
    names = ([parameter] if parameter is not None else []) + binders
    if len(set(names)) != len(names):
        return False
    if parameter is not None:
        return pl._ast_eq(term, tl.VariableTerm(parameter))
    return not (fl.term_free_variables(term) & set(binders))


class UnionAxiomRule(pl.InferenceRule):
    """Axiom of union: for any X, there is a set Y = union(X) whose members
    are exactly those objects that belong to some member of X.

    This is a zero-premise rule, cited as "(Axiom of union)". Like
    `PairingAxiomRule` and `SeparationSchemaRule` it checks the shape of the
    formula its line states and introduces nothing; naming the set it
    provides is `Let Y be such a set. (Existence from L)`.

    `phi` has one of two shapes::

        forall X, exists Y, forall u, (u in Y <-> exists v, (v in X and u in v))
        exists Y, forall u, (u in Y <-> exists v, (v in S and u in v))

    The first is the axiom in full. The second is the axiom already
    instantiated at a set S of the proof, which is how a proof usually cites
    it::

        1. Let A be any set. (Declaration)
        2. exists Y, forall u, (In(u, Y) iff (exists v, (In(v, A) and In(u, v)))).
           (Axiom of union)

    The bound variables may have any names, but the names must all differ.
    In the second form S is any term the binders do not capture, so it has no
    free `Y`, `u` or `v`. That is what keeps the instance an instance: with
    S := u it would say that the objects u with some v in u and u in v form a
    set, a comprehension with no bounding set that the axiom does not give.
    """
    name = "UnionAxiom"
    citation = "Axiom of union"
    premise_arity = 0

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if candidates:
            return False
        split = _split_defined_set(phi)
        if split is None:
            return False
        parameter, y_name, u_name, members = split

        # R is `exists v, (v in S and u in v)`.
        if not isinstance(members, fl.Exists):
            return False
        v_name, body = members.var, members.body
        if not (isinstance(body, fl.And) and len(body.conjuncts) == 2):
            return False
        v_in_set = _membership_parts(body.conjuncts[0])
        u_in_v = _membership_parts(body.conjuncts[1])
        if v_in_set is None or u_in_v is None:
            return False
        V, U = tl.VariableTerm(v_name), tl.VariableTerm(u_name)
        if not (pl._ast_eq(v_in_set[0], V)
                and pl._ast_eq(u_in_v[0], U) and pl._ast_eq(u_in_v[1], V)):
            return False
        return _is_the_axioms_set(parameter, [y_name, u_name, v_name], v_in_set[1])


class PowerSetAxiomRule(pl.InferenceRule):
    """Axiom of power set: for any X, there is a set Y = P(X) whose members
    are exactly the subsets of X.

    This is a zero-premise rule, cited as "(Axiom of power set)". Like
    `PairingAxiomRule` and `SeparationSchemaRule` it checks the shape of the
    formula its line states and introduces nothing; naming the set it
    provides is `Let Y be such a set. (Existence from L)`.

    `phi` has one of two shapes::

        forall X, exists Y, forall u, (u in Y <-> u subset X)
        exists Y, forall u, (u in Y <-> u subset S)

    The first is the axiom in full. The second is the axiom already
    instantiated at a set S of the proof, which is how a proof usually cites
    it::

        1. Let A be any set. (Declaration)
        2. exists Y, forall u, (In(u, Y) iff u subset A). (Axiom of power set)

    "u subset X" is the standard subset formula, `forall w, (w in u -> w in
    X)`, whether it comes from the `subset` syntax or is written out; `w` may
    have any name the other binders do not use.

    The bound variables may have any names, but the names must all differ.
    In the second form S is any term the binders do not capture, so it has no
    free `Y`, `u` or `w`. That is what keeps the instance an instance: with
    S := u it would say that every set u is a member of Y, a set of all sets,
    which the axiom does not give and which Separation refutes.
    """
    name = "PowerSetAxiom"
    citation = "Axiom of power set"
    premise_arity = 0

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if candidates:
            return False
        split = _split_defined_set(phi)
        if split is None:
            return False
        parameter, y_name, u_name, subset_clause = split

        # R is the subset formula `forall w, (w in u -> w in S)`.
        if not isinstance(subset_clause, fl.ForAll):
            return False
        w_name, implication = subset_clause.var, subset_clause.body
        if not isinstance(implication, fl.Implies):
            return False
        w_in_u = _membership_parts(implication.antecedent)
        w_in_set = _membership_parts(implication.consequent)
        if w_in_u is None or w_in_set is None:
            return False
        W, U = tl.VariableTerm(w_name), tl.VariableTerm(u_name)
        if not (pl._ast_eq(w_in_u[0], W) and pl._ast_eq(w_in_u[1], U)
                and pl._ast_eq(w_in_set[0], W)):
            return False
        return _is_the_axioms_set(parameter, [y_name, u_name, w_name], w_in_set[1])


def _axiom_var(name: str) -> tl.VariableTerm:
    return tl.VariableTerm(name)


def _in(element: str, set_name: str) -> fl.Formula:
    return membership_formula(_axiom_var(element), _axiom_var(set_name))


# Extensionality, Foundation and Choice are each one sentence. The text is how a
# proof writes it (the quantifier of a parenthesized part must be parenthesized,
# or it reaches over the arrow); the formula is what the rule compares with.

EXTENSIONALITY_TEXT = "forall x, forall y, ((forall z, (In(z, x) iff In(z, y))) -> x = y)"

EXTENSIONALITY_AXIOM = fl.ForAll("x", fl.ForAll("y", fl.Implies(
    fl.ForAll("z", fl.Iff(_in("z", "x"), _in("z", "y"))),
    fl.Equals(_axiom_var("x"), _axiom_var("y")),
)))

"""Sets with the same members are equal (Jech's Axiom 1). The biconditional may
be written in either order; `_EXTENSIONALITY_AXIOM_SWAPPED` is the other."""

_EXTENSIONALITY_AXIOM_SWAPPED = fl.ForAll("x", fl.ForAll("y", fl.Implies(
    fl.ForAll("z", fl.Iff(_in("z", "y"), _in("z", "x"))),
    fl.Equals(_axiom_var("x"), _axiom_var("y")),
)))

FOUNDATION_TEXT = (
    "forall x, ((exists y, In(y, x)) -> "
    "exists y, (In(y, x) and not (exists z, (In(z, y) and In(z, x)))))"
)

FOUNDATION_AXIOM = fl.ForAll("x", fl.Implies(
    fl.Exists("y", _in("y", "x")),
    fl.Exists("y", fl.And(
        _in("y", "x"),
        fl.Not(fl.Exists("z", fl.And(_in("z", "y"), _in("z", "x")))),
    )),
))

"""Every set with a member has a member that shares no member with it (Jech's
Axiom 8, regularity). The form with `not (x = EmptySet)` for "has a member" is
not cited by name: a proof derives it from this sentence, extensionality and
the empty set's property."""

CHOICE_TEXT = (
    "forall X, (((forall A, (In(A, X) -> exists a, In(a, A))) and "
    "(forall A, forall B, ((In(A, X) and In(B, X) and not (A = B)) -> "
    "not (exists c, (In(c, A) and In(c, B)))))) -> "
    "exists C, forall A, (In(A, X) -> exists a, "
    "(In(a, A) and In(a, C) and forall b, ((In(b, A) and In(b, C)) -> b = a))))"
)

CHOICE_AXIOM = fl.ForAll("X", fl.Implies(
    fl.And(
        fl.ForAll("A", fl.Implies(_in("A", "X"), fl.Exists("a", _in("a", "A")))),
        fl.ForAll("A", fl.ForAll("B", fl.Implies(
            fl.And(_in("A", "X"), _in("B", "X"),
                   fl.Not(fl.Equals(_axiom_var("A"), _axiom_var("B")))),
            fl.Not(fl.Exists("c", fl.And(_in("c", "A"), _in("c", "B")))),
        ))),
    ),
    fl.Exists("C", fl.ForAll("A", fl.Implies(
        _in("A", "X"),
        fl.Exists("a", fl.And(
            _in("a", "A"),
            _in("a", "C"),
            fl.ForAll("b", fl.Implies(
                fl.And(_in("b", "A"), _in("b", "C")),
                fl.Equals(_axiom_var("b"), _axiom_var("a")),
            )),
        )),
    ))),
))

"""Zermelo's form of the axiom of choice: for every set X of nonempty, pairwise
disjoint sets there is a set C that has exactly one element in common with each
member of X. In ZF it is equivalent to the existence of a choice function for
every family of nonempty sets, and it needs nothing but `In` and `=` (no
function symbol, no ordered pair)."""


class _ExactAxiomRule(pl.InferenceRule):
    """A named axiom that takes no premises and is cited as one sentence.

    The rule compares what is cited with the axiom up to the names of its bound
    variables (`pl._alpha_eq`), and with nothing else. Looking at the *shape* of
    the citation instead -- a universal over an implication, say -- accepts every
    sentence of that shape, and a citation by name is then a way to assume
    anything of it. Comparing names instead of binders is no better: a variable
    that another quantifier binds again changes what the sentence says
    (`forall x, forall y, ((forall y, (In(y, x) iff In(y, y))) -> x = y)`).
    """
    axiom_variants: tuple = ()
    statement: str = ""
    premise_arity = 0

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        return not candidates and any(pl._alpha_eq(phi, axiom) for axiom in self.axiom_variants)

    def explain_in_context(self, candidates, phi, context):
        if candidates:
            return f"{self.citation} takes no cited premises."
        return (f"{self.citation} is cited for exactly this sentence, up to the names of its "
                f"bound variables: {self.statement}")


class ExtensionalityAxiomRule(_ExactAxiomRule):
    """Axiom of extensionality: sets with the same members are equal."""
    name = "ExtensionalityAxiom"
    citation = "Axiom of extensionality"
    axiom_variants = (EXTENSIONALITY_AXIOM, _EXTENSIONALITY_AXIOM_SWAPPED)
    statement = EXTENSIONALITY_TEXT


class FoundationAxiomRule(_ExactAxiomRule):
    """Axiom of foundation: every nonempty set contains a member disjoint from it."""
    name = "FoundationAxiom"
    citation = "Axiom of foundation"
    axiom_variants = (FOUNDATION_AXIOM,)
    statement = FOUNDATION_TEXT


class ChoiceAxiomRule(_ExactAxiomRule):
    """Axiom of choice, in Zermelo's form: a set of nonempty, pairwise disjoint
    sets has a selector, a set with exactly one element in common with each of
    them (`CHOICE_AXIOM`)."""
    name = "ChoiceAxiom"
    citation = "Axiom of choice"
    axiom_variants = (CHOICE_AXIOM,)
    statement = CHOICE_TEXT


class InfinityAxiomRule(pl.InferenceRule):
    """Axiom of infinity: there is a set X containing the empty set and
    closed under the operation y |-> y union {y}.
    
    This is a zero-premise rule, cited as "(Axiom of infinity)".
    
    `phi` must have the exact shape:
        exists X, (0 in X and forall y, (y in X -> exists S, 
                  (forall u, (u in S <-> (u in y or u = y)) and S in X)))
    
    where 0 represents the empty set.
    """
    name = "InfinityAxiom"
    citation = "Axiom of infinity"
    premise_arity = 0

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if candidates:
            return False
        
        if not isinstance(phi, fl.Exists):
            return False
        X_name = phi.var
        body = phi.body
        
        if not isinstance(body, fl.And) or len(body.conjuncts) != 2:
            return False
        membership_empty, closure = body.conjuncts
        
        if not (isinstance(membership_empty, fl.AtomicFormula) and
                membership_empty.predicate == MEMBERSHIP_SYMBOL and
                len(membership_empty.args) == 2 and
                pl._ast_eq(membership_empty.args[0], EMPTY_SET) and
                pl._ast_eq(membership_empty.args[1], tl.VariableTerm(X_name))):
            return False
        
        if not isinstance(closure, fl.ForAll):
            return False
        y_name = closure.var
        if y_name == X_name:
            return False
        inner = closure.body
        
        if not isinstance(inner, fl.Implies):
            return False
        membership_y_X, exists_S = inner.antecedent, inner.consequent
        
        if not (isinstance(membership_y_X, fl.AtomicFormula) and
                membership_y_X.predicate == MEMBERSHIP_SYMBOL and
                len(membership_y_X.args) == 2 and
                pl._ast_eq(membership_y_X.args[0], tl.VariableTerm(y_name)) and
                pl._ast_eq(membership_y_X.args[1], tl.VariableTerm(X_name))):
            return False
        
        if not isinstance(exists_S, fl.Exists):
            return False
        S_name = exists_S.var
        if S_name in (X_name, y_name):
            return False
        S_body = exists_S.body
        
        if not isinstance(S_body, fl.And) or len(S_body.conjuncts) != 2:
            return False
        subset_property, membership_S_X = S_body.conjuncts
        
        if not (isinstance(membership_S_X, fl.AtomicFormula) and
                membership_S_X.predicate == MEMBERSHIP_SYMBOL and
                len(membership_S_X.args) == 2 and
                pl._ast_eq(membership_S_X.args[0], tl.VariableTerm(S_name)) and
                pl._ast_eq(membership_S_X.args[1], tl.VariableTerm(X_name))):
            return False
        
        if not isinstance(subset_property, fl.ForAll):
            return False
        u_name = subset_property.var
        if u_name in (X_name, y_name, S_name):
            return False
        inner_property = subset_property.body
        
        if not isinstance(inner_property, fl.Iff):
            return False
        membership_u_S, right = inner_property.left, inner_property.right
        
        if not (isinstance(membership_u_S, fl.AtomicFormula) and
                membership_u_S.predicate == MEMBERSHIP_SYMBOL and
                len(membership_u_S.args) == 2 and
                pl._ast_eq(membership_u_S.args[0], tl.VariableTerm(u_name)) and
                pl._ast_eq(membership_u_S.args[1], tl.VariableTerm(S_name))):
            return False
        
        if not isinstance(right, fl.Or) or len(right.disjuncts) != 2:
            return False
        membership_u_y, equality = right.disjuncts
        
        u_term = tl.VariableTerm(u_name)
        y_term = tl.VariableTerm(y_name)
        
        return ((isinstance(membership_u_y, fl.AtomicFormula) and
                 membership_u_y.predicate == MEMBERSHIP_SYMBOL and
                 len(membership_u_y.args) == 2 and
                 pl._ast_eq(membership_u_y.args[0], u_term) and
                 pl._ast_eq(membership_u_y.args[1], y_term) and
                 isinstance(equality, fl.Equals) and
                 pl._ast_eq(equality.left, u_term) and
                 pl._ast_eq(equality.right, y_term)) or
                (isinstance(equality, fl.AtomicFormula) and
                 equality.predicate == MEMBERSHIP_SYMBOL and
                 len(equality.args) == 2 and
                 pl._ast_eq(equality.args[0], u_term) and
                 pl._ast_eq(equality.args[1], y_term) and
                 isinstance(membership_u_y, fl.Equals) and
                 pl._ast_eq(membership_u_y.left, u_term) and
                 pl._ast_eq(membership_u_y.right, y_term)))


class ReplacementSchemaRule(pl.InferenceRule):
    """Jech's Axiom schema of replacement: if a formula B(x,y) -- free
    variables x, y, plus whatever parameters are already in scope -- is
    *functional* on a set A (every x in A has exactly one y with B(x,y)),
    then the image {y : exists x in A, B(x,y)} is itself a set.

    Like `SeparationSchemaRule`, this ranges over an arbitrary B and so, like
    it, is a zero-premise rule: the whole instance -- functionality
    hypothesis and image conclusion together -- is asserted directly and
    cited "(Replacement)", the same way a Separation instance is cited
    "(Separation)".

    `phi` must have the exact shape::

        forall x, (x in A -> exists y, (B(x,y) and forall z, (B(x,z) -> z = y)))
        ->
        exists C, forall y, (y in C <-> exists x, (x in A and B(x,y)))

    B is read off the antecedent (the conjunct of the witnessed existential
    that is not itself the uniqueness clause). As for Separation, it ranges
    over formulas but is not a free-for-all: the instance is only a
    Replacement instance when

      * x, y, z and C are four distinct variables;
      * C -- the image set being asserted -- is not free in B (else B
        refers to the set it defines), and z -- bound by the uniqueness
        clause -- is not free in B (else the clause captures it);
      * A is a term outside every binder it sits under (no free x, y, z or
        C). An A mentioning x would be a different set for each x, and the
        image of "the set of all x" is not a set.

    Two structural requirements tie the pieces together, and both follow
    this codebase's standing no-alpha-equivalence discipline (see
    `_ast_eq`'s docstring, and `InductionRule`'s) rather than inventing a
    capture-avoiding renaming scheme for this one rule:

      * The uniqueness clause's B(x,z) must be exactly B(x,y) with y
        replaced by z -- checked with `FormulaLogic.substitute_in_formula`,
        the same primitive `InductionRule` already relies on to build an
        expected comparison target. It is used here only to reconstruct
        what this rule expects to find (never applied to reshape the
        proof's own formula), then compared with `_ast_eq` -- no more
        capture risk than `InductionRule` already carries.
      * x and y must be spelled with the *same* names in the consequent as
        in the antecedent, and A likewise. This rule does not hunt for a
        consistent renaming between the two halves; the proof-writer simply
        reuses the names, which is both the natural way to write "the same
        x and y throughout" and already how every other schema rule in this
        project (Induction included) expects a citation to be written.

    Example (image of A under the trivial functional relation B(x,y) :=
    "y = x", i.e. a long-winded way of asserting A is a set -- chosen only
    to keep the example short; nothing about `applies` is specific to it)::

        1. Let A be any set. (Declaration)
        2. forall x, (x in A -> exists y, (y = x and forall z, (z = x -> z = y)))
           -> exists C, forall y, (y in C <-> exists x, (x in A and y = x)).
           (Replacement)
    """
    name = "Replacement"
    premise_arity = 0

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if candidates or not isinstance(phi, fl.Implies):
            return False
        antecedent, consequent = phi.antecedent, phi.consequent

        if not isinstance(antecedent, fl.ForAll):
            return False
        x_name = antecedent.var
        functionality = antecedent.body
        if not isinstance(functionality, fl.Implies):
            return False
        membership_x = functionality.antecedent
        if not (isinstance(membership_x, fl.AtomicFormula) and membership_x.predicate == MEMBERSHIP_SYMBOL
                and len(membership_x.args) == 2
                and pl._ast_eq(membership_x.args[0], tl.VariableTerm(x_name))):
            return False
        A_term = membership_x.args[1]

        unique_exists = functionality.consequent
        if not isinstance(unique_exists, fl.Exists):
            return False
        y_name = unique_exists.var
        if y_name == x_name:
            return False
        body = unique_exists.body
        if not (isinstance(body, fl.And) and len(body.conjuncts) == 2):
            return False
        B_xy, uniqueness = body.conjuncts
        if not isinstance(uniqueness, fl.ForAll):
            return False
        z_name = uniqueness.var
        if z_name in (x_name, y_name):
            return False
        step = uniqueness.body
        if not isinstance(step, fl.Implies):
            return False
        expected_B_xz = fl.substitute_in_formula(B_xy, y_name, tl.VariableTerm(z_name))
        if not pl._ast_eq(step.antecedent, expected_B_xz):
            return False
        if not pl._ast_eq(step.consequent, fl.Equals(tl.VariableTerm(z_name), tl.VariableTerm(y_name))):
            return False

        if not isinstance(consequent, fl.Exists):
            return False
        C_name = consequent.var
        outer = consequent.body
        if not isinstance(outer, fl.ForAll) or outer.var != y_name:
            return False
        biconditional = outer.body
        if not isinstance(biconditional, fl.Iff):
            return False
        membership_y = biconditional.left
        if not (isinstance(membership_y, fl.AtomicFormula) and membership_y.predicate == MEMBERSHIP_SYMBOL
                and len(membership_y.args) == 2
                and pl._ast_eq(membership_y.args[0], tl.VariableTerm(y_name))
                and pl._ast_eq(membership_y.args[1], tl.VariableTerm(C_name))):
            return False
        image = biconditional.right
        if not isinstance(image, fl.Exists) or image.var != x_name:
            return False
        image_body = image.body
        if not (isinstance(image_body, fl.And) and len(image_body.conjuncts) == 2):
            return False
        membership_x2, B_xy_again = image_body.conjuncts
        if not (isinstance(membership_x2, fl.AtomicFormula) and membership_x2.predicate == MEMBERSHIP_SYMBOL
                and len(membership_x2.args) == 2
                and pl._ast_eq(membership_x2.args[0], tl.VariableTerm(x_name))
                and pl._ast_eq(membership_x2.args[1], A_term)):
            return False
        if not pl._ast_eq(B_xy_again, B_xy):
            return False
        # Side conditions (as for Separation): the image set C may not occur free in B,
        # z (bound by the uniqueness clause) may not occur free in B, and A must lie
        # outside every binder it sits under.
        if len({x_name, y_name, z_name, C_name}) != 4:
            return False
        if {C_name, z_name} & fl.free_variables(B_xy):
            return False
        return not (fl.term_free_variables(A_term) & {x_name, y_name, z_name, C_name})

    def explain_in_context(self, candidates, phi, context):
        if candidates:
            return "Replacement takes no cited premises."
        if not isinstance(phi, fl.Implies):
            return "Replacement requires a functionality hypothesis implying an image-set conclusion"
        antecedent, consequent = phi.antecedent, phi.consequent
        if not isinstance(antecedent, fl.ForAll):
            return "the functionality hypothesis must universally quantify x"
        x_name = antecedent.var
        functionality = antecedent.body
        if not isinstance(functionality, fl.Implies):
            return "the functionality hypothesis must have the form In(x, A) -> exists y, ..."
        membership_x = functionality.antecedent
        if not (isinstance(membership_x, fl.AtomicFormula)
                and membership_x.predicate == MEMBERSHIP_SYMBOL
                and len(membership_x.args) == 2
                and pl._ast_eq(membership_x.args[0], tl.VariableTerm(x_name))):
            return "the functionality hypothesis must be guarded by In(x, A)"
        A_term = membership_x.args[1]
        unique_exists = functionality.consequent
        if not isinstance(unique_exists, fl.Exists):
            return "the functionality hypothesis must assert existence and uniqueness of an image y"
        y_name = unique_exists.var
        if y_name == x_name:
            return "the variables x and y must be distinct"
        body = unique_exists.body
        if not (isinstance(body, fl.And) and len(body.conjuncts) == 2):
            return "the functionality hypothesis must give both B(x, y) and a uniqueness clause"
        B_xy, uniqueness = body.conjuncts
        if not isinstance(uniqueness, fl.ForAll):
            return "the uniqueness clause must universally quantify a fresh variable z"
        z_name = uniqueness.var
        if z_name in (x_name, y_name):
            return "the variables x, y, and z must be distinct"
        step = uniqueness.body
        if not isinstance(step, fl.Implies):
            return "the uniqueness clause must have the form B(x, z) -> z = y"
        expected_B_xz = fl.substitute_in_formula(B_xy, y_name, tl.VariableTerm(z_name))
        if not pl._ast_eq(step.antecedent, expected_B_xz):
            return "the uniqueness clause must use B(x, z), obtained by substituting z for y in B(x, y)"
        if not pl._ast_eq(step.consequent, fl.Equals(tl.VariableTerm(z_name), tl.VariableTerm(y_name))):
            return "the uniqueness clause must conclude z = y"
        if not isinstance(consequent, fl.Exists):
            return "the consequent must existentially quantify the image set C"
        C_name = consequent.var
        outer = consequent.body
        if not isinstance(outer, fl.ForAll) or outer.var != y_name:
            return "the consequent must reuse the antecedent's y variable"
        if C_name in (x_name, y_name, z_name):
            return "the variables x, y, z, and C must be distinct"
        if not isinstance(outer.body, fl.Iff):
            return "the image-set conclusion must characterize membership by a biconditional"
        membership_y, image = outer.body.left, outer.body.right
        if not (isinstance(membership_y, fl.AtomicFormula)
                and membership_y.predicate == MEMBERSHIP_SYMBOL
                and len(membership_y.args) == 2
                and pl._ast_eq(membership_y.args[0], tl.VariableTerm(y_name))
                and pl._ast_eq(membership_y.args[1], tl.VariableTerm(C_name))):
            return "the image-set conclusion must begin with In(y, C)"
        if not isinstance(image, fl.Exists) or image.var != x_name:
            return "the image-set definition must reuse the antecedent's x variable"
        image_body = image.body
        if not (isinstance(image_body, fl.And) and len(image_body.conjuncts) == 2):
            return "the image-set definition must have In(x, A) and B(x, y)"
        membership_x2, B_xy_again = image_body.conjuncts
        if not (isinstance(membership_x2, fl.AtomicFormula)
                and membership_x2.predicate == MEMBERSHIP_SYMBOL
                and len(membership_x2.args) == 2
                and pl._ast_eq(membership_x2.args[0], tl.VariableTerm(x_name))):
            return "the image-set definition must reuse In(x, A)"
        if not pl._ast_eq(membership_x2.args[1], A_term):
            return "the same bounding set A must appear in both halves of Replacement"
        if not pl._ast_eq(B_xy_again, B_xy):
            return "the image-set definition must reuse the same B(x, y)"
        free_in_B = fl.free_variables(B_xy)
        if C_name in free_in_B:
            return "the image-set variable C must not occur free in B(x, y)"
        if z_name in free_in_B:
            return "the uniqueness variable z must not occur free in B(x, y)"
        free_in_A = fl.term_free_variables(A_term)
        if x_name in free_in_A:
            return "the bounding set A must not mention x"
        if y_name in free_in_A or z_name in free_in_A or C_name in free_in_A:
            return "the bounding set A must not mention y, z, or C"
        return "formula does not have the exact Replacement instance shape"


ZFC_DECLARATIONS = [
    pl.Declaration(MEMBERSHIP_SYMBOL, pl.DeclarationKind.PREDICATE, arity=2),
]

ZFC_ENVIRONMENT = TheoryEnvironment(
    name="ZFC",
    rules=[SeparationSchemaRule(), ReplacementSchemaRule(),
           PairingAxiomRule(), UnionAxiomRule(), PowerSetAxiomRule(), InfinityAxiomRule(),
           ExtensionalityAxiomRule(), FoundationAxiomRule(), ChoiceAxiomRule()],
    # No formula is cited with `(Axiom)`: every axiom is cited by name.  Closed,
    # so that the empty list does not mean "any formula".
    axioms_closed=True,
    declarations=ZFC_DECLARATIONS,
)
