


"""Surface-proof and elaboration data structures.

The text accepted by SyLoPy is intentionally more natural than the small
entry language checked by :mod:`ProofLogic`.  This module supplies the
intermediate representation between those two layers:

    proof text -> SurfaceProof -> ElaboratedEntries -> ProofLogic.Proof

A ``SurfaceProof`` preserves what the user wrote, including source lines and
natural-language justifications.  An elaborator may replace one surface line
with several synthetic core steps.  ``ElaboratedEntries`` retains an origin
map so validator errors on synthetic steps can still be reported against the
surface line that produced them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple, Union


@dataclass(frozen=True)
class SourceSpan:
    """Location of one logical item in the user's proof text."""

    start_line: int
    end_line: int
    original_text: str
    label: Optional[str] = None

    @property
    def location(self) -> str:
        if self.label:
            return f"Line {self.label}"
        if self.start_line == self.end_line:
            return f"Source line {self.start_line}"
        return f"Source lines {self.start_line}-{self.end_line}"


@dataclass(frozen=True)
class SurfaceDeclaration:
    """One symbol declaration in the surface declaration language."""

    name: str
    kind: str
    descriptor: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    span: Optional[SourceSpan] = None


@dataclass(frozen=True)
class SurfaceDeclarationClause:
    """A coordinated declaration clause, possibly introducing several names.

    `is_tuple`/`domain`/`codomain` mirror the fields of the same name on
    `ProofParser.DeclarationClause`, the single-clause parse this class is
    built from (see `ProofParser._surface_declaration_from_clause`). They
    are carried along rather than dropped so that
    `ProofParser._surface_clause_to_recipe_clause` -- which reconstructs a
    `DeclarationClause` from a `SurfaceDeclarationClause` to dispatch
    through `TheoryEnvironment.declaration_recipes` -- can report the
    clause's real shape. Without these, every clause reaching a
    `DeclarationRecipe` via the coordinated "Let X be any set, R be a
    relation on X, ..." statement path looked like a plain single-name
    clause regardless of whether it was actually written as a tuple
    target (`(W, <) be ...`) or a typed function (`f: W -> W be ...`),
    silently defeating any recipe that (like a well-ordered-poset recipe)
    needs to recognize that shape -- see
    `test_declaration_recipe_registry_dispatches_a_registered_structure_type_generically`.
    """

    declarations: List[SurfaceDeclaration]
    span: Optional[SourceSpan] = None
    membership_expression: Optional[str] = None
    is_tuple: bool = False
    domain: Optional[str] = None
    codomain: Optional[str] = None


@dataclass(frozen=True)
class SurfacePremiseClause:
    """A coordinated premise clause retained as formula text until elaboration."""

    formula: str
    span: Optional[SourceSpan] = None


SurfaceDeclarationClauseItem = Union[SurfaceDeclarationClause, SurfacePremiseClause]


@dataclass(frozen=True)
class SurfaceDeclarationStatement:
    """The surface AST for a coordinated ``Let`` statement."""

    clauses: List[SurfaceDeclarationClauseItem]
    span: SourceSpan


@dataclass
class SurfaceLine:
    """A numbered line before formula/rule sugar has been elaborated."""

    label: Optional[str]
    formula_text: str
    justification_text: str
    span: SourceSpan
    subproofs: List["SurfaceSubproof"] = field(default_factory=list)
    declaration_statement: Optional[SurfaceDeclarationStatement] = None


@dataclass
class SurfaceSubproof:
    """A surface subproof, explicit or inferred from descendant labels."""

    entries: List["SurfaceEntry"]
    span: SourceSpan
    label: Optional[str] = None
    implicit: bool = False


SurfaceEntry = Union[SurfaceLine, SurfaceSubproof]


@dataclass
class SurfaceProof:
    """Parsed surface proof together with the original non-comment lines."""

    entries: List[SurfaceEntry]
    raw_lines: List[str]
    source_text: str


@dataclass(frozen=True)
class SurfaceExpression:
    """A formula-like surface expression.

    ``kind='core'`` stores a normal FormulaLogic formula in ``value``.
    Theory extensions may use another kind and retain structured data in
    ``value`` until an elaborator lowers it to core logic.
    """

    kind: str
    value: Any
    text: str


@dataclass(frozen=True)
class CoreOrigin:
    """Relationship between a core entry and the surface construct it came from."""

    span: SourceSpan
    construct: str = "proof line"
    synthetic: bool = False


class ElaboratedEntries(list):
    """A list of ProofLogic entries with elaboration metadata.

    It deliberately subclasses ``list`` so all existing callers that expect
    the old ``entries`` API continue to work unchanged.

    ``axioms_closed`` carries the theory's own statement that its axiom list
    is closed (``TheoryEnvironment.axioms_closed``): a proof checked in it
    may cite as ``(Axiom)`` only the axioms it was given, even when that
    list is empty. Without it, a proof given no axioms accepts any formula as
    one (``ProofLogic.Proof``).
    """

    def __init__(
        self,
        values: Iterable[Any] = (),
        *,
        origin_by_label: Optional[Dict[str, CoreOrigin]] = None,
        surface_proof: Optional[SurfaceProof] = None,
        required_rules: Optional[Sequence[Any]] = None,
        required_axioms: Optional[Sequence[Any]] = None,
        required_declarations: Optional[Sequence[Any]] = None,
        axioms_closed: bool = False,
    ):
        super().__init__(values)
        self.origin_by_label: Dict[str, CoreOrigin] = dict(origin_by_label or {})
        self.surface_proof = surface_proof
        self.required_rules = list(required_rules or [])
        self.required_axioms = list(required_axioms or [])
        self.required_declarations = list(required_declarations or [])
        self.axioms_closed = bool(axioms_closed)


class ElaborationError(ValueError):
    """A source-located failure while translating surface syntax."""

    def __init__(self, detail: str, span: Optional[SourceSpan] = None):
        self.detail = detail
        self.span = span
        super().__init__(str(self))

    def __str__(self) -> str:
        if self.span is None:
            return self.detail
        return f"{self.span.location}: {self.detail}"


FormulaParser = Callable[[str, set], Optional[SurfaceExpression]]
LineElaborator = Callable[[SurfaceLine, Any], Optional[Any]]
TermParser = Callable[[str, set], Optional[Any]]
NestedFormulaParser = Callable[[str, set], Optional[Any]]
PhraseSpanFinder = Callable[[str], List[Tuple[int, int]]]


@dataclass
class TheoryEnvironment:
    """Theory-specific syntax and core resources used during elaboration."""

    name: str = "base logic"
    formula_parsers: List[FormulaParser] = field(default_factory=list)
    line_elaborators: List[LineElaborator] = field(default_factory=list)
    rules: List[Any] = field(default_factory=list)
    axioms: List[Any] = field(default_factory=list)
    declarations: List[Any] = field(default_factory=list)
    term_parsers: List[TermParser] = field(default_factory=list)
    nested_formula_parsers: List[NestedFormulaParser] = field(default_factory=list)
    # Consulted at the start of every recursive formula parse, on the whole
    # (sub)string, *before* the generic grammar splits it at a connective.
    # For theory phrases whose wording contains a connective or "=" -- "x is
    # a or b", "Y = {a, b}" -- which the grammar would otherwise cut apart.
    # A phrase parser must return None unless the *entire* string is its
    # phrase, so it can never swallow more than it should.
    phrase_parsers: List[NestedFormulaParser] = field(default_factory=list)
    # Finds theory phrases *inside* a longer string, as (start, end) character
    # spans, for phrases that contain connective words or commas and so would
    # be cut apart when they sit in a larger formula: "Q(w) and w is h, i, j,
    # or k"; "Q(S) and S contains exactly a, b and c". Before the generic
    # grammar splits at "and"/"or"/"if"/..., each top-level span is wrapped in
    # parentheses, so that only a phrase parser ever sees the inside of a span.
    # A finder should return a span only for text its own phrase parser accepts
    # as a whole.
    phrase_spans: List[PhraseSpanFinder] = field(default_factory=list)
    declaration_recipes: List[Any] = field(default_factory=list)
    # Whether `axioms` is the whole of what `(Axiom)` may cite, even when it is
    # empty. A proof that is given no axioms at all takes any formula as an
    # axiom, which is right for a bare proof but not for a theory that has
    # decided what its axioms are: set theory cites its four axioms by name
    # (`Axiom of pairing`, ...) and so lists none, and must not thereby let
    # `(Axiom)` assert anything. A theory with a non-empty list needs no flag
    # (a proof given axioms is checked against them); the flag is for the empty
    # one. It is last so that no positional construction changes.
    axioms_closed: bool = False
    # Titles a proof may cite as a rule's name although no alias table lists them:
    # the titles of the definitions a theory registers (`Definitions.py`). A citation
    # whose name is one of these is resolved to the rule of that title, the way the
    # title of a proved theorem is (`ProofJustification.theorem_titles`), so a theory
    # adds citable rules without the justification parser knowing its names.
    citable_titles: List[str] = field(default_factory=list)
    # Lower-case names reserved by theory surface syntax. Declaration parsing
    # refuses these names instead of silently interpreting them as objects.
    reserved_declaration_names: set = field(default_factory=set)
    # Surface symbols mapped to their ordinary word-form spellings. Kept at
    # the end so existing positional construction remains compatible.
    notation_table: Dict[str, str] = field(default_factory=dict)

    def extended(self, *others: "TheoryEnvironment") -> "TheoryEnvironment":
        result = TheoryEnvironment(name=" + ".join([self.name, *[o.name for o in others]]))
        notation_owners: Dict[str, str] = {}
        for environment in (self, *others):
            # One theory closing its axiom list closes the combination: a
            # theory that extends another does not reopen what it closed.
            result.axioms_closed = result.axioms_closed or environment.axioms_closed
            result.formula_parsers.extend(environment.formula_parsers)
            result.line_elaborators.extend(environment.line_elaborators)
            result.rules.extend(environment.rules)
            result.axioms.extend(environment.axioms)
            result.declarations.extend(environment.declarations)
            result.term_parsers.extend(environment.term_parsers)
            result.nested_formula_parsers.extend(environment.nested_formula_parsers)
            result.phrase_parsers.extend(environment.phrase_parsers)
            result.phrase_spans.extend(environment.phrase_spans)
            result.declaration_recipes.extend(environment.declaration_recipes)
            result.citable_titles.extend(environment.citable_titles)
            result.reserved_declaration_names.update(environment.reserved_declaration_names)
            for symbol, reading in environment.notation_table.items():
                if symbol in result.notation_table:
                    previous = result.notation_table[symbol]
                    if previous != reading:
                        previous_owner = notation_owners[symbol]
                        raise ValueError(
                            f"conflicting notation for symbol {symbol!r}: "
                            f"{previous_owner!r} maps it to {previous!r}, "
                            f"{environment.name!r} maps it to {reading!r}"
                        )
                else:
                    result.notation_table[symbol] = reading
                    notation_owners[symbol] = environment.name
        return result




