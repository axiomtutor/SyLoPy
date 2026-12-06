"""Naive set theory: sets by their defining properties, and what is built on that.

A set has a defining property, and its members are the objects that satisfy it.
This layer is where that reading lives: the set-builder and enumeration forms,
the membership, subset and set-operation phrases (``x is in A union B``), the
``Set property`` and set-equality rules, the definitions of ``Union``,
``Intersection`` and ``PowerSet`` by the properties of their members, the
declarations of sets with a symbolic defining property, and finiteness and
cardinality.

It builds on ``ZFC.py``.  ``In`` and the axioms are there; the environment
defined at the bottom of this module is ZFC's plus the additions below, and a
set that a definition here names is a set because the definition's evidence is
an axiom of ZFC or a proof from them (see the definitions section).

Set-specific proof forms are not added as primitive rules to the logical
kernel.  In particular, a natural-language ``Subset proof below`` is lowered
to Universal Generalization plus Conditional Introduction before
``ProofLogic`` validates it.
"""

from __future__ import annotations

from bisect import bisect_left
import dataclasses
import re
from functools import lru_cache
from typing import List, Optional, Tuple

import SyLoPy.source.FormulaLogic as fl
import SyLoPy.source.ProofLogic as pl
import SyLoPy.source.TermLogic as tl
from SyLoPy.source.Definitions import (
    ByProof,
    ByRule,
    Definition,
    Evidence,
    definition_declarations,
    definition_rules,
    definition_titles,
)
from SyLoPy.source.ProofElaboration import (
    ElaborationError,
    SurfaceExpression,
    SurfaceLine,
    TheoryEnvironment,
)

from SyLoPy.source.FormulaTextScan import formula_text_scan
from SyLoPy.source.ZFC import (
    MEMBERSHIP_SYMBOL,
    ZFC_ENVIRONMENT,
    PairingAxiomRule,
    PowerSetAxiomRule,
    SeparationSchemaRule,
    fresh_generated_variable_name,
    membership_formula,
    membership_parts,
    subset_formula,
)


# The empty set is this layer's constant, not ZFC's: ZFC says that some set has
# no members (Infinity's statement has one) and, with extensionality, that there
# is only one, and this layer names it.  It is a declared constant for now
# (`todos.txt`: it should become a definition with evidence).
EMPTY_SET_SYMBOL = "EmptySet"

EMPTY_SET = tl.ConstantTerm(EMPTY_SET_SYMBOL, EMPTY_SET_SYMBOL)


# One registry drives infix recognition, AST construction, and reserved words.
_SET_OPERATION_SYMBOLS = {
    "union": "Union",
    "intersection": "Intersection",
    "cross": "CartesianProduct",
}


def _cardinality_number(term: tl.Term) -> Optional[int]:
    """Read a finite cardinal from a constant term without exposing Python
    integers as proof-language quantifier variables.

    Proof text must never use a computed Python integer as an object in the
    language.  Integer constants are metatheoretic cardinals created only by
    the finite-cardinality parser/recipe, and store the nonnegative value in
    ``ConstantTerm.value``.
    """
    if not isinstance(term, tl.ConstantTerm):
        return None
    value = getattr(term, "value", None)
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return value
    return None


def _cardinality_term(number: int) -> tl.ConstantTerm:
    return tl.ConstantTerm(str(number), number)


def _is_disjoint_formula(formula, left: tl.Term, right: tl.Term) -> bool:
    if not isinstance(formula, fl.ForAll) or not isinstance(formula.body, fl.Not):
        return False
    overlap = formula.body.sub
    if not isinstance(overlap, fl.And) or len(overlap.conjuncts) != 2:
        return False
    left_parts = membership_parts(overlap.conjuncts[0])
    right_parts = membership_parts(overlap.conjuncts[1])
    if left_parts is None or right_parts is None:
        return False
    member = tl.VariableTerm(formula.var)
    return (
        pl._ast_eq(left_parts[0], member)
        and pl._ast_eq(right_parts[0], member)
        and (
            (pl._ast_eq(left_parts[1], left) and pl._ast_eq(right_parts[1], right))
            or
            (pl._ast_eq(left_parts[1], right) and pl._ast_eq(right_parts[1], left))
        )
    )


# A function word is not the name of an object.  "there is a finite set", "it is
# empty" and "this is a bijection from A to B" are English sentences (an existence
# claim, a back-reference), and a parser that took their first word as the name of
# a set would blame an undeclared constant `there` for a sentence the proof
# language does not have.  With these words refused as names the line is left
# unrecognized, which is what is true.  The set-term parser refuses them, so every
# phrase that reads a set term does; the bijection phrase reads its three names
# itself and checks them too.
_FUNCTION_WORDS = frozenset({
    "there",                                            # existence claims
    "it", "itself", "this", "that",                     # back-references
    "some", "any", "each", "every", "all", "no",        # quantifier words
    "something", "anything", "everything", "nothing",
})


def _is_function_word(name: str) -> bool:
    return name.strip().lower() in _FUNCTION_WORDS


def _name_term(name: str, bound_vars: set) -> tl.Term:
    return tl.VariableTerm(name) if name in bound_vars else tl.ConstantTerm(name, name)


@lru_cache(maxsize=8192)
def _try_parse_set_term_cached(
    text: str,
    bound_var_names: Tuple[str, ...],
) -> Optional[tl.Term]:
    return _try_parse_set_term_impl(text, set(bound_var_names))


def try_parse_set_term(text: str, bound_vars: Optional[set] = None) -> Optional[tl.Term]:
    return _try_parse_set_term_cached(text, tuple(sorted(bound_vars or set())))


def _split_top_level_set_operations(text: str):
    """Return top-level infix set operations, ignoring parenthesized text.

    Operators are recognized only as standalone words surrounded by
    whitespace, so function applications such as Union(A, B) remain terms.
    """
    operations = []
    depth = 0
    i = 0
    while i < len(text):
        char = text[i]
        if char == "(":
            depth += 1
            i += 1
            continue
        if char == ")":
            depth -= 1
            if depth < 0:
                return []
            i += 1
            continue
        if depth == 0 and (("A" <= char <= "Z") or ("a" <= char <= "z") or char == "_"):
            match = re.match(r"[A-Za-z_][A-Za-z0-9_]*", text[i:])
            word = match.group(0)
            end = i + len(word)
            if (
                word.lower() in _SET_OPERATION_SYMBOLS
                and i > 0 and text[i - 1].isspace()
                and end < len(text) and text[end].isspace()
            ):
                operations.append((word.lower(), i, end))
            i = end
            continue
        i += 1
    if depth:
        return []
    return operations


def _has_outer_set_term_parentheses(text: str) -> bool:
    """Whether one pair of parentheses encloses the entire expression."""
    if not text.startswith("(") or not text.endswith(")"):
        return False
    depth = 0
    for index, char in enumerate(text):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0 and index != len(text) - 1:
                return False
            if depth < 0:
                raise ValueError(f"Unmatched closing parenthesis in set term: {text!r}")
    if depth:
        raise ValueError(f"Unmatched opening parenthesis in set term: {text!r}")
    return True


def _try_parse_set_term_impl(text: str, bound_vars: Optional[set] = None) -> Optional[tl.Term]:
    """Parse set terms recursively, retaining the declared operation symbols."""

    bound_vars = bound_vars or set()
    s = re.sub(r"\s+", " ", text.strip().rstrip(".")).strip()
    if re.fullmatch(r"(?:the\s+)?empty\s+set|∅", s, flags=re.I):
        return EMPTY_SET
    if not s:
        return None

    # Preserve ordered-pair syntax exactly: its two arguments remain bare names.
    pair_match = re.fullmatch(
        r"(?:ordered\s+)?pair\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)",
        s,
        flags=re.I,
    )
    if pair_match:
        return tl.FunctionTerm(
            "Pair",
            [_name_term(pair_match.group(1), bound_vars), _name_term(pair_match.group(2), bound_vars)],
        )
    if re.match(r"^(?:ordered\s+)?pair\s*\(", s, flags=re.I):
        raise ValueError("pair(...) keeps its existing bare-name arguments")

    # Strip parentheses only when they enclose the complete term.
    if _has_outer_set_term_parentheses(s):
        inner = s[1:-1].strip()
        if not inner:
            raise ValueError("Empty parentheses are not a set term")
        result = try_parse_set_term(inner, bound_vars)
        return result

    # English union/intersection phrases must be recognized before the
    # generic applied-symbol parser can read "of" as a function name.
    if re.match(r"^the\s+(?:union|intersection)\s+of\b", s, flags=re.I):
        return _parse_english_set_operation_term(s, bound_vars)

    # Reuse the ordinary function-application parser; it recursively parses
    # every argument with the theory's active term parsers.
    import SyLoPy.source.ProofParser as pp
    applied = pp._match_applied_symbol(s)
    if applied is not None:
        symbol, arguments = applied
        return tl.FunctionTerm(symbol, pp._parse_arg_list(arguments, bound_vars))

    # The power-set operand is a term, not just a bare identifier.
    power_match = re.fullmatch(r"(?:the\s+)?power\s+set\s+of\s+(.+)", s, flags=re.I)
    if power_match:
        operand = try_parse_set_term(power_match.group(1).strip(), bound_vars)
        if operand is None:
            return None
        return tl.FunctionTerm("PowerSet", [operand])

    # Split only at top level. One repeated operator associates to the left;
    # mixed operators have no precedence and cross remains binary.
    operations = _split_top_level_set_operations(s)
    if operations:
        words = [operation for operation, _start, _end in operations]
        if len(set(words)) > 1:
            raise ValueError("Mixed set operations have no precedence; parenthesize the intended nesting")
        operation = words[0]
        if operation == "cross" and len(words) > 1:
            raise ValueError("Cartesian product is binary; parenthesize the intended nesting")
        pieces = []
        previous = 0
        for _word, start, end in operations:
            pieces.append(s[previous:start].strip())
            previous = end
        pieces.append(s[previous:].strip())
        if any(not piece for piece in pieces):
            return None
        symbol = _SET_OPERATION_SYMBOLS[operation]
        parsed = [try_parse_set_term(piece, bound_vars) for piece in pieces]
        if any(term is None for term in parsed):
            return None
        result = parsed[0]
        for operand in parsed[1:]:
            result = tl.FunctionTerm(symbol, [result, operand])
        return result

    # Operator words are reserved for infix syntax, not ordinary set names.
    if s.lower() in _SET_OPERATION_SYMBOLS:
        return None

    # Function words are not names of sets either (see _FUNCTION_WORDS).
    if _is_function_word(s):
        return None

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", s):
        return _name_term(s, bound_vars)
    return None


# --- Set-display sugar: `{a, b}`, `{u in X: P(u)}`, "x is a or b", "S contains exactly a and b" ---
#
# A braced expression -- an enumeration `{a, b}` or a builder `{u in X: P(u)}` --
# is deliberately NOT a term. As `PAIRING_AXIOM`'s docstring explains, a function
# symbol for "the pair of a and b" has to wait until a proof has derived the
# pair's existence *and* uniqueness and promoted it. Instead, a display is sugar
# that exists only next to a relation, and desugars into ordinary formulas the
# kernel already understands. Writing "v in D" for "v belongs to the set that the
# display D describes":
#
#     Y = D  /  D = Y               ==>  forall v, (In(v, Y) iff (v in D))
#     x is in D                     ==>  x in D
#     x is not in D                 ==>  not (x in D)
#
# where "v in D" unfolds, depending on the display, as
#
#     {a, b}            :  v = a or v = b
#     {u in X: P(u)}    :  In(v, X) and P(v)
#     {y: P(y)}         :  P(v)
#     {F(x): x in X}    :  exists x, (In(x, X) and v = F(x))
#
# Related sentence-level sugar, also pure disjunction/biconditional:
#
#     x is a or b                    ==>  x = a or x = b     (also "x is a, b, or c")
#     S contains exactly a, b and c  ==>  S = {a, b, c}
#
# A display is not accepted anywhere else (for example as a function argument),
# because there is no term for it to be.

_DISPLAY_PATTERN = r"\{[^{}]*\}"

_VARIABLE_LIKE = re.compile(r"[A-Za-z][0-9_']*")

_ELEMENT_NAME_CANDIDATES = ["u", "v", "w", "t", "s", "r"]

_NAME = r"[A-Za-z_][A-Za-z0-9_]*"


def _parse_enumeration(text: str, bound_vars: set) -> Optional[List[tl.Term]]:
    """Parse ``{t1, t2, ...}`` into its element terms, or return None."""

    m = re.fullmatch(r"\{\s*([^{}]*?)\s*\}", text.strip())
    if not m:
        return None
    pieces = [piece.strip() for piece in m.group(1).split(",")]
    if not pieces or any(not piece for piece in pieces):
        return None
    terms = [try_parse_set_term(piece, bound_vars) for piece in pieces]
    if any(term is None for term in terms):
        return None
    return terms


def _equals_any(element: tl.Term, options: List[tl.Term]) -> fl.Formula:
    """``element = o1 or element = o2 or ...`` (just ``element = o1`` for one)."""

    equalities = [fl.Equals(element, option) for option in options]
    return equalities[0] if len(equalities) == 1 else fl.Or(*equalities)


class _SetDisplay:
    """A braced set expression, seen as a membership condition.

    `names`: every name the expression mentions, so a fresh variable can avoid them.
    `bound`: the names it binds internally (an element term may not use them).
    `variable`: the expression's own variable, reused as the quantified variable
        of "Y = {...}" when that is free of clashes (so `Y = {u in X: P(u)}`
        reads `forall u, ...` rather than `forall v, ...`).
    """

    def __init__(self, names, condition, bound=(), variable=None):
        self.names = set(names)
        self._condition = condition
        self.bound = set(bound)
        self.variable = variable

    def contains(self, element: tl.Term) -> fl.Formula:
        """The formula saying `element` belongs to the set this display describes."""

        clash = fl.term_names(element) & self.bound
        if clash:
            raise ValueError(
                f"{sorted(clash)[0]!r} cannot be used as an element of this set expression: "
                "that name is bound inside the expression"
            )
        return self._condition(element)


def _enumeration_display(elements: List[tl.Term]) -> _SetDisplay:
    names = set()
    for element in elements:
        names |= fl.term_names(element)
    return _SetDisplay(names, lambda element: _equals_any(element, elements))


def _split_once_at_colon(text: str) -> Optional[Tuple[str, str]]:
    import SyLoPy.source.ProofParser as pp  # late import: ProofParser imports this module lazily too

    try:
        parts = pp.split_top_level(text, ":")
    except ValueError:
        return None
    if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
        return None
    return parts[0].strip(), parts[1].strip()


def _parse_builder(text: str, bound_vars: set) -> Optional[_SetDisplay]:
    """Parse ``{u in X: P(u)}``, ``{y: P(y)}`` or ``{F(x): x in X}``, or return None."""

    import SyLoPy.source.ProofParser as pp

    m = re.fullmatch(r"\{(.*)\}", text.strip(), flags=re.S)
    if not m:
        return None
    halves = _split_once_at_colon(m.group(1))
    if halves is None:
        return None
    head, body = halves

    m_in = re.fullmatch(rf"({_NAME})\s+in\s+(.+)", head, flags=re.I)
    if m_in:  # {u in X: P(u)}
        variable = m_in.group(1)
        source = try_parse_set_term(m_in.group(2), bound_vars)
        if source is None:
            return None
        predicate = pp.parse_formula(body, bound_vars | {variable})
        return _SetDisplay(
            fl.formula_names(predicate) | fl.term_names(source) | {variable},
            lambda element: fl.And(
                membership_formula(element, source),
                fl.substitute_in_formula(predicate, variable, element),
            ),
            bound=fl.bound_variable_names(predicate),
            # If this binder shadows an enclosing variable, let the equality
            # expansion choose a fresh display-element name. Otherwise the
            # generated forall can capture an outer occurrence in the range set.
            variable=None if variable in bound_vars else variable,
        )

    if re.fullmatch(_NAME, head):  # {y: P(y)}
        variable = head
        predicate = pp.parse_formula(body, bound_vars | {variable})
        return _SetDisplay(
            fl.formula_names(predicate) | {variable},
            lambda element: fl.substitute_in_formula(predicate, variable, element),
            bound=fl.bound_variable_names(predicate),
            # If this binder shadows an enclosing variable, let the equality
            # expansion choose a fresh display-element name. Otherwise the
            # generated forall can capture an outer occurrence in the range set.
            variable=None if variable in bound_vars else variable,
        )

    return _parse_replacement_builder(head, body, bound_vars)  # {F(x): x in X}


def _parse_replacement_builder(head: str, body: str, bound_vars: set) -> Optional[_SetDisplay]:
    """``{t(x): x in X}`` -- the values of a term as ``x`` ranges over a set.

    The body is a list of clauses joined by "and" or commas. Clauses of the
    form ``x in X`` say what the variables range over; any other clause is an
    extra condition on them.
    """

    import SyLoPy.source.ProofParser as pp

    clauses: List[str] = []
    try:
        for piece in pp.split_top_level(body, " and "):
            clauses.extend(pp.split_top_level(piece, ","))
    except ValueError:
        return None
    ranges: List[Tuple[str, tl.Term]] = []
    extras: List[str] = []
    for clause in clauses:
        m = re.fullmatch(rf"({_NAME})\s+in\s+(.+)", clause.strip(), flags=re.I)
        source = try_parse_set_term(m.group(2), bound_vars) if m else None
        if m and source is not None:
            ranges.append((m.group(1), source))
        else:
            extras.append(clause.strip())
    if not ranges:
        return None

    variables = [name for name, _source in ranges]
    inner_bound = bound_vars | set(variables)
    head_term = pp.parse_term(head, inner_bound)
    extra_formulas = [pp.parse_formula(text, inner_bound) for text in extras]

    # Range sets are parsed in the surrounding scope, before the comprehension
    # variables bind. If a range set mentions an outer variable whose name is
    # also used as a comprehension variable, the generated Exists would capture
    # that occurrence. Alpha-rename those local binders (and their body
    # occurrences) before assembling the formula; keep the source terms intact.
    source_free_variables = set().union(
        *(fl.term_free_variables(source) for _name, source in ranges)
    )
    captured_names = set(variables) & source_free_variables
    used_names = set(bound_vars) | set(variables) | fl.term_names(head_term)
    for _name, source in ranges:
        used_names |= fl.term_names(source)
    for formula in extra_formulas:
        used_names |= fl.formula_names(formula)

    renamed = {}
    for name in variables:
        if name in captured_names and name not in renamed:
            fresh = fresh_generated_variable_name(used_names, f"__set_builder_{name}")
            renamed[name] = fresh
            used_names.add(fresh)

    for original, fresh in renamed.items():
        replacement = tl.VariableTerm(fresh)
        head_term = fl.substitute_in_term(head_term, original, replacement)
        extra_formulas = [
            fl.substitute_in_formula(formula, original, replacement)
            for formula in extra_formulas
        ]

    binding_ranges = [(renamed.get(name, name), source) for name, source in ranges]
    binding_variables = [renamed.get(name, name) for name in variables]
    names = set(binding_variables) | fl.term_names(head_term)
    bound = set(binding_variables)
    for _name, source in binding_ranges:
        names |= fl.term_names(source)
    for formula in extra_formulas:
        names |= fl.formula_names(formula)
        bound |= fl.bound_variable_names(formula)

    def condition(element: tl.Term) -> fl.Formula:
        conjuncts = [
            membership_formula(tl.VariableTerm(name), source)
            for name, source in binding_ranges
        ]
        conjuncts += extra_formulas
        conjuncts.append(fl.Equals(element, head_term))
        result = conjuncts[0] if len(conjuncts) == 1 else fl.And(*conjuncts)
        for name in reversed(binding_variables):
            result = fl.Exists(name, result)
        return result

    return _SetDisplay(names, condition, bound=bound)


def _parse_display(text: str, bound_vars: set) -> Optional[_SetDisplay]:
    elements = _parse_enumeration(text, bound_vars)
    if elements is not None:
        return _enumeration_display(elements)
    return _parse_builder(text, bound_vars)


def _display_equality(set_term: tl.Term, display: _SetDisplay) -> fl.Formula:
    """``S = D``: S has exactly the members the display describes."""

    set_names = fl.term_names(set_term)
    if display.variable is not None and display.variable not in set_names:
        name = display.variable
    else:
        used = set_names | display.names
        name = fresh_generated_variable_name(used, "__display_element", _ELEMENT_NAME_CANDIDATES)
    variable = tl.VariableTerm(name)
    return fl.ForAll(name, fl.Iff(membership_formula(variable, set_term), display.contains(variable)))


def _parse_element_list(text: str, bound_vars: set) -> Optional[List[tl.Term]]:
    """``a``, ``a and b``, ``a, b and c``, ``a, b, and c`` -> their terms, or None."""

    pieces = [p.strip() for p in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", text.strip()) if p.strip()]
    if not pieces:
        return None
    terms = [try_parse_set_term(piece, bound_vars) for piece in pieces]
    return None if any(term is None for term in terms) else terms


def _try_parse_display_expression(s: str, text: str, bound_vars: set) -> Optional[SurfaceExpression]:
    m = re.match(rf"^(.+?)\s*=\s*({_DISPLAY_PATTERN})$", s)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        display = _parse_display(m.group(2), bound_vars)
        if set_term is not None and display is not None:
            return SurfaceExpression("core", _display_equality(set_term, display), text)

    m = re.match(rf"^({_DISPLAY_PATTERN})\s*=\s*(.+)$", s)
    if m:
        display = _parse_display(m.group(1), bound_vars)
        set_term = try_parse_set_term(m.group(2), bound_vars)
        if set_term is not None and display is not None:
            return SurfaceExpression("core", _display_equality(set_term, display), text)

    m = re.match(rf"^(.+?)\s+is\s+(not\s+)?in\s+({_DISPLAY_PATTERN})$", s, flags=re.I)
    if m:
        element = try_parse_set_term(m.group(1), bound_vars)
        display = _parse_display(m.group(3), bound_vars)
        if element is not None and display is not None:
            formula = display.contains(element)
            return SurfaceExpression("core", fl.Not(formula) if m.group(2) else formula, text)

    m = re.match(r"^(.+?)\s+contains\s+exactly\s+(.+)$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        elements = _parse_element_list(m.group(2), bound_vars)
        if set_term is not None and elements is not None:
            return SurfaceExpression("core", _display_equality(set_term, _enumeration_display(elements)), text)

    # "x is a or b" / "x is a, b, or c". Only variable-like names are accepted
    # as alternatives, so ordinary English such as "n is even or odd" is not
    # misread as a disjunction of equalities.
    m = re.match(r"^(\S+?)\s+is\s+(.+)$", s, flags=re.I)
    if m:
        subject = try_parse_set_term(m.group(1), bound_vars)
        alternatives = [a.strip() for a in re.split(r"\s*,\s*(?:or\s+)?|\s+or\s+", m.group(2).strip())]
        if (subject is not None and len(alternatives) >= 2
                and all(_VARIABLE_LIKE.fullmatch(a) for a in alternatives)):
            options = [_name_term(a, bound_vars) for a in alternatives]
            return SurfaceExpression("core", _equals_any(subject, options), text)

    return None


# Candidate wording for the two phrases that contain "and"/"or"/commas. A
# candidate counts only if the phrase parser accepts exactly that text.
_ALTERNATIVE_NAME = r"[A-Za-z][0-9_']*(?![\w(])"

# Words that begin or join phrases rather than naming the subject of one: "...
# a unique set {a, b} that contains exactly a and b" is not about a set "that".
_NOT_A_SUBJECT = r"(?!(?:that|which|and|or|not|if|then|iff|implies|such)\b)"

_ALTERNATIVES_CANDIDATE = re.compile(
    rf"(?<![\w.]){_NOT_A_SUBJECT}{_NAME}\s+is\s+{_ALTERNATIVE_NAME}"
    rf"(?:(?:\s*,\s*(?:or\s+)?|\s+or\s+){_ALTERNATIVE_NAME})+(?!\s+is\b)",
    re.I,
)

_LISTED_NAME = rf"{_NAME}(?![\w(])"

_CONTAINS_EXACTLY_CANDIDATE = re.compile(
    rf"(?<![\w.]){_NOT_A_SUBJECT}{_NAME}\s+contains\s+exactly\s+{_LISTED_NAME}"
    rf"(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+){_LISTED_NAME})*",
    re.I,
)


_SET_OPERATION_NAME = _NAME

# One declarative table defines the supported membership wordings. The final
# field records whether the set term is written before or after the element.
_MEMBERSHIP_PHRASES = (
    ("is not an element of", False, "element-set"),
    ("is an element of", True, "element-set"),
    ("is not a member of", False, "element-set"),
    ("is a member of", True, "element-set"),
    ("does not belong to", False, "element-set"),
    ("belongs to", True, "element-set"),
    ("does not contain", False, "set-element"),
    ("contains", True, "set-element"),
    ("is not in", False, "element-set"),
    ("is in", True, "element-set"),
)

_SET_OPERATION_SPAN_PATTERNS = tuple(
    re.compile(pattern, re.I)
    for pattern in (
        rf"(?<![\w.]){_SET_OPERATION_NAME}\s+and\s+{_SET_OPERATION_NAME}\s+are\s+not\s+disjoint(?![\w.])",
        rf"(?<![\w.]){_SET_OPERATION_NAME}\s+and\s+{_SET_OPERATION_NAME}\s+are\s+disjoint(?![\w.])",
        rf"(?<![\w.]){_SET_OPERATION_NAME}\s+is\s+disjoint\s+from\s+{_SET_OPERATION_NAME}(?![\w.])",
        rf"(?<![\w.])the\s+union\s+of\s+{_SET_OPERATION_NAME}\s+and\s+{_SET_OPERATION_NAME}\s+is\s+empty(?![\w.])",
        rf"(?<![\w.])the\s+intersection\s+of\s+{_SET_OPERATION_NAME}\s+and\s+{_SET_OPERATION_NAME}\s+is\s+nonempty(?![\w.])",
    )
)


def _split_top_level_keyword(text: str, keyword: str) -> Optional[Tuple[str, str]]:
    """Split once on a standalone keyword outside parentheses."""
    depth = 0
    found = None
    index = 0
    lowered = text.lower()
    needle = keyword.lower()
    while index < len(text):
        char = text[index]
        if char == "(":
            depth += 1
            index += 1
            continue
        if char == ")":
            depth -= 1
            if depth < 0:
                return None
            index += 1
            continue
        end = index + len(needle)
        if (
            depth == 0
            and lowered[index:end] == needle
            and index > 0
            and end < len(text)
            and text[index - 1].isspace()
            and text[end].isspace()
        ):
            if found is not None:
                return None
            found = (index, end)
            index = end
            continue
        index += 1
    if depth or found is None:
        return None
    start, end = found
    left, right = text[:start].strip(), text[end:].strip()
    return (left, right) if left and right else None


def _is_english_set_operand(text: str, bound_vars: set) -> bool:
    """J37's English operation terms take a name or parenthesized set term."""
    candidate = text.strip()
    if not (
        re.fullmatch(_SET_OPERATION_NAME, candidate)
        or _has_outer_set_term_parentheses(candidate)
    ):
        return False
    try:
        return try_parse_set_term(candidate, bound_vars) is not None
    except ValueError:
        return False


def _parse_english_set_operation_term(text: str, bound_vars: set) -> Optional[tl.Term]:
    """Parse the union/intersection of X and Y as an ordinary set term."""
    match = re.fullmatch(r"the\s+(union|intersection)\s+of\s+(.+)", text.strip(), flags=re.I)
    if match is None:
        return None
    operation, operands_text = match.groups()
    operands = _split_top_level_keyword(operands_text, "and")
    if operands is None:
        return None
    left_text, right_text = operands
    if not (
        _is_english_set_operand(left_text, bound_vars)
        and _is_english_set_operand(right_text, bound_vars)
    ):
        return None
    symbol = "Union" if operation.lower() == "union" else "Intersection"
    return tl.FunctionTerm(
        symbol,
        [try_parse_set_term(left_text, bound_vars), try_parse_set_term(right_text, bound_vars)],
    )


def _parse_membership_phrase(text: str, bound_vars: set) -> Optional[fl.Formula]:
    """Read registered membership wordings as In(element, set) or its negation."""
    for wording, positive, order in _MEMBERSHIP_PHRASES:
        match = re.fullmatch(rf"(.+?)\s+{re.escape(wording)}\s+(.+)", text, flags=re.I)
        if match is None:
            continue
        first_text, second_text = match.groups()
        try:
            first_term = try_parse_set_term(first_text.strip(), bound_vars)
            second_term = try_parse_set_term(second_text.strip(), bound_vars)
        except ValueError:
            # A broad candidate can include an outer connective. Leave it to
            # the formula grammar instead of turning the candidate into a
            # premature set-term error.
            continue
        if first_term is None or second_term is None:
            continue
        element, set_term = (
            (first_term, second_term) if order == "element-set" else (second_term, first_term)
        )
        membership = membership_formula(element, set_term)
        return membership if positive else fl.Not(membership)
    return None


def _parse_set_subset_phrase(text: str, bound_vars: set) -> Optional[fl.Formula]:
    """Read set-in and set-contains as subset notation, not membership."""
    match = re.fullmatch(r"(.+?)\s+(not\s+)?set-(in|contains)\s+(.+)", text, flags=re.I)
    if match is None:
        return None
    left_text, negated, relation, right_text = match.groups()
    try:
        left = try_parse_set_term(left_text.strip(), bound_vars)
        right = try_parse_set_term(right_text.strip(), bound_vars)
    except ValueError:
        return None
    if left is None or right is None:
        return None
    subset = subset_formula(left, right) if relation.lower() == "in" else subset_formula(right, left)
    return fl.Not(subset) if negated else subset


def _parse_set_operation_phrase(text: str, bound_vars: set) -> Optional[fl.Formula]:
    """Read set membership, subset, identity, and disjointness phrases."""
    s = re.sub(r"\s+", " ", text.strip().rstrip(".")).strip()

    membership = _parse_membership_phrase(s, bound_vars)
    if membership is not None:
        return membership

    subset = _parse_set_subset_phrase(s, bound_vars)
    if subset is not None:
        return subset

    def term(name: str) -> Optional[tl.Term]:
        return try_parse_set_term(name, bound_vars)

    # Identity wording equates the target with the corresponding operation term.
    match = re.fullmatch(
        r"(.+?)\s+is\s+the\s+(union|intersection)\s+of\s+(.+)",
        s, flags=re.I,
    )
    if match:
        target_text, operation, operands_text = match.groups()
        target_term = term(target_text)
        operation_term = term(f"the {operation} of {operands_text}")
        if target_term is not None and operation_term is not None:
            return fl.Equals(target_term, operation_term)

    # Disjointness is universal non-overlap; its negation is witnessed overlap.
    match = re.fullmatch(
        rf"({_SET_OPERATION_NAME})\s+and\s+({_SET_OPERATION_NAME})\s+are\s+not\s+disjoint",
        s, flags=re.I,
    )
    if match:
        left, right = map(term, match.groups())
        if left is not None and right is not None:
            used = set(bound_vars or ()) | fl.term_names(left) | fl.term_names(right)
            element_name = fresh_generated_variable_name(
                used, "__intersection_witness", _ELEMENT_NAME_CANDIDATES
            )
            element = tl.VariableTerm(element_name)
            return fl.Exists(
                element_name,
                fl.And(membership_formula(element, left), membership_formula(element, right)),
            )

    match = re.fullmatch(
        rf"({_SET_OPERATION_NAME})\s+and\s+({_SET_OPERATION_NAME})\s+are\s+disjoint",
        s, flags=re.I,
    )
    if match:
        left, right = map(term, match.groups())
        if left is not None and right is not None:
            used = set(bound_vars or ()) | fl.term_names(left) | fl.term_names(right)
            element_name = fresh_generated_variable_name(
                used, "__disjoint_element", _ELEMENT_NAME_CANDIDATES
            )
            element = tl.VariableTerm(element_name)
            return fl.ForAll(
                element_name,
                fl.Not(fl.And(
                    membership_formula(element, left),
                    membership_formula(element, right),
                )),
            )

    match = re.fullmatch(
        rf"({_SET_OPERATION_NAME})\s+is\s+disjoint\s+from\s+({_SET_OPERATION_NAME})",
        s, flags=re.I,
    )
    if match:
        left, right = map(term, match.groups())
        if left is not None and right is not None:
            used = set(bound_vars or ()) | fl.term_names(left) | fl.term_names(right)
            element_name = fresh_generated_variable_name(
                used, "__disjoint_element", _ELEMENT_NAME_CANDIDATES
            )
            element = tl.VariableTerm(element_name)
            return fl.ForAll(
                element_name,
                fl.Not(fl.And(
                    membership_formula(element, left),
                    membership_formula(element, right),
                )),
            )

    # Empty union / nonempty intersection are also formula-level statements.
    match = re.fullmatch(
        rf"the\s+union\s+of\s+({_SET_OPERATION_NAME})\s+and\s+({_SET_OPERATION_NAME})\s+is\s+empty",
        s, flags=re.I,
    )
    if match:
        left, right = map(term, match.groups())
        if left is not None and right is not None:
            used = set(bound_vars or ()) | fl.term_names(left) | fl.term_names(right)
            element_name = fresh_generated_variable_name(
                used, "__empty_union_element", _ELEMENT_NAME_CANDIDATES
            )
            element = tl.VariableTerm(element_name)
            return fl.ForAll(
                element_name,
                fl.Not(fl.Or(
                    membership_formula(element, left),
                    membership_formula(element, right),
                )),
            )

    match = re.fullmatch(
        rf"the\s+intersection\s+of\s+({_SET_OPERATION_NAME})\s+and\s+({_SET_OPERATION_NAME})\s+is\s+nonempty",
        s, flags=re.I,
    )
    if match:
        left, right = map(term, match.groups())
        if left is not None and right is not None:
            used = set(bound_vars or ()) | fl.term_names(left) | fl.term_names(right)
            element_name = fresh_generated_variable_name(
                used, "__nonempty_intersection_element", _ELEMENT_NAME_CANDIDATES
            )
            element = tl.VariableTerm(element_name)
            return fl.Exists(
                element_name,
                fl.And(membership_formula(element, left), membership_formula(element, right)),
            )

    return None


def _consume_simple_set_operand(text: str, start: int) -> Optional[int]:
    """Return the end of a name, parenthesized term, or simple function term."""
    while start < len(text) and text[start].isspace():
        start += 1
    if start >= len(text):
        return None
    if text[start] == "(":
        depth = 0
        for index in range(start, len(text)):
            if text[index] == "(":
                depth += 1
            elif text[index] == ")":
                depth -= 1
                if depth == 0:
                    return index + 1
                if depth < 0:
                    return None
        return None

    name = re.match(_SET_OPERATION_NAME, text[start:])
    if name is None:
        return None
    end = start + len(name.group(0))
    after_name = end
    while after_name < len(text) and text[after_name].isspace():
        after_name += 1
    if after_name < len(text) and text[after_name] == "(":
        depth = 0
        for index in range(after_name, len(text)):
            if text[index] == "(":
                depth += 1
            elif text[index] == ")":
                depth -= 1
                if depth == 0:
                    return index + 1
                if depth < 0:
                    return None
        return None
    return end


def _english_operation_term_spans(text: str) -> List[Tuple[int, int]]:
    """Find English union/intersection terms so their internal and is protected."""
    spans = []
    opener = re.compile(r"\bthe\s+(?:union|intersection)\s+of\s+", re.I)
    for match in opener.finditer(text):
        operands_start = match.end()
        depth = 0
        index = operands_start
        while index < len(text):
            char = text[index]
            if char == "(":
                depth += 1
                index += 1
                continue
            if char == ")":
                depth -= 1
                index += 1
                continue
            if (
                depth == 0
                and text[index:index + 3].lower() == "and"
                and index > operands_start
                and index + 3 < len(text)
                and text[index - 1].isspace()
                and text[index + 3].isspace()
            ):
                left_text = text[operands_start:index].strip()
                right_start = index + 3
                right_end = _consume_simple_set_operand(text, right_start)
                if right_end is not None:
                    right_text = text[right_start:right_end].strip()
                    operation_text = text[match.start():right_end]
                    if (
                        _is_english_set_operand(left_text, set())
                        and _is_english_set_operand(right_text, set())
                        and try_parse_set_term(operation_text, set()) is not None
                    ):
                        spans.append((match.start(), right_end))
                        # In an identity phrase, protect the whole equation,
                        # not only its right-hand term, so the identity parser
                        # receives the phrase intact inside a larger formula.
                        prefix = text[:match.start()]
                        identity = re.search(
                            rf"(?<![\w.])({_SET_OPERATION_NAME}|\([^()]*\))\s+is\s+$",
                            prefix,
                            flags=re.I,
                        )
                        if identity is not None:
                            try:
                                target = try_parse_set_term(identity.group(1), set())
                            except ValueError:
                                target = None
                            if target is not None:
                                spans.append((identity.start(), right_end))
                        break
                index += 3
                continue
            index += 1
    return spans


def find_set_operation_spans(text: str) -> List[Tuple[int, int]]:
    """Protect connective-looking words inside set-operation phrases and terms."""
    spans = []
    for pattern in _SET_OPERATION_SPAN_PATTERNS:
        for match in pattern.finditer(text):
            if _parse_set_operation_phrase(match.group(0), set()) is not None:
                spans.append(match.span())
    spans.extend(_english_operation_term_spans(text))
    return sorted(set(spans))


def find_phrase_spans(text: str) -> List[Tuple[int, int]]:
    """Spans of `text` that are one set-theory phrase although they contain
    "or"/"and"/commas: "x is a, b, or c" and "S contains exactly a, b and c".

    Used to keep such a phrase whole when it sits inside a larger formula (see
    `TheoryEnvironment.phrase_spans`). Names after "contains exactly" run on
    as long as the list does, so in "S contains exactly a and b and Q" the
    trailing "Q" is read as a third name; parenthesize the phrase to end it.
    """

    spans = []
    for pattern in (_ALTERNATIVES_CANDIDATE, _CONTAINS_EXACTLY_CANDIDATE):
        for match in pattern.finditer(text):
            if _try_parse_display_expression(match.group(0), match.group(0), set()) is not None:
                spans.append(match.span())
    spans.extend(find_set_operation_spans(text))
    return spans


@lru_cache(maxsize=4096)
def _try_parse_set_expression_cached(
    text: str,
    bound_var_names: Tuple[str, ...],
) -> Optional[SurfaceExpression]:
    return _try_parse_set_expression_impl(text, set(bound_var_names))


def try_parse_set_expression(text: str, bound_vars: set) -> Optional[SurfaceExpression]:
    return _try_parse_set_expression_cached(text, tuple(sorted(bound_vars)))


def _try_parse_set_expression_impl(text: str, bound_vars: set) -> Optional[SurfaceExpression]:
    """Parse membership and subset wording before the generic formula parser."""

    s = re.sub(r"\s+", " ", text.strip().rstrip(".")).strip()

    display = _try_parse_display_expression(s, text, bound_vars)
    if display is not None:
        return display

    operation = _parse_set_operation_phrase(s, bound_vars)
    if operation is not None:
        return SurfaceExpression("core", operation, text)

    cardinality_formula = re.fullmatch(
        r"Cardinality\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*(\d+)\s*\)",
        s,
        flags=re.I,
    )
    if cardinality_formula:
        set_name, number_text = cardinality_formula.groups()
        return SurfaceExpression(
            "core",
            fl.AtomicFormula(
                "Cardinality",
                [_name_term(set_name, bound_vars), _cardinality_term(int(number_text))],
            ),
            text,
        )

    # Negative subset phrasing must be recognized before the generic connective
    # grammar sees "not". Expand it to the negation of the ordinary subset formula.
    m = re.match(
        r"^(.+?)\s+(?:is\s+not\s+(?:(?:a\s+)?subset\s+of|subseteq)|not\s+(?:subseteq|subset\s+of))\s+(.+)$",
        s, flags=re.I,
    )
    if m:
        left = try_parse_set_term(m.group(1), bound_vars)
        right = try_parse_set_term(m.group(2), bound_vars)
        if left is not None and right is not None:
            return SurfaceExpression("core", fl.Not(subset_formula(left, right)), text)

    m = re.match(r"^(.+?)\s+(?:is\s+(?:a\s+)?subset\s+of|subseteq|subset)\s+(.+)$", s, flags=re.I)
    if m:
        left = try_parse_set_term(m.group(1), bound_vars)
        right = try_parse_set_term(m.group(2), bound_vars)
        if left is not None and right is not None:
            return SurfaceExpression("subset", (left, right), text)

    m = re.match(r"^(.+?)\s+has\s+no\s+elements$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        if set_term is not None:
            # Avoid shadowing a same-named set variable from the surrounding scope.
            used_names = set(bound_vars or ()) | fl.term_names(set_term)
            witness = fresh_generated_variable_name(
                used_names, "__no_elements_witness", _ELEMENT_NAME_CANDIDATES
            )
            return SurfaceExpression(
                "core",
                fl.ForAll(witness, fl.Not(membership_formula(tl.VariableTerm(witness), set_term))),
                text,
            )

    # Empty and nonempty claims desugar to ordinary quantifiers. Generated binders
    # must not capture the name of the set or variables from the surrounding scope.
    m = re.match(r"^(.+?)\s+is\s+not\s+nonempty$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        if set_term is not None:
            used_names = set(bound_vars or ()) | fl.term_names(set_term)
            witness = fresh_generated_variable_name(
                used_names, "__nonempty_witness", _ELEMENT_NAME_CANDIDATES
            )
            return SurfaceExpression(
                "core", fl.Not(fl.Exists(witness, membership_formula(tl.VariableTerm(witness), set_term))), text
            )

    m = re.match(r"^(.+?)\s+is\s+(?:not\s+)?empty$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        if set_term is not None:
            used_names = set(bound_vars or ()) | fl.term_names(set_term)
            witness = fresh_generated_variable_name(
                used_names, "__empty_witness", _ELEMENT_NAME_CANDIDATES
            )
            if re.search(r"\s+is\s+not\s+empty$", s, flags=re.I):
                return SurfaceExpression(
                    "core", fl.Exists(witness, membership_formula(tl.VariableTerm(witness), set_term)), text
                )
            return SurfaceExpression(
                "core", fl.ForAll(witness, fl.Not(membership_formula(tl.VariableTerm(witness), set_term))), text
            )

    m = re.match(r"^(.+?)\s+is\s+nonempty$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        if set_term is not None:
            used_names = set(bound_vars or ()) | fl.term_names(set_term)
            witness = fresh_generated_variable_name(
                used_names, "__nonempty_witness", _ELEMENT_NAME_CANDIDATES
            )
            return SurfaceExpression(
                "core", fl.Exists(witness, membership_formula(tl.VariableTerm(witness), set_term)), text
            )

    m = re.match(r"^(.+?)\s+is\s+(?:a\s+)?(?:finite(?:\s+set)?|infinite(?:\s+set)?)$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        if set_term is not None:
            descriptor = re.search(r"\bis\s+(.*)$", s, flags=re.I).group(1).lower()
            predicate = "Infinite" if descriptor.startswith("infinite") else "Finite"
            return SurfaceExpression("core", fl.AtomicFormula(predicate, [set_term]), text)

    cardinality_match = re.fullmatch(
        r"(.+?)\s+(?:has\s+(?:cardinality|size)\s+(\d+)|has\s+(\d+)\s+elements)",
        s,
        flags=re.I,
    )
    if cardinality_match:
        set_text, cardinality_a, cardinality_b = cardinality_match.groups()
        set_term = try_parse_set_term(set_text.strip(), bound_vars)
        if set_term is not None:
            number = int(cardinality_a if cardinality_a is not None else cardinality_b)
            return SurfaceExpression(
                "core",
                fl.AtomicFormula("Cardinality", [set_term, _cardinality_term(number)]),
                text,
            )

    m = re.match(
        r"^([A-Za-z_][A-Za-z0-9_]*)\s+is\s+(?:a\s+)?bijection\s+from\s+"
        r"([A-Za-z_][A-Za-z0-9_]*)\s+to\s+([A-Za-z_][A-Za-z0-9_]*)$",
        s,
        flags=re.I,
    )
    if m and not any(_is_function_word(name) for name in m.groups()):
        function_name, source_name, target_name = m.groups()
        return SurfaceExpression(
            "core",
            fl.AtomicFormula("Bijection", [
                tl.ConstantTerm(function_name, function_name),
                tl.ConstantTerm(source_name, source_name),
                tl.ConstantTerm(target_name, target_name),
            ]),
            text,
        )

    m = re.match(r"^(.+?)\s+has\s+an?\s+element$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        if set_term is not None:
            used_names = set(bound_vars or ()) | fl.term_names(set_term)
            witness = fresh_generated_variable_name(
                used_names, "__element_witness", _ELEMENT_NAME_CANDIDATES
            )
            return SurfaceExpression(
                "core", fl.Exists(witness, membership_formula(tl.VariableTerm(witness), set_term)), text
            )

    m = re.match(r"^(.+?)\s+does\s+not\s+belong\s+to\s+(.+)$", s, flags=re.I)
    if m:
        element = try_parse_set_term(m.group(1), bound_vars)
        set_term = try_parse_set_term(m.group(2), bound_vars)
        if element is not None and set_term is not None:
            return SurfaceExpression("core", fl.Not(membership_formula(element, set_term)), text)

    m = re.match(r"^(.+?)\s+does\s+not\s+contain\s+(.+)$", s, flags=re.I)
    if m:
        set_term = try_parse_set_term(m.group(1), bound_vars)
        element = try_parse_set_term(m.group(2), bound_vars)
        if element is not None and set_term is not None:
            return SurfaceExpression("core", fl.Not(membership_formula(element, set_term)), text)

    m = re.match(r"^(.+?)\s+is\s+an?\s+element\s+of\s+(.+)$", s, flags=re.I)
    if m:
        element = try_parse_set_term(m.group(1), bound_vars)
        set_term = try_parse_set_term(m.group(2), bound_vars)
        if element is not None and set_term is not None:
            return SurfaceExpression("core", membership_formula(element, set_term), text)

    m = re.match(r"^(.+?)\s+is\s+not\s+in\s+(.+)$", s, flags=re.I)
    if m:
        element = try_parse_set_term(m.group(1), bound_vars)
        set_term = try_parse_set_term(m.group(2), bound_vars)
        if element is not None and set_term is not None:
            return SurfaceExpression("core", fl.Not(membership_formula(element, set_term)), text)

    m = re.match(r"^(.+?)\s+is\s+in\s+(.+)$", s, flags=re.I)
    if m:
        element = try_parse_set_term(m.group(1), bound_vars)
        set_term = try_parse_set_term(m.group(2), bound_vars)
        if element is not None and set_term is not None:
            return SurfaceExpression("core", membership_formula(element, set_term), text)

    return None


_BOUNDED_QUANTIFIER_NAME = r"[A-Za-z_][A-Za-z0-9_]*"

_BOUNDED_QUANTIFIER_SPAN_RE = re.compile(
    rf"(?<![\w.])(?:for\s+all|for\s+every|forall|there\s+exists|exists)\s+"
    rf"{_BOUNDED_QUANTIFIER_NAME}\s+in\s+[^,]+(?:,|\s+we\s+have\s+|\s+such\s+that\s+).*$",
    flags=re.I,
)


_BOUNDED_QUANTIFIER_OPENER_RE = re.compile(
    r"\b(?:for\s+all|for\s+every|forall|there\s+exists|exists)\s+",
    flags=re.I,
)


def find_bounded_quantifier_spans(text: str) -> List[Tuple[int, int]]:
    """Protect bounded quantifiers embedded in larger formulas."""
    openers = list(_BOUNDED_QUANTIFIER_OPENER_RE.finditer(text))
    if not openers:
        return []

    scan = formula_text_scan(text)
    depths = scan.bracket_depths
    then_positions = scan.top_level_then_positions
    spans = []
    for match in openers:
        start = match.start()
        if start > 0 and depths[start] != 0:
            continue
        next_then = bisect_left(then_positions, match.end())
        end = then_positions[next_then] if next_then < len(then_positions) else len(text)
        if next_then < len(then_positions):
            # A comma before the enclosing "then" belongs to the
            # conditional syntax, not to the bounded quantifier's body.
            boundary = end
            while boundary > start and text[boundary - 1].isspace():
                boundary -= 1
            if boundary > start and text[boundary - 1] == ",":
                boundary -= 1
                while boundary > start and text[boundary - 1].isspace():
                    boundary -= 1
            end = boundary
        candidate = text[start:end]
        if _BOUNDED_QUANTIFIER_SPAN_RE.fullmatch(candidate.strip()):
            spans.append((start, end))
    return spans


def _parse_bounded_quantifier(text: str, bound_vars: set) -> Optional[fl.Formula]:
    """Parse set-bounded quantifiers into ordinary first-order logic."""
    s = re.sub(r"\s+", " ", text.strip().rstrip(".")).strip()

    def bounded_source(source_text):
        source_text = source_text.strip()
        # J36's general term parser accepts ordinary function applications
        # in membership/subset phrases. Keep the existing bounded-quantifier
        # grammar unchanged: it does not accept an applied symbol as a range.
        pair = re.fullmatch(
            r"(?:ordered\s+)?pair\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s*,\s*[A-Za-z_][A-Za-z0-9_]*\s*\)",
            source_text,
            flags=re.I,
        )
        if pair is None and re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s*\(", source_text):
            return None
        return try_parse_set_term(source_text, bound_vars)

    forall = re.fullmatch(
        rf"(?:for\s+all|for\s+every|forall)\s+({_BOUNDED_QUANTIFIER_NAME})\s+in\s+(.+?)"
        rf"\s*(?:,\s*|we\s+have\s+)(.+)",
        s, flags=re.I,
    )
    if forall:
        variable, source_text, body_text = forall.groups()
        source = bounded_source(source_text)
        if source is None:
            return None
        import SyLoPy.source.ProofParser as pp
        body = pp.parse_formula(body_text.strip(), bound_vars | {variable})
        binder = variable
        if variable in bound_vars:
            # The range set is parsed outside this binder, but the body is
            # inside it. Use a fresh internal name so a same-named outer
            # variable in the range set remains free relative to this quantifier.
            used_names = set(bound_vars) | fl.formula_names(body) | fl.term_names(source)
            binder = fresh_generated_variable_name(used_names, f"__bounded_{variable}")
            body = fl.substitute_in_formula(body, variable, tl.VariableTerm(binder))
        return fl.ForAll(binder, fl.Implies(
            membership_formula(tl.VariableTerm(binder), source), body))

    exists = re.fullmatch(
        rf"(?:there\s+exists|exists)\s+({_BOUNDED_QUANTIFIER_NAME})\s+in\s+(.+?)"
        rf"\s*(?:,\s*|such\s+that\s+)(.+)",
        s, flags=re.I,
    )
    if exists:
        variable, source_text, body_text = exists.groups()
        source = try_parse_set_term(source_text.strip(), bound_vars)
        if source is None:
            return None
        import SyLoPy.source.ProofParser as pp
        body = pp.parse_formula(body_text.strip(), bound_vars | {variable})
        binder = variable
        if variable in bound_vars:
            used_names = set(bound_vars) | fl.formula_names(body) | fl.term_names(source)
            binder = fresh_generated_variable_name(used_names, f"__bounded_{variable}")
            body = fl.substitute_in_formula(body, variable, tl.VariableTerm(binder))
        return fl.Exists(binder, fl.And(
            membership_formula(tl.VariableTerm(binder), source), body))

    return None

def parse_set_formula(text: str, bound_vars: Optional[set] = None) -> Optional[fl.Formula]:
    """Public convenience parser for set expressions.

    Subset notation is returned in its definitionally expanded core form.
    """

    expression = try_parse_set_expression(text, bound_vars or set())
    if expression is not None:
        if expression.kind == "core":
            return expression.value
        if expression.kind == "subset":
            left, right = expression.value
            return subset_formula(left, right)
    return _parse_bounded_quantifier(text, bound_vars or set())


class EmptySetPropertyRule(pl.InferenceRule):
    """No object belongs to the empty set."""

    name = "EmptySetProperty"
    premise_arity = 0

    def applies(self, candidates, phi) -> bool:
        if candidates or not isinstance(phi, fl.Not):
            return False
        atom = phi.sub
        return (
            isinstance(atom, fl.AtomicFormula)
            and atom.predicate == MEMBERSHIP_SYMBOL
            and len(atom.args) == 2
            and pl._ast_eq(atom.args[1], EMPTY_SET)
        )

    def explain_in_context(self, candidates, phi, context):
        if candidates:
            return "EmptySetProperty takes no cited premises."
        if not isinstance(phi, fl.Not):
            return "EmptySetProperty must conclude nonmembership, not membership."
        atom = phi.sub
        if not (isinstance(atom, fl.AtomicFormula)
                and atom.predicate == MEMBERSHIP_SYMBOL and len(atom.args) == 2):
            return "EmptySetProperty must negate an In(element, set) atom."
        if not pl._ast_eq(atom.args[1], EMPTY_SET):
            return "the target must be nonmembership in the empty set"
        return None


def match_membership_characterization(formula: fl.Formula) -> Optional[Tuple[str, tl.Term, fl.Formula]]:
    """Recognize `forall u, (In(u, S) <-> P(u))` (either side of the
    biconditional may carry the membership atom) and return `(u, S, P)`.

    Purely structural: this says what the formula *looks like*, and makes
    no judgment about what may be inferred from it -- that stays with
    `SetPropertyRule`. It rejects a formula whose set term `S` mentions the
    bound variable `u` itself, since then "u in S" is not a statement about
    one fixed set.
    """
    if not isinstance(formula, fl.ForAll) or not isinstance(formula.body, fl.Iff):
        return None
    var, iff = formula.var, formula.body
    for membership_side, property_side in ((iff.left, iff.right), (iff.right, iff.left)):
        parts = membership_parts(membership_side)
        if parts is None:
            continue
        element, set_term = parts
        if not pl._ast_eq(element, tl.VariableTerm(var)):
            continue
        if var in fl.term_free_variables(set_term):
            continue
        return var, set_term, property_side
    return None


def _orientations(formula: fl.Formula):
    """`formula`, and also its mirror image when it is an equality: `s = t`
    and `t = s` say the same thing, so an equality may be written either way
    round (as `LeibnizSubstitutionRule` already allows)."""
    yield formula
    if isinstance(formula, fl.Equals):
        yield fl.Equals(formula.right, formula.left)


class SetPropertyRule(pl.InferenceRule):
    """General `Set property`: use a set's defining membership property.

    Cites two lines: a membership characterization
    `forall u, (In(u, S) <-> P(u))`, and an instance of one side of it for
    a particular term `t`. The conclusion is the matching instance of the
    other side. All four directions are accepted, positive and negated::

        In(t, S)      =>  P(t)          P(t)      =>  In(t, S)
        not In(t, S)  =>  not P(t)      not P(t)  =>  not In(t, S)

    Example (the characterization of a pair set, then reasoning about an
    arbitrary x)::

        1. forall u, (In(u, Y) iff (u = a or u = b)). (...)
        2. In(x, Y). (...)
        3. x = a or x = b. (Set property from 1, 2)

    The rule knows nothing about *which* set it is -- the empty set,
    a pair, a union, a power set all work alike; only the cited
    characterization matters. Like `UniversalModusPonensRule`, it bundles
    steps already derivable from Universal Instantiation and Biconditional
    Elimination, so the kernel gains no new logical power. The citation
    order is free: the rule recognizes the characterization wherever it
    appears among the two cited lines.

    One more case: when the property is a disjunction, a cited line that is
    one of its disjuncts gives membership (Disjunction Introduction, then the
    biconditional), and nonmembership gives the negated disjunct::

        1. forall u, (In(u, Y) iff (u = a or u = b)). (...)
        2. x = a. (...)
        3. In(x, Y). (Set property from 1, 2)

    That case runs one way. Membership does not say which disjunct holds,
    and `not x = a` does not exclude `x = b`, so `In(x, Y)` does not give
    `x = a`, and `not x = a` does not give `not In(x, Y)`.

    A line that is just an equality may be written either way round, whether
    it is cited or concluded, positive or negated, and whether it matches a
    disjunct of the property or the whole property. `a = x` does what
    `x = a` does::

        3. a = x. (...)
        4. In(x, Y). (Set property from 1, 3)

    The mirror image is the same statement, so this adds no inference and
    leaves the one-way case one-way. An equality inside a larger formula is
    not turned round; it must match as written.
    """

    name = "SetProperty"
    premise_arity = 2

    def applies(self, candidates, phi) -> bool:
        if len(candidates) != 2 or not all(isinstance(c, fl.Formula) for c in candidates):
            return False
        for characterization, instance in (candidates, candidates[::-1]):
            if self._derives(characterization, instance, phi):
                return True
        return False

    @staticmethod
    def _derives(characterization, instance, phi) -> bool:
        matched = match_membership_characterization(characterization)
        if matched is None:
            return False
        var, set_term, prop = matched
        # Peel matching negations off both sides (nonmembership <-> negated
        # property). An odd number of them reverses the direction of the
        # one-way case below.
        negated = False
        while isinstance(instance, fl.Not) and isinstance(phi, fl.Not):
            instance, phi = instance.sub, phi.sub
            negated = not negated
        # One of instance/phi must be the membership atom; the other is the property instance.
        for membership_is_conclusion in (False, True):
            membership, other = (phi, instance) if membership_is_conclusion else (instance, phi)
            parts = membership_parts(membership)
            if parts is None:
                continue
            element, member_of = parts
            if not pl._ast_eq(member_of, set_term):
                continue
            for oriented in _orientations(other):
                matcher = pl.FormulaMatcher(var)
                if matcher.match_formula(prop, oriented):
                    bound_to = matcher.mapping.get(var)
                    if bound_to is None or pl._ast_eq(bound_to, element):
                        # If P does not mention u, the match is vacuous; the
                        # instance must still agree exactly with P.
                        return True

            # Equality can supply one disjunct of the membership property.
            # From A (one disjunct of A or B), Disjunction Introduction gives
            # the full property instance, which the biconditional turns into
            # membership. Do not generalize this to conjunctions or arbitrary
            # subformulas: one true conjunct/subformula does not establish a
            # whole defining property.
            #
            # This runs one way only. A disjunct gives membership, and so
            # nonmembership gives the negated disjunct. Membership does not
            # say *which* disjunct holds, and a negated disjunct does not rule
            # out the others, so those directions are not derived. (The
            # whole-property match above is an equivalence: both ways.)
            if isinstance(prop, fl.Or) and membership_is_conclusion != negated:
                for disjunct in prop.disjuncts:
                    for oriented in _orientations(other):
                        disjunct_matcher = pl.FormulaMatcher(var)
                        if not disjunct_matcher.match_formula(disjunct, oriented):
                            continue
                        bound_to = disjunct_matcher.mapping.get(var)
                        if bound_to is None or pl._ast_eq(bound_to, element):
                            return True
        return False

    def explain_in_context(self, candidates, phi, context):
        if len(candidates) != 2 or not all(isinstance(c, fl.Formula) for c in candidates):
            return "SetProperty requires two cited formulas."
        matched_chars = [
            (candidate, match_membership_characterization(candidate))
            for candidate in candidates
        ]
        matched_chars = [(candidate, matched) for candidate, matched in matched_chars if matched]
        if not matched_chars:
            for candidate in candidates:
                if (isinstance(candidate, fl.ForAll)
                        and isinstance(candidate.body, fl.Implies)):
                    implication = candidate.body
                    parts = membership_parts(implication.antecedent)
                    if parts is not None:
                        return "the membership characterization must be a biconditional, not a one-way conditional"
            return "a cited line must characterize membership in a fixed set by a universal biconditional"

        for _characterization, (var, set_term, prop) in matched_chars:
            # A membership atom anywhere among the cited/target formulas must
            # refer to the same set named by the characterization.
            membership_locations = []
            for candidate in candidates:
                membership_locations.append(membership_parts(candidate))
            membership_locations.append(membership_parts(phi))
            for parts in membership_locations:
                if parts is not None and not pl._ast_eq(parts[1], set_term):
                    return "the membership instance must refer to the set named by its characterization"

            # Determine which side is the membership instance and test the
            # same-element and one-way-disjunction boundaries explicitly.
            for membership_is_conclusion in (False, True):
                membership, other = (phi, candidates[0]) if membership_is_conclusion else (candidates[0], phi)
                # Consider either citation order, without depending on it.
                for candidate in candidates:
                    if candidate is not _characterization:
                        membership, other = (
                            (phi, candidate) if membership_is_conclusion
                            else (candidate, phi)
                        )
                        parts = membership_parts(membership)
                        if parts is None or not pl._ast_eq(parts[1], set_term):
                            continue
                        element = parts[0]
                        for oriented in _orientations(other):
                            matcher = pl.FormulaMatcher(var)
                            if matcher.match_formula(prop, oriented):
                                bound_to = matcher.mapping.get(var)
                                if bound_to is not None and not pl._ast_eq(bound_to, element):
                                    return "the property instance must use the same element as the membership atom"
                            if isinstance(prop, fl.Or):
                                for disjunct in prop.disjuncts:
                                    disjunct_matcher = pl.FormulaMatcher(var)
                                    if not disjunct_matcher.match_formula(disjunct, oriented):
                                        continue
                                    bound_to = disjunct_matcher.mapping.get(var)
                                    if bound_to is not None and not pl._ast_eq(bound_to, element):
                                        return "a property disjunct must use the same element as the membership atom"
                                    allowed = membership_is_conclusion != (
                                        isinstance(other, fl.Not) and isinstance(phi, fl.Not)
                                    )
                                    if not allowed:
                                        return "membership alone does not identify one disjunct of a disjunctive property"
                        if isinstance(prop, fl.Or):
                            return "a disjunct may establish membership, but membership alone cannot establish that disjunct"
        return "the cited instance must match the full defining property or a permitted disjunct in the allowed direction"


def _extract_subset_operands(formula: fl.Formula) -> Optional[Tuple[tl.Term, tl.Term]]:
    """If `formula` has exactly the shape `subset_formula` produces --
    `forall v, (In(v, A) -> In(v, B))` -- return `(A, B)`; otherwise `None`.

    Used by `SetEqualityRule` to recognize two subset facts as being about
    the same pair of sets in opposite directions, without caring how each
    one was derived (elaborated from "Subset proof below" sugar, cited
    from a promoted theorem, or built any other way -- only the resulting
    formula's shape matters, matching every other rule in this module).
    """
    if not isinstance(formula, fl.ForAll):
        return None
    body = formula.body
    if not isinstance(body, fl.Implies):
        return None
    antecedent, consequent = body.antecedent, body.consequent
    if not (isinstance(antecedent, fl.AtomicFormula) and antecedent.predicate == MEMBERSHIP_SYMBOL
            and len(antecedent.args) == 2):
        return None
    if not (isinstance(consequent, fl.AtomicFormula) and consequent.predicate == MEMBERSHIP_SYMBOL
            and len(consequent.args) == 2):
        return None
    bound = tl.VariableTerm(formula.var)
    if not (pl._ast_eq(antecedent.args[0], bound) and pl._ast_eq(consequent.args[0], bound)):
        return None
    return antecedent.args[1], consequent.args[1]


class SetEqualityRule(pl.InferenceRule):
    """Set Extensionality's antisymmetry direction: from `X subset Y` and
    `Y subset X` (cited in either order), infer `X = Y` -- a `Formula
    Logic.Equals` between the two *set terms* themselves, not a
    biconditional of formulas the way `BiconditionalIntroductionRule`
    combines two conditionals.

    Example::

        1.2. X is a subset of the empty set. (Subset proof below) ...
        1.3. The empty set is a subset of X. (The empty set subset theorem)
        1.4. X equals the empty set. (Set Equality from 1.2, 1.3)
    """
    name = "SetEquality"
    premise_arity = 2

    def applies(self, candidates: list, phi: fl.Formula) -> bool:
        if len(candidates) != 2 or not isinstance(phi, fl.Equals):
            return False
        first, second = _extract_subset_operands(candidates[0]), _extract_subset_operands(candidates[1])
        if first is None or second is None:
            return False
        (a1, b1), (a2, b2) = first, second
        if not (pl._ast_eq(a1, b2) and pl._ast_eq(b1, a2)):
            return False
        return (pl._ast_eq(phi.left, a1) and pl._ast_eq(phi.right, b1)) or \
               (pl._ast_eq(phi.left, b1) and pl._ast_eq(phi.right, a1))

    def explain_in_context(self, candidates, phi, context):
        if not isinstance(phi, fl.Equals):
            return "SetEquality must conclude equality of the two set terms."
        if len(candidates) != 2:
            return "SetEquality requires both subset directions."
        first = _extract_subset_operands(candidates[0]) if isinstance(candidates[0], fl.Formula) else None
        second = _extract_subset_operands(candidates[1]) if isinstance(candidates[1], fl.Formula) else None
        if first is None or second is None:
            return "both cited premises must be subset facts of the form forall u, (In(u, A) -> In(u, B))"
        (a1, b1), (a2, b2) = first, second
        if pl._ast_eq(a1, a2) or pl._ast_eq(b1, b2):
            return "the two subset facts must point in opposite directions"
        if not (pl._ast_eq(a1, b2) and pl._ast_eq(b1, a2)):
            return "the inclusions must concern the same two sets in opposite directions"
        if not ((pl._ast_eq(phi.left, a1) and pl._ast_eq(phi.right, b1))
                or (pl._ast_eq(phi.left, b1) and pl._ast_eq(phi.right, a1))):
            return "the conclusion must equate exactly the two sets in the cited inclusions"
        return None


def _parse_subset_assumption(text: str) -> Optional[Tuple[str, tl.Term]]:
    """Return ``(witness_name, left_set)`` for natural subset assumptions."""

    s = re.sub(r"\s+", " ", text.strip().rstrip(".")).strip()
    patterns = [
        r"^let\s+([A-Za-z_][A-Za-z0-9_]*)\s+(?:be\s+)?in\s+(.+)$",
        r"^suppose\s+([A-Za-z_][A-Za-z0-9_]*)\s+is\s+in\s+(.+)$",
        r"^let\s+([A-Za-z_][A-Za-z0-9_]*)\s+be\s+arbitrary\s*,?\s+and\s+suppose\s+(?:\1\s+)?is\s+in\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.match(pattern, s, flags=re.I)
        if match:
            witness = match.group(1)
            set_text = match.group(2)
            set_term = try_parse_set_term(set_text, set())
            if set_term is not None:
                return witness, set_term
    return None


def elaborate_subset_proof(line: SurfaceLine, context):
    """Elaborate ``(Subset proof below)`` to core natural deduction.

    Surface form::

        2. S is a subset of T. (Subset proof below)
         2.1. Let a in S. (Assumption for subset proof)
         ...
         2.n. a is in T. (...)

    Core form::

        2. forall x, In(x,S) -> In(x,T). (UG from subproof below)
          2.__arbitrary. a. (Arbitrary)
          2.__conditional. In(a,S) -> In(a,T).
              (Conditional Introduction from subproof below)
              [the user's 2.1 ... 2.n subproof]
    """

    if "subset proof below" not in line.justification_text.lower():
        return None

    expression = context.parse_surface_expression(line.formula_text)
    if expression.kind != "subset":
        raise ElaborationError(
            "'Subset proof below' requires a conclusion of the form "
            "'S is a subset of T'",
            line.span,
        )
    if len(line.subproofs) != 1:
        raise ElaborationError(
            "a subset proof requires exactly one subproof immediately below it",
            line.span,
        )

    left, right = expression.value
    surface_subproof = line.subproofs[0]
    if not surface_subproof.entries or not isinstance(surface_subproof.entries[0], SurfaceLine):
        raise ElaborationError(
            "a subset proof must begin by introducing an arbitrary object in the left-hand set",
            surface_subproof.span,
        )

    first = surface_subproof.entries[0]
    assumption_info = _parse_subset_assumption(first.formula_text)
    if assumption_info is None:
        raise ElaborationError(
            "a subset proof must begin with wording such as "
            "'Let a in S' or 'Suppose a is in S'",
            first.span,
        )
    witness_name, assumed_set = assumption_info
    if not pl._ast_eq(assumed_set, left):
        raise ElaborationError(
            "the opening assumption of a subset proof must put the arbitrary "
            "object in the left-hand set",
            first.span,
        )

    witness = tl.ConstantTerm(witness_name, witness_name)
    assumption = membership_formula(witness, left)
    target = membership_formula(witness, right)

    body = []
    context.register_origin(first.label, first.span, "subset-proof assumption")
    body.append((first.label, assumption, ("assume",)))
    for entry in surface_subproof.entries[1:]:
        body.append(context.elaborate_entry(entry))

    if len(body) == 1:
        raise ElaborationError(
            "a subset proof must derive membership in the right-hand set",
            line.span,
        )

    last_formula = context.core_formula_of(body[-1])
    if last_formula is None or not pl._ast_eq(last_formula, target):
        last_span = getattr(surface_subproof.entries[-1], "span", line.span)
        raise ElaborationError(
            f"a subset proof must conclude that {witness_name} is in "
            f"{context.display_term(right)}",
            last_span,
        )

    label_base = line.label or f"source_{line.span.start_line}"
    arbitrary_label = f"{label_base}.__arbitrary"
    conditional_label = f"{label_base}.__conditional"

    context.register_origin(
        arbitrary_label, line.span, "subset proof: arbitrary-object introduction", synthetic=True
    )
    context.register_origin(
        conditional_label, line.span, "subset proof: conditional introduction", synthetic=True
    )
    context.register_origin(line.label, line.span, "subset proof")

    flag = fl.AtomicFormula(witness_name, [])
    conditional = fl.Implies(assumption, target)
    generalized = subset_formula(left, right)

    outer_subproof = [
        (arbitrary_label, flag, ("arbitrary",)),
        (
            conditional_label,
            conditional,
            ("rule_below", pl.ConditionalIntroductionRule()),
            body,
        ),
    ]
    return (
        line.label,
        generalized,
        ("rule_below", pl.UniversalGeneralizationRule()),
        outer_subproof,
    )


# --- Definitions of the declared set operations ------------------------------
#
# `Union`, `Intersection` and `PowerSet` are declared function symbols
# (`SET_DECLARATIONS`), and a declaration says nothing about what a symbol means:
# `Union(A, B)` is, to the kernel, some object. A definition gives it its meaning,
# and what it does is what a definition does in mathematics: it checks that the
# thing exists, names it, and adds no axiom.
#
# A set has a defining property, and its members are the objects that satisfy it.
# So `Union(A, B)` is the set whose property is "is in A or is in B", and the
# definition is the sentence that says so:
#
#     Definition of union          u in A union B  iff  u in A or u in B
#     Definition of intersection   u in A inter B  iff  u in A and u in B
#     Definition of power set      u in P(A)       iff  u is a subset of A
#
# So `x is in A union B` is a statement of its own, the atom `In(x, Union(A, B))`:
# that x has the property that defines the set, which is the statement that it is
# a member of the set. That it is the disjunction `x is in A or x is in B` is what
# the definition says, and a proof cites it (`Definition of union`) to get from the
# one to the other.
#
# A definition adds no axiom. It names a set whose existence is already settled and
# says so, and the facility checks that it is: the evidence for each definition is
# either an axiom of this theory that asserts the existence (Separation gives the
# intersection of two sets, Power Set the power set: `ByRule`) or a proof from the
# axioms (the union of two sets needs Pairing and Union: `ByProof`). Extensionality
# gives that exactly one set has the members, so the name is for one set. A property
# that no set bounds -- "the objects that are not members of A" -- names no set,
# because nothing says there is one, and so it can be defined as a property
# (a predicate) but not as a set.
#
# This is a set theory case of a general facility, not a mechanism of its own
# (`Definitions.py`): `set_definition` only says what is particular to a set, that
# the sentence is about membership. What has to be shown -- that a set has exactly
# those members -- the facility reads off the sentence.

def set_definition(title: str, symbol: str, parameters: Tuple[str, ...], defining_property: fl.Formula,
                   evidence: Evidence, element: str = "u") -> Definition:
    """The definition of the set `symbol(parameters)` by the property of its members.

    `defining_property` is the property an object `element` has to be a member,
    in terms of `element` and `parameters` (variables). The definition is the
    sentence ``In(element, symbol(parameters)) iff defining_property``, and what it
    must show -- the facility reads it off the sentence -- is that some set has
    exactly the objects with the property as its members:
    ``exists Y, forall element, (In(element, Y) iff defining_property)``.
    `evidence` shows it.
    """
    member = tl.VariableTerm(element)
    named_set = tl.FunctionTerm(symbol, [tl.VariableTerm(name) for name in parameters])
    return Definition(
        title=title,
        symbol=symbol,
        variables=(element, *parameters),
        definiendum=membership_formula(member, named_set),
        definiens=defining_property,
        evidence=evidence,
        type_name="set operation",
    )


# The proof that two sets have a union, from Pairing and Union: the evidence for
# the definition of union. It is also proof 2 of tests/setTheoryProofs/
# set_operation_foundations.txt (a test pins that the two are the same proof).
UNION_EXISTENCE_PROOF = """\
1. A and B are sets. (Declaration)
2. Exists P, forall u, (In(u, P) iff (u = A or u = B)). (Axiom of pairing)
3. Let P be such a set. (Existence from 2)
4. Exists Y, forall u, (In(u, Y) iff (exists v, (In(v, P) and In(u, v)))). (Axiom of union)
5. Let Y be such a set. (Existence from 4)
6. A = A. (Reflexivity)
7. A = A or A = B. (Disjunction Introduction from 6)
8. In(A, P). (Set property from 3, 7)
9. B = B. (Reflexivity)
10. B = A or B = B. (Disjunction Introduction from 9)
11. In(B, P). (Set property from 3, 10)
12. forall x, (In(x, Y) iff (In(x, A) or In(x, B))). (Universal Generalization from subproof below)
begin subproof
 12.0. let c be arbitrary. (Arbitrary)
 12.1. In(c, Y) -> (In(c, A) or In(c, B)). (Conditional Introduction from subproof below)
  12.1.1. In(c, Y). (Assumption for Conditional Introduction)
  12.1.2. Exists v, (In(v, P) and In(c, v)). (Set property, 5, 12.1.1)
  12.1.3. Let v be an object. (Declare)
  12.1.4. In(c, A) or In(c, B). (Existential Elimination from 12.1.2, subproof below)
  begin subproof
   12.1.4.1. In(v, P) and In(c, v). (Assumption for Existential Elimination)
   12.1.4.2. In(v, P). (Conjunction Elimination from 12.1.4.1)
   12.1.4.3. In(c, v). (Conjunction Elimination from 12.1.4.1)
   12.1.4.4. v = A or v = B. (Set property, 3, 12.1.4.2)
   12.1.4.5. In(c, A) or In(c, B). (Proof by Cases from 12.1.4.4, subproofs below)
   begin subproof
    12.1.4.5.1. v = A. (Case)
    12.1.4.5.2. In(c, A). (Substitution from 12.1.4.5.1, 12.1.4.3)
    12.1.4.5.3. In(c, A) or In(c, B). (Disjunction Introduction from 12.1.4.5.2)
   end subproof
   begin subproof
    12.1.4.5.1. v = B. (Case)
    12.1.4.5.2. In(c, B). (Substitution from 12.1.4.5.1, 12.1.4.3)
    12.1.4.5.3. In(c, A) or In(c, B). (Disjunction Introduction from 12.1.4.5.2)
   end subproof
  end subproof
 12.2. (In(c, A) or In(c, B)) -> In(c, Y). (Conditional Introduction from subproof below)
  12.2.1. In(c, A) or In(c, B). (Assumption for Conditional Introduction)
  12.2.2. In(c, Y). (Proof by Cases from 12.2.1, subproofs below)
  begin subproof
   12.2.2.1. In(c, A). (Case)
   12.2.2.2. In(A, P) and In(c, A). (Conjunction Introduction from 8, 12.2.2.1)
   12.2.2.3. Exists v, (In(v, P) and In(c, v)). (Existential Introduction from 12.2.2.2)
   12.2.2.4. In(c, Y). (Set property, 5, 12.2.2.3)
  end subproof
  begin subproof
   12.2.2.1. In(c, B). (Case)
   12.2.2.2. In(B, P) and In(c, B). (Conjunction Introduction from 11, 12.2.2.1)
   12.2.2.3. Exists v, (In(v, P) and In(c, v)). (Existential Introduction from 12.2.2.2)
   12.2.2.4. In(c, Y). (Set property, 5, 12.2.2.3)
  end subproof
 12.3. In(c, Y) iff (In(c, A) or In(c, B)). (Biconditional Introduction from 12.1, 12.2)
end subproof
13. Exists U, forall x, (In(x, U) iff (In(x, A) or In(x, B))). (Existential Introduction from 12)
"""

_MEMBER = tl.VariableTerm("u")

_A = tl.VariableTerm("A")

_B = tl.VariableTerm("B")

UNION_DEFINITION = set_definition(
    "Definition of union", "Union", ("A", "B"),
    fl.Or(membership_formula(_MEMBER, _A), membership_formula(_MEMBER, _B)),
    ByProof(UNION_EXISTENCE_PROOF),
)

INTERSECTION_DEFINITION = set_definition(
    "Definition of intersection", "Intersection", ("A", "B"),
    fl.And(membership_formula(_MEMBER, _A), membership_formula(_MEMBER, _B)),
    ByRule(SeparationSchemaRule()),
)

POWER_SET_DEFINITION = set_definition(
    "Definition of power set", "PowerSet", ("A",),
    subset_formula(_MEMBER, _A, "w"),
    ByRule(PowerSetAxiomRule()),
)

SET_DEFINITIONS = [UNION_DEFINITION, INTERSECTION_DEFINITION, POWER_SET_DEFINITION]

# `CartesianProduct` and `Pair` are declared and not defined: the ordered pair is
# `{{a}, {a, b}}` and the product is a set of them, and neither can be defined
# until a singleton and a pair set are terms (see todos.txt).

SET_DEFINITION_RULES = definition_rules(SET_DEFINITIONS, lambda: NAIVE_SET_THEORY_ENVIRONMENT)


def elaborate_pairing_witness(entry: SurfaceLine, context) -> Optional[tuple]:
    """Elaborate direct Pairing witness syntax.

    The ordinary natural-existential parser already turns
    there is a set Y = {a, b}
    into Exists Y, P(Y), where P is the membership characterization of the
    displayed set. This elaborator names Y as an ordinary scoped declaration
    and lowers the citation to P(Y), so later Set property steps can use it
    directly.
    """
    if entry.justification_text.strip().lower() != "axiom of pairing":
        return None

    # Keep the existing symbolic existential citation form intact. Direct
    # witness introduction is specifically the natural-language form beginning
    # with "there is" or "there exists".
    surface = entry.formula_text.strip()
    if not re.match(r"^there\s+(?:is|exists)\b", surface, re.I):
        return None

    try:
        parsed = context.parse_core_formula(entry.formula_text)
    except (TypeError, ValueError) as exc:
        raise ElaborationError(str(exc), entry.span) from exc

    if not isinstance(parsed, fl.Exists):
        raise ElaborationError(
            "'Axiom of pairing' witness syntax must introduce an existentially named set, "
            "for example 'There is a set Y = {a, b}'",
            entry.span,
        )

    witness_name = parsed.var
    if context.lookup_declaration(witness_name) is not None:
        raise ElaborationError(
            f"pairing witness '{witness_name}' is already declared in this proof or an enclosing scope",
            entry.span,
        )

    declaration = pl.Declaration(
        name=witness_name,
        kind=pl.DeclarationKind.OBJECT,
        type_name="set-theoretic witness",
    )
    witness_term = tl.ConstantTerm(witness_name, witness_name)
    defining_property = fl.substitute_in_formula(parsed.body, parsed.var, witness_term)

    rule = PairingAxiomRule(witness_name=witness_name)
    if not rule.applies([], defining_property):
        raise ElaborationError(
            "'Axiom of pairing' witness syntax must describe a set containing exactly two terms, "
            "for example 'There is a set Y = {a, b}'",
            entry.span,
        )

    context.register_declaration(declaration, entry.span)
    context.register_origin(entry.label, entry.span)
    # The line cites this exact rule, so the proof must register it: a rule is
    # authorized by its configuration, not by sharing a class with the generic
    # `PairingAxiomRule()` the theory registers (`InferenceRule.same_configuration`).
    context.add_extra_rule(rule)
    return (entry.label, defining_property, ("rule", rule, [], [declaration]))


class SymbolicSetPropertyDeclarationRecipe:
    """Lower ``Let Y be a set with defining property P`` into a set
    declaration plus the corresponding universal membership biconditional."""

    name = "symbolic set defining property"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        match = re.fullmatch(
            r"(?:an?\s+|the\s+)?set(?:s)?(?:\s+with)?\s+defining\s+"
            r"propert(?:y|ies)\s+([A-Za-z_][A-Za-z0-9_]*)",
            clause.descriptor,
            flags=re.I,
        )
        if match is None:
            return None

        property_name = match.group(1)
        is_declared = getattr(clause, "is_declared", None)
        if is_declared is None or not is_declared(property_name):
            raise ValueError(
                f"defining property '{property_name}' has not been declared"
            )

        declarations = []
        formulas = []
        used_names = {
            name
            for previous in clauses
            for name in getattr(previous, "names", ())
        }
        used_names.update(getattr(clause, "names", ()) or ())
        for bound_name in ("u", "v", "w", "x", "y", "z"):
            if bound_name not in used_names and bound_name != property_name:
                variable_name = bound_name
                break
        variable = tl.VariableTerm(variable_name)

        for set_name in clause.names:
            declarations.append(pl.Declaration(
                name=set_name,
                kind=pl.DeclarationKind.OBJECT,
                type_name="set",
                metadata=(("defining_property", property_name),),
            ))
            formulas.append(fl.ForAll(
                variable_name,
                fl.Iff(
                    membership_formula(variable, tl.ConstantTerm(set_name, set_name)),
                    fl.AtomicFormula(property_name, [variable]),
                ),
            ))
        return (1, declarations, formulas, [])


SYMBOLIC_SET_PROPERTY_DECLARATION_RECIPE = SymbolicSetPropertyDeclarationRecipe()


class NonemptySetDeclarationRecipe:
    """State that each declared nonempty set has a member."""

    name = "nonempty set"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        if clause.normalized_descriptor not in {"nonempty set", "nonempty sets"}:
            return None

        declarations = []
        formulas = []
        for name in clause.names:
            declarations.append(pl.Declaration(
                name=name,
                kind=pl.DeclarationKind.OBJECT,
                type_name="set",
                metadata=(("nonempty", True),),
            ))
            variable_name = fresh_generated_variable_name({name}, "u")
            member = membership_formula(
                tl.VariableTerm(variable_name),
                tl.ConstantTerm(name, name),
            )
            formulas.append(fl.Exists(variable_name, member))
        return (1, declarations, formulas, [])


NONEMPTY_SET_DECLARATION_RECIPE = NonemptySetDeclarationRecipe()


class FamilyOfSubsetsDeclarationRecipe:
    """State that every member of a family is a subset of its carrier."""

    name = "family of subsets"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        descriptor = re.sub(r"\s+", " ", clause.descriptor.strip())
        match = re.fullmatch(
            r"(?:(?:a|an|the)\s+)?famil(?:y|ies)\s+of\s+subsets\s+of\s+"
            r"([A-Za-z_][A-Za-z0-9_]*)",
            descriptor,
            flags=re.I,
        )
        if match is None:
            return None

        carrier_name = match.group(1)
        previous_names = {
            name
            for previous in clauses[:index]
            for name in getattr(previous, "names", ())
        }
        is_declared = getattr(clause, "is_declared", None)
        if carrier_name not in previous_names and not (
            is_declared is not None and is_declared(carrier_name)
        ):
            family_name = clause.names[0] if clause.names else "family"
            raise ElaborationError(
                f"declaration of '{family_name}' refers to '{carrier_name}', which has "
                "not been declared yet"
            )

        carrier = tl.ConstantTerm(carrier_name, carrier_name)
        declarations = []
        formulas = []
        for name in clause.names:
            family = tl.ConstantTerm(name, name)
            variable_name = fresh_generated_variable_name({name, carrier_name}, "S")
            member = membership_formula(tl.VariableTerm(variable_name), family)
            formulas.append(fl.ForAll(
                variable_name,
                fl.Implies(
                    member,
                    subset_formula(tl.VariableTerm(variable_name), carrier),
                ),
            ))
            declarations.append(pl.Declaration(
                name=name,
                kind=pl.DeclarationKind.OBJECT,
                type_name="set",
            ))
        return (1, declarations, formulas, [])


FAMILY_OF_SUBSETS_DECLARATION_RECIPE = FamilyOfSubsetsDeclarationRecipe()


class PartitionDeclarationRecipe:
    """Declare a partition and lower it to membership facts."""

    name = "partition"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        descriptor = re.sub(r"\s+", " ", clause.descriptor.strip())
        match = re.fullmatch(
            r"(?:(?:a|an|the)\s+)?partition\s+of\s+([A-Za-z_][A-Za-z0-9_]*)",
            descriptor,
            flags=re.I,
        )
        if match is None:
            return None

        carrier_name = match.group(1)
        previous_names = {
            name
            for previous in clauses[:index]
            for name in getattr(previous, "names", ())
        }
        is_declared = getattr(clause, "is_declared", None)
        if carrier_name not in previous_names and not (
            is_declared is not None and is_declared(carrier_name)
        ):
            partition_name = clause.names[0] if clause.names else "partition"
            raise ElaborationError(
                f"declaration of '{partition_name}' refers to '{carrier_name}', which has "
                "not been declared yet"
            )

        declarations = []
        formulas = []
        carrier = tl.ConstantTerm(carrier_name, carrier_name)
        for name in clause.names:
            partition = tl.ConstantTerm(name, name)
            declarations.append(pl.Declaration(
                name=name,
                kind=pl.DeclarationKind.OBJECT,
                type_name="partition",
                metadata=(("carrier", carrier_name),),
            ))

            used = {name, carrier_name}
            block_name = fresh_generated_variable_name(used, "B")
            block = tl.VariableTerm(block_name)
            element_name = fresh_generated_variable_name(used | {block_name}, "x")
            element = tl.VariableTerm(element_name)
            nonempty = fl.Exists(element_name, membership_formula(element, block))
            block_constraint = fl.ForAll(
                block_name,
                fl.Implies(
                    membership_formula(block, partition),
                    fl.And(subset_formula(block, carrier), nonempty),
                ),
            )

            second_block_name = fresh_generated_variable_name(
                used | {block_name}, "C"
            )
            second_block = tl.VariableTerm(second_block_name)
            common_name = fresh_generated_variable_name(
                {name, carrier_name, block_name, second_block_name}, "x"
            )
            common = tl.VariableTerm(common_name)
            pairwise_disjoint = fl.ForAll(
                block_name,
                fl.ForAll(
                    second_block_name,
                    fl.Implies(
                        fl.And(
                            membership_formula(block, partition),
                            membership_formula(second_block, partition),
                            fl.Not(fl.Equals(block, second_block)),
                        ),
                        fl.Not(fl.Exists(
                            common_name,
                            fl.And(
                                membership_formula(common, block),
                                membership_formula(common, second_block),
                            ),
                        )),
                    ),
                ),
            )

            member_name = fresh_generated_variable_name(
                {name, carrier_name, block_name, second_block_name}, "x"
            )
            member = tl.VariableTerm(member_name)
            covering_block = fresh_generated_variable_name(
                {name, carrier_name, block_name, member_name}, "B"
            )
            coverage = fl.ForAll(
                member_name,
                fl.Iff(
                    membership_formula(member, carrier),
                    fl.Exists(
                        covering_block,
                        fl.And(
                            membership_formula(tl.VariableTerm(covering_block), partition),
                            membership_formula(member, tl.VariableTerm(covering_block)),
                        ),
                    ),
                ),
            )
            formulas.extend([block_constraint, pairwise_disjoint, coverage])
        return (1, declarations, formulas, [])


PARTITION_DECLARATION_RECIPE = PartitionDeclarationRecipe()


class SetOfSetsDeclarationRecipe:
    """Declare recursive set-typed objects."""

    name = "set of sets"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        normalized = re.sub(r"\s+", " ", clause.normalized_descriptor).strip().lower()
        recursive_match = re.fullmatch(
            r"sets?(?:\s+of\s+sets?)+(?:\s+of\s+([A-Za-z_][A-Za-z0-9_]*))?",
            normalized,
        )
        if normalized not in {"set of set", "set of sets", "sets of sets"} and recursive_match is None:
            return None

        nesting = len(re.findall(r"\b(?:set|sets)\b", normalized))
        base_type = recursive_match.group(1) if recursive_match is not None else None
        metadata = [("element_type", "set"), ("nesting", nesting)]
        if base_type is not None:
            metadata.append(("base_type", base_type))
        declarations = [
            pl.Declaration(
                name=name,
                kind=pl.DeclarationKind.OBJECT,
                type_name="set",
                metadata=tuple(metadata),
            )
            for name in clause.names
        ]
        return (1, declarations, [], [])


SET_OF_SETS_DECLARATION_RECIPE = SetOfSetsDeclarationRecipe()


class FiniteInfiniteSetDeclarationRecipe:
    """Lower finite/infinite set declarations to ordinary set properties."""

    name = "finite/infinite set"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        descriptor = re.sub(r"\s+", " ", clause.normalized_descriptor).strip().lower()
        descriptor = re.sub(r"^(?:a|an|the)\s+", "", descriptor)
        cardinality_match = re.fullmatch(
            r"(?:finite\s+sets?|sets?)\s+(?:of\s+cardinality|with)\s+(\d+)(?:\s+elements?)?",
            descriptor,
        )
        if cardinality_match:
            number = int(cardinality_match.group(1))
            declarations = [
                pl.Declaration(
                    name=name,
                    kind=pl.DeclarationKind.OBJECT,
                    type_name="set",
                    metadata=(("finite", True), ("cardinality", number)),
                )
                for name in clause.names
            ]
            formulas = []
            for name in clause.names:
                set_term = tl.ConstantTerm(name, name)
                formulas.append(fl.AtomicFormula("Finite", [set_term]))
                formulas.append(fl.AtomicFormula("Cardinality", [set_term, _cardinality_term(number)]))
            return (1, declarations, formulas, [])
        if descriptor in {"finite set", "finite sets"}:
            predicate = "Finite"
        elif descriptor in {"infinite set", "infinite sets"}:
            predicate = "Infinite"
        elif descriptor == "finite":
            predicate = "Finite"
        elif descriptor == "infinite":
            predicate = "Infinite"
        else:
            return None

        declarations = [
            pl.Declaration(
                name=name,
                kind=pl.DeclarationKind.OBJECT,
                type_name="set",
                metadata=((predicate.lower(), True),),
            )
            for name in clause.names
        ]
        formulas = [
            fl.AtomicFormula(
                predicate,
                [tl.ConstantTerm(name, name)],
            )
            for name in clause.names
        ]
        return (1, declarations, formulas, [])


FINITE_INFINITE_SET_DECLARATION_RECIPE = FiniteInfiniteSetDeclarationRecipe()


class BijectionDeclarationRecipe:
    """Lower a typed bijection declaration and assert its set relation."""

    name = "typed bijection"

    def try_match(self, clauses, index):
        if index >= len(clauses):
            return None
        clause = clauses[index]
        domain, codomain = clause.domain, clause.codomain
        if domain is None and codomain is None:
            natural_form = re.fullmatch(
                r"\s*(?:(?:a|an|the)\s+)?bijection\s+from\s+"
                r"([A-Za-z_][A-Za-z0-9_]*)\s+to\s+"
                r"([A-Za-z_][A-Za-z0-9_]*)\s*",
                clause.descriptor,
                re.I,
            )
            if natural_form is None:
                return None
            domain, codomain = natural_form.groups()
        elif domain is None or codomain is None:
            return None
        else:
            descriptor = re.sub(r"\s+", " ", clause.normalized_descriptor).strip().lower()
            descriptor = re.sub(r"^(?:a|an|the)\s+", "", descriptor)
            if descriptor != "bijection" and not descriptor.startswith("bijective"):
                return None

        is_declared = getattr(clause, "is_declared", None)
        for set_name in (domain, codomain):
            previous_names = {
                name
                for previous in clauses[:index]
                for name in getattr(previous, "names", ())
            }
            if set_name not in previous_names and not (
                is_declared is not None and is_declared(set_name)
            ):
                return None

        declarations = [
            pl.Declaration(
                name=name,
                kind=pl.DeclarationKind.FUNCTION,
                arity=1,
                type_name="bijection",
                metadata=(
                    ("domain", domain),
                    ("codomain", codomain),
                    ("bijection", True),
                ),
            )
            for name in clause.names
        ]
        formulas = [
            fl.AtomicFormula(
                "Bijection",
                [
                    tl.ConstantTerm(name, name),
                    tl.ConstantTerm(domain, domain),
                    tl.ConstantTerm(codomain, codomain),
                ],
            )
            for name in clause.names
        ]
        return (1, declarations, formulas, [])


BIJECTION_DECLARATION_RECIPE = BijectionDeclarationRecipe()


class FiniteUnderBijectionRule(pl.InferenceRule):
    """A bijection transfers finiteness in either direction."""

    name = "FiniteUnderBijection"
    citation = "Finite under bijection"
    premise_arity = 2

    def applies(self, candidates, phi):
        if len(candidates) != 2:
            return False
        property_atom = next(
            (
                candidate for candidate in candidates
                if isinstance(candidate, fl.AtomicFormula)
                and candidate.predicate == "Finite"
                and len(candidate.args) == 1
            ),
            None,
        )
        bijection_atom = next(
            (
                candidate for candidate in candidates
                if isinstance(candidate, fl.AtomicFormula)
                and candidate.predicate == "Bijection"
                and len(candidate.args) == 3
            ),
            None,
        )
        if property_atom is None or bijection_atom is None:
            return False
        if not isinstance(phi, fl.AtomicFormula) or phi.predicate != "Finite" or len(phi.args) != 1:
            return False
        source = property_atom.args[0]
        left, right = bijection_atom.args[1], bijection_atom.args[2]
        if pl._ast_eq(source, left) and pl._ast_eq(phi.args[0], right):
            return True
        return pl._ast_eq(source, right) and pl._ast_eq(phi.args[0], left)


class EmptySetFiniteRule(pl.InferenceRule):
    """The empty set is finite and has cardinality zero."""

    name = "EmptySetFinite"
    citation = "Empty set finite"
    premise_arity = 0

    def applies(self, candidates, phi):
        if candidates or not isinstance(phi, fl.AtomicFormula) or len(phi.args) != 1:
            return False
        return phi.predicate == "Finite" and pl._ast_eq(phi.args[0], EMPTY_SET)


class EmptySetCardinalityRule(pl.InferenceRule):
    name = "EmptySetCardinality"
    citation = "Empty set cardinality"
    premise_arity = 0

    def applies(self, candidates, phi):
        if candidates or not isinstance(phi, fl.AtomicFormula):
            return False
        return (
            phi.predicate == "Cardinality"
            and len(phi.args) == 2
            and pl._ast_eq(phi.args[0], EMPTY_SET)
            and _cardinality_number(phi.args[1]) == 0
        )


class CardinalityImpliesFiniteRule(pl.InferenceRule):
    """An explicit finite cardinality implies the metatheoretic Finite predicate."""

    name = "CardinalityImpliesFinite"
    citation = "Cardinality implies finite"
    premise_arity = 1

    def applies(self, candidates, phi):
        if len(candidates) != 1 or not isinstance(phi, fl.AtomicFormula):
            return False
        cardinality = candidates[0]
        if (
            not isinstance(cardinality, fl.AtomicFormula)
            or cardinality.predicate != "Cardinality"
            or len(cardinality.args) != 2
            or _cardinality_number(cardinality.args[1]) is None
            or phi.predicate != "Finite"
            or len(phi.args) != 1
        ):
            return False
        return pl._ast_eq(cardinality.args[0], phi.args[0])


class FiniteSubsetRule(pl.InferenceRule):
    """A subset of a finite set is finite."""

    name = "FiniteSubset"
    citation = "Finite subset"
    premise_arity = 2

    def applies(self, candidates, phi):
        if len(candidates) != 2 or not isinstance(phi, fl.AtomicFormula):
            return False
        finite = [
            candidate for candidate in candidates
            if isinstance(candidate, fl.AtomicFormula)
            and candidate.predicate == "Finite"
            and len(candidate.args) == 1
        ]
        subset = next((candidate for candidate in candidates if isinstance(candidate, fl.ForAll)), None)
        if len(finite) != 1 or subset is None or phi.predicate != "Finite" or len(phi.args) != 1:
            return False
        if subset.var and pl._ast_eq(subset_formula(phi.args[0], finite[0].args[0], subset.var), subset):
            return True
        return False


class FiniteUnionRule(pl.InferenceRule):
    """The union of two finite sets is finite."""

    name = "FiniteUnion"
    citation = "Finite union"
    premise_arity = 2

    def applies(self, candidates, phi):
        finite = [
            candidate.args[0] for candidate in candidates
            if isinstance(candidate, fl.AtomicFormula)
            and candidate.predicate == "Finite"
            and len(candidate.args) == 1
        ]
        if len(finite) != 2 or not isinstance(phi, fl.AtomicFormula):
            return False
        if phi.predicate != "Finite" or len(phi.args) != 1:
            return False
        term = phi.args[0]
        return (
            isinstance(term, tl.FunctionTerm)
            and term.symbol == "Union"
            and len(term.args) == 2
            and (
                (pl._ast_eq(term.args[0], finite[0]) and pl._ast_eq(term.args[1], finite[1]))
                or (pl._ast_eq(term.args[0], finite[1]) and pl._ast_eq(term.args[1], finite[0]))
            )
        )


class FinitePowerSetRule(pl.InferenceRule):
    """The power set of a finite set is finite."""

    name = "FinitePowerSet"
    citation = "Finite power set"
    premise_arity = 1

    def applies(self, candidates, phi):
        if len(candidates) != 1:
            return False
        source = candidates[0]
        if (
            not isinstance(source, fl.AtomicFormula)
            or source.predicate != "Finite"
            or len(source.args) != 1
            or not isinstance(phi, fl.AtomicFormula)
            or phi.predicate != "Finite"
            or len(phi.args) != 1
        ):
            return False
        return (
            isinstance(phi.args[0], tl.FunctionTerm)
            and phi.args[0].symbol == "PowerSet"
            and len(phi.args[0].args) == 1
            and pl._ast_eq(phi.args[0].args[0], source.args[0])
        )


class FiniteCartesianProductRule(pl.InferenceRule):
    """The Cartesian product of two finite sets is finite."""

    name = "FiniteCartesianProduct"
    citation = "Finite Cartesian product"
    premise_arity = 2

    def applies(self, candidates, phi):
        finite = [
            candidate.args[0] for candidate in candidates
            if isinstance(candidate, fl.AtomicFormula)
            and candidate.predicate == "Finite"
            and len(candidate.args) == 1
        ]
        if len(finite) != 2 or not isinstance(phi, fl.AtomicFormula):
            return False
        term = phi.args[0] if phi.predicate == "Finite" and len(phi.args) == 1 else None
        return (
            isinstance(term, tl.FunctionTerm)
            and term.symbol == "CartesianProduct"
            and len(term.args) == 2
            and (
                (pl._ast_eq(term.args[0], finite[0]) and pl._ast_eq(term.args[1], finite[1]))
                or (pl._ast_eq(term.args[0], finite[1]) and pl._ast_eq(term.args[1], finite[0]))
            )
        )


class CardinalityUnderBijectionRule(pl.InferenceRule):
    """A bijection transfers an exact metatheoretic cardinal."""

    name = "CardinalityUnderBijection"
    citation = "Cardinality under bijection"
    premise_arity = 2

    def applies(self, candidates, phi):
        if len(candidates) != 2:
            return False
        cardinality = next(
            (
                candidate for candidate in candidates
                if isinstance(candidate, fl.AtomicFormula)
                and candidate.predicate == "Cardinality"
                and len(candidate.args) == 2
            ),
            None,
        )
        bijection = next(
            (
                candidate for candidate in candidates
                if isinstance(candidate, fl.AtomicFormula)
                and candidate.predicate == "Bijection"
                and len(candidate.args) == 3
            ),
            None,
        )
        if cardinality is None or bijection is None:
            return False
        if not isinstance(phi, fl.AtomicFormula) or phi.predicate != "Cardinality" or len(phi.args) != 2:
            return False
        number = _cardinality_number(cardinality.args[1])
        target_number = _cardinality_number(phi.args[1])
        if number is None or target_number != number:
            return False
        source = cardinality.args[0]
        left, right = bijection.args[1], bijection.args[2]
        return (
            (pl._ast_eq(source, left) and pl._ast_eq(phi.args[0], right))
            or
            (pl._ast_eq(source, right) and pl._ast_eq(phi.args[0], left))
        )


class CardinalityPowerSetRule(pl.InferenceRule):
    """A finite set with n elements has 2^n-element power set."""

    name = "CardinalityPowerSet"
    citation = "Cardinality power set"
    premise_arity = 1

    def applies(self, candidates, phi):
        if len(candidates) != 1 or not isinstance(phi, fl.AtomicFormula):
            return False
        source = candidates[0]
        if (
            not isinstance(source, fl.AtomicFormula)
            or source.predicate != "Cardinality"
            or len(source.args) != 2
            or phi.predicate != "Cardinality"
            or len(phi.args) != 2
        ):
            return False
        number = _cardinality_number(source.args[1])
        target_number = _cardinality_number(phi.args[1])
        if number is None or target_number != 1 << number:
            return False
        return (
            isinstance(phi.args[0], tl.FunctionTerm)
            and phi.args[0].symbol == "PowerSet"
            and len(phi.args[0].args) == 1
            and pl._ast_eq(phi.args[0].args[0], source.args[0])
        )


class CardinalityCartesianProductRule(pl.InferenceRule):
    """The cardinality of a Cartesian product is the product of cardinalities."""

    name = "CardinalityCartesianProduct"
    citation = "Cardinality Cartesian product"
    premise_arity = 2

    def applies(self, candidates, phi):
        if len(candidates) != 2 or not isinstance(phi, fl.AtomicFormula):
            return False
        cardinals = [
            candidate for candidate in candidates
            if isinstance(candidate, fl.AtomicFormula)
            and candidate.predicate == "Cardinality"
            and len(candidate.args) == 2
        ]
        if len(cardinals) != 2 or phi.predicate != "Cardinality" or len(phi.args) != 2:
            return False
        first, second = cardinals
        m, n = _cardinality_number(first.args[1]), _cardinality_number(second.args[1])
        target = _cardinality_number(phi.args[1])
        if m is None or n is None or target != m * n:
            return False
        target_term = phi.args[0]
        return (
            isinstance(target_term, tl.FunctionTerm)
            and target_term.symbol == "CartesianProduct"
            and len(target_term.args) == 2
            and (
                (pl._ast_eq(target_term.args[0], first.args[0]) and pl._ast_eq(target_term.args[1], second.args[0]))
                or
                (pl._ast_eq(target_term.args[0], second.args[0]) and pl._ast_eq(target_term.args[1], first.args[0]))
            )
        )


class CardinalityDisjointUnionRule(pl.InferenceRule):
    """A disjoint union has cardinality equal to the sum of the two cardinalities."""

    name = "CardinalityDisjointUnion"
    citation = "Cardinality disjoint union"
    premise_arity = 3

    def applies(self, candidates, phi):
        if len(candidates) != 3 or not isinstance(phi, fl.AtomicFormula):
            return False
        cardinals = [
            candidate for candidate in candidates
            if isinstance(candidate, fl.AtomicFormula)
            and candidate.predicate == "Cardinality"
            and len(candidate.args) == 2
        ]
        disjoint_candidates = [candidate for candidate in candidates if isinstance(candidate, (fl.ForAll,))]
        if len(cardinals) != 2 or len(disjoint_candidates) != 1:
            return False
        first, second = cardinals
        m, n = _cardinality_number(first.args[1]), _cardinality_number(second.args[1])
        if m is None or n is None or phi.predicate != "Cardinality" or len(phi.args) != 2:
            return False
        target = _cardinality_number(phi.args[1])
        if target != m + n:
            return False
        left, right = first.args[0], second.args[0]
        if not _is_disjoint_formula(disjoint_candidates[0], left, right):
            return False
        union = phi.args[0]
        return (
            isinstance(union, tl.FunctionTerm)
            and union.symbol == "Union"
            and len(union.args) == 2
            and (
                (pl._ast_eq(union.args[0], left) and pl._ast_eq(union.args[1], right))
                or
                (pl._ast_eq(union.args[0], right) and pl._ast_eq(union.args[1], left))
            )
        )


class InfiniteUnderBijectionRule(pl.InferenceRule):
    """A bijection transfers infinitude in either direction."""

    name = "InfiniteUnderBijection"
    citation = "Infinite under bijection"
    premise_arity = 2

    def applies(self, candidates, phi):
        if len(candidates) != 2:
            return False
        property_atom = next(
            (candidate for candidate in candidates
             if isinstance(candidate, fl.AtomicFormula)
             and candidate.predicate == "Infinite"
             and len(candidate.args) == 1),
            None,
        )
        bijection_atom = next(
            (candidate for candidate in candidates
             if isinstance(candidate, fl.AtomicFormula)
             and candidate.predicate == "Bijection"
             and len(candidate.args) == 3),
            None,
        )
        if property_atom is None or bijection_atom is None:
            return False
        if not isinstance(phi, fl.AtomicFormula) or phi.predicate != "Infinite" or len(phi.args) != 1:
            return False
        source = property_atom.args[0]
        left, right = bijection_atom.args[1], bijection_atom.args[2]
        if pl._ast_eq(source, left) and pl._ast_eq(phi.args[0], right):
            return True
        return pl._ast_eq(source, right) and pl._ast_eq(phi.args[0], left)


NAIVE_DECLARATIONS = [
    pl.Declaration(EMPTY_SET_SYMBOL, pl.DeclarationKind.OBJECT, type_name="set"),
    *definition_declarations(SET_DEFINITIONS),
    pl.Declaration("CartesianProduct", pl.DeclarationKind.FUNCTION, arity=2, type_name="set operation"),
    pl.Declaration("Pair", pl.DeclarationKind.FUNCTION, arity=2, type_name="set operation"),
    pl.Declaration("Finite", pl.DeclarationKind.PREDICATE, arity=1, type_name="set property"),
    pl.Declaration("Infinite", pl.DeclarationKind.PREDICATE, arity=1, type_name="set property"),
    pl.Declaration("Cardinality", pl.DeclarationKind.PREDICATE, arity=2, type_name="finite cardinality"),
    pl.Declaration("Bijection", pl.DeclarationKind.PREDICATE, arity=3, type_name="bijection relation"),
]

_NAIVE_ADDITIONS = TheoryEnvironment(
    name="naive set theory",
    reserved_declaration_names={"union", "intersection", "cross", "pair"},
    formula_parsers=[try_parse_set_expression],
    line_elaborators=[elaborate_subset_proof, elaborate_pairing_witness],
    declaration_recipes=[
        BIJECTION_DECLARATION_RECIPE,
        NONEMPTY_SET_DECLARATION_RECIPE,
        FAMILY_OF_SUBSETS_DECLARATION_RECIPE,
        PARTITION_DECLARATION_RECIPE,
        SET_OF_SETS_DECLARATION_RECIPE,
        FINITE_INFINITE_SET_DECLARATION_RECIPE,
        SYMBOLIC_SET_PROPERTY_DECLARATION_RECIPE,
    ],
    rules=[EmptySetPropertyRule(), SetPropertyRule(), SetEqualityRule(),
           *SET_DEFINITION_RULES,
           EmptySetFiniteRule(), EmptySetCardinalityRule(), CardinalityImpliesFiniteRule(),
           FiniteSubsetRule(), FiniteUnionRule(), FinitePowerSetRule(),
           FiniteCartesianProductRule(), FiniteUnderBijectionRule(), InfiniteUnderBijectionRule(),
           CardinalityUnderBijectionRule(), CardinalityPowerSetRule(),
           CardinalityCartesianProductRule(), CardinalityDisjointUnionRule()],
    declarations=NAIVE_DECLARATIONS,
    term_parsers=[try_parse_set_term],
    nested_formula_parsers=[parse_set_formula],
    phrase_parsers=[parse_set_formula],
    phrase_spans=[find_phrase_spans, find_bounded_quantifier_spans],
    citable_titles=definition_titles(SET_DEFINITIONS),
    notation_table={
        "∈": "is in",
        "∉": "is not in",
        "⊆": "subseteq",
        "∪": "union",
        "∩": "intersection",
        "×": "cross",
    },
)

# ZFC's declarations and rules, then the naive layer's: the environment a set
# theory proof is checked in.  No formula is cited with `(Axiom)`; ZFC closes the
# axiom list and the combination keeps it closed.  The name is the one the
# combination has always had, because `SetTheory.SET_THEORY_ENVIRONMENT` is it.
NAIVE_SET_THEORY_ENVIRONMENT = dataclasses.replace(
    ZFC_ENVIRONMENT.extended(_NAIVE_ADDITIONS), name="set theory")
