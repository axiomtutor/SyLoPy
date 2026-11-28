"""The set theory environment that other theories extend.

``SET_THEORY_ENVIRONMENT`` is ZFC (``ZFC.py``: ``In`` and the axioms) together
with the naive layer (``NaiveSetTheory.py``: sets by their defining properties,
set operations, definitions, finiteness).  This module defines nothing of its
own: it re-exports the names of the two, so that ``SetTheory.X`` keeps meaning
what it meant before the split.  New code should import a name from the module
that defines it, and a theory that needs only the axioms should extend
``ZFC.ZFC_ENVIRONMENT``.
"""

from __future__ import annotations

from SyLoPy.source.ZFC import (
    CHOICE_AXIOM,
    CHOICE_TEXT,
    ChoiceAxiomRule,
    EMPTY_SET,
    EMPTY_SET_SYMBOL,
    EXTENSIONALITY_AXIOM,
    EXTENSIONALITY_TEXT,
    ExtensionalityAxiomRule,
    FOUNDATION_AXIOM,
    FOUNDATION_TEXT,
    FoundationAxiomRule,
    INFINITY_AXIOM,
    InfinityAxiomRule,
    MEMBERSHIP_SYMBOL,
    PAIRING_AXIOM,
    POWER_SET_AXIOM,
    PairingAxiomRule,
    PowerSetAxiomRule,
    ReplacementSchemaRule,
    SET_AXIOMS,
    SUBSET_BOUND_VARIABLE,
    SeparationSchemaRule,
    UNION_AXIOM,
    UnionAxiomRule,
    ZFC_DECLARATIONS,
    ZFC_ENVIRONMENT,
    membership_formula,
    subset_formula,
    _EXTENSIONALITY_AXIOM_SWAPPED,
)
from SyLoPy.source.NaiveSetTheory import (
    BIJECTION_DECLARATION_RECIPE,
    BijectionDeclarationRecipe,
    CardinalityCartesianProductRule,
    CardinalityDisjointUnionRule,
    CardinalityImpliesFiniteRule,
    CardinalityPowerSetRule,
    CardinalityUnderBijectionRule,
    ElaborationError,
    EmptySetCardinalityRule,
    EmptySetFiniteRule,
    EmptySetPropertyRule,
    FAMILY_OF_SUBSETS_DECLARATION_RECIPE,
    FINITE_INFINITE_SET_DECLARATION_RECIPE,
    FamilyOfSubsetsDeclarationRecipe,
    FiniteCartesianProductRule,
    FiniteInfiniteSetDeclarationRecipe,
    FinitePowerSetRule,
    FiniteSubsetRule,
    FiniteUnderBijectionRule,
    FiniteUnionRule,
    INTERSECTION_DEFINITION,
    InfiniteUnderBijectionRule,
    NAIVE_DECLARATIONS,
    NAIVE_SET_THEORY_ENVIRONMENT,
    NONEMPTY_SET_DECLARATION_RECIPE,
    NonemptySetDeclarationRecipe,
    POWER_SET_DEFINITION,
    SET_DEFINITIONS,
    SET_DEFINITION_RULES,
    SYMBOLIC_SET_PROPERTY_DECLARATION_RECIPE,
    SetEqualityRule,
    SetPropertyRule,
    SymbolicSetPropertyDeclarationRecipe,
    UNION_DEFINITION,
    UNION_EXISTENCE_PROOF,
    elaborate_pairing_witness,
    elaborate_subset_proof,
    find_bounded_quantifier_spans,
    find_phrase_spans,
    find_set_operation_spans,
    match_membership_characterization,
    parse_set_formula,
    set_definition,
    try_parse_set_expression,
    try_parse_set_term,
    _SET_OPERATION_SYMBOLS,
    _extract_subset_operands,
    _is_english_set_operand,
    _split_top_level_keyword,
    _try_parse_set_term_cached,
)

SET_THEORY_ENVIRONMENT = NAIVE_SET_THEORY_ENVIRONMENT
SET_DECLARATIONS = SET_THEORY_ENVIRONMENT.declarations
