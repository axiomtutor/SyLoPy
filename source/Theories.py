"""The theories a `Use` line can name, and the environment that naming them gives.

A file of proofs may begin with lines such as `Use ZFC.` or `Use number theory.`.
Naming a theory pulls it in together with the theories it is built on, and a file
may name several: its language and its rules are those of everything its `Use`
lines pull in, on the common logic backend, and of nothing else. So `Use ZFC.`
makes a file speak of `In` and `=` and cite the nine axioms, and a proof in it that
says "x is in A", or cites `Set property`, or writes `Union(A, B)` is refused.
`Use set theory.` adds the naive layer, which is built on ZFC; `Use number theory.`
is built on set theory, `Use order theory.` on number theory, and `Use discrete
math.` on set theory. A file with no `Use` line is checked with every theory.

This module is the one place that knows which names there are and what each theory
is built on. To add a theory, write its module and add a row to `THEORIES`.
"""
from __future__ import annotations

import functools
import re
from typing import Callable, FrozenSet, Iterable, List, NamedTuple, Optional, Tuple

import SyLoPy.source.ProofParser as pp
from SyLoPy.source.ProofElaboration import TheoryEnvironment


class Theory(NamedTuple):
    title: str                                    # what messages call it
    names: Tuple[str, ...]                        # what a `Use` line may call it, in lower case
    environment: Callable[[], TheoryEnvironment]  # the theory with what it is built on; made when first needed
    builds_on: Tuple[str, ...]                    # the titles of the theories it is built on


class UnknownTheory(ValueError):
    """A name that no theory has."""


# Imported when needed, as `ProofParser.default_theory_environment` does, so that
# this module can be imported by the modules it names.
def _zfc() -> TheoryEnvironment:
    import SyLoPy.source.ZFC as zfc
    return zfc.ZFC_ENVIRONMENT


def _set_theory() -> TheoryEnvironment:
    # ZFC and the naive layer on it.
    import SyLoPy.source.SetTheory as st
    return st.SET_THEORY_ENVIRONMENT


def _number_theory() -> TheoryEnvironment:
    import SyLoPy.source.NumberTheory as numt
    return numt.NUMBER_THEORY_ENVIRONMENT


def _order_theory() -> TheoryEnvironment:
    import SyLoPy.source.OrderTheory as ot
    return ot.ORDER_THEORY_ENVIRONMENT


def _discrete_math() -> TheoryEnvironment:
    # Its relations are subsets of a set, and its proofs say that something is in
    # a set or is a subset of one, so it is built on set theory; its own
    # environment does not carry that, so it is put before it here, as it is in
    # the default environment.
    import SyLoPy.source.DiscreteMath as dm
    import SyLoPy.source.SetTheory as st
    return st.SET_THEORY_ENVIRONMENT.extended(dm.DISCRETE_MATH_ENVIRONMENT)


# In the order the default environment composes them: a theory comes after the
# theories it is built on.
THEORIES: Tuple[Theory, ...] = (
    Theory("ZFC", ("zfc",), _zfc, ()),
    Theory("set theory", ("set theory",), _set_theory, ("ZFC",)),
    Theory("number theory", ("number theory",), _number_theory, ("set theory",)),
    Theory("order theory", ("order theory",), _order_theory, ("number theory",)),
    Theory("discrete math", ("discrete math", "discrete mathematics"), _discrete_math, ("set theory",)),
)

THEORY_NAMES: FrozenSet[str] = frozenset(name for theory in THEORIES for name in theory.names)

_BY_NAME = {name: theory for theory in THEORIES for name in theory.names}
_BY_TITLE = {theory.title: theory for theory in THEORIES}


def normalize(name: str) -> str:
    """A name as a `Use` line is compared: in lower case, with single spaces."""
    return re.sub(r"\s+", " ", name.strip().lower())


def theory_named(name: str) -> Optional[Theory]:
    """The theory that a `Use` line calls `name`, if there is one."""
    return _BY_NAME.get(normalize(name))


def built_on(theory: Theory) -> List[Theory]:
    """Every theory that `theory` is built on, directly or not."""
    found: List[Theory] = []
    pending = list(theory.builds_on)
    while pending:
        title = pending.pop()
        if _BY_TITLE[title] not in found:
            found.append(_BY_TITLE[title])
            pending.extend(_BY_TITLE[title].builds_on)
    return found


def theories_named(names: Iterable[str]) -> List[Theory]:
    """The theories that `names` call, each once, in the order of `THEORIES`.
    Raises `UnknownTheory` for a name that no theory has."""
    chosen: List[Theory] = []
    for name in names:
        theory = theory_named(name)
        if theory is None:
            raise UnknownTheory(
                f"there is no theory named {name!r}; the theories are "
                + ", ".join(theory.title for theory in THEORIES)
            )
        if theory not in chosen:
            chosen.append(theory)
    return sorted(chosen, key=THEORIES.index)


@functools.lru_cache(maxsize=None)
def _environment_of(titles: Tuple[str, ...]) -> TheoryEnvironment:
    return pp.environment_on_base_logic(*(_BY_TITLE[title].environment() for title in titles))


def environment_for(theories: Iterable[Theory]) -> TheoryEnvironment:
    """The environment a file is parsed and checked in when what its `Use` lines
    pull in is `theories`: the common logic backend, and each of them with the
    theories it is built on, in the order of `THEORIES`. The same environment is
    returned for the same theories, however they are given. No theories gives the
    base logic alone."""
    chosen = sorted(set(theories), key=THEORIES.index)
    # A theory that another chosen theory is built on is already in that one.
    needed = [
        theory for theory in chosen
        if not any(theory in built_on(other) for other in chosen if other is not theory)
    ]
    return _environment_of(tuple(theory.title for theory in needed))


def theory_environment(names: Iterable[str]) -> TheoryEnvironment:
    """`environment_for` the theories that `names` call. Raises `UnknownTheory`
    for a name that no theory has."""
    return environment_for(theories_named(names))
