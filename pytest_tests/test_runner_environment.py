"""The fixture runner parses and checks a file in the environment of one theory when it is given one.

Without one, a file is parsed in the default environment, which has every theory of the checker;
that is how every fixture directory is run. With one (``environment=ZFC_ENVIRONMENT``, say), the
proofs are parsed with that theory's syntax and checked with its rules, its declarations and its
list of axioms, and nothing else, so a file can be held to one theory.
"""

import importlib

from .support import mp

zfc = importlib.import_module("SyLoPy.source.ZFC")

# The wording of the naive layer, in a premise: one theory reads it, the other does not.
FILE = """
# 1: A premise in the wording of the naive layer
## Proof that
### a premise is its own conclusion,
### then In(x, A).

1. Let x be any object. (Declaration)
2. Let A be any set. (Declaration)
3. x is in A. (Premise)
4. In(x, A). (Reiteration from 3)
"""


def run(**keywords):
    return mp.run_multi_proof_file(
        FILE, warn_unparseable_description=False, warn_duplicate_number=False, **keywords
    )


def test_without_an_environment_a_file_is_parsed_in_the_default_one():
    ((_, _, ok, message, _),) = run()
    assert ok, message
    ((_, _, ok, message, _),) = run(environment=None)
    assert ok, message


def test_the_runner_parses_and_checks_in_the_environment_it_is_given():
    ((_, _, ok, message, _),) = run(environment=zfc.ZFC_ENVIRONMENT)
    assert not ok
    assert "Unrecognized formula syntax" in message


def test_the_parser_of_a_file_takes_the_environment_too():
    (case,) = mp.parse_multi_proof_file(FILE, warn_unparseable_description=False)
    assert case.parse_error is None
    (case,) = mp.parse_multi_proof_file(
        FILE, warn_unparseable_description=False, environment=zfc.ZFC_ENVIRONMENT
    )
    assert "Unrecognized formula syntax" in case.parse_error
