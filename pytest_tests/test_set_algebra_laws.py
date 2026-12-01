"""The set-algebra laws are ordinary theorems proved from the definitions."""

from pathlib import Path

from SyLoPy.source import validate_all_proofs as validator


PROJECT = Path(__file__).resolve().parents[1]
FIXTURE = PROJECT / "tests" / "testSetTheory" / "set_algebra_laws.txt"
VALID_TITLES = [
    "Intersection is commutative",
    "Union is associative",
    "Intersection is associative",
    "Union is idempotent",
    "Intersection is idempotent",
    "Union with the empty set is the original set",
    "The intersection with the empty set is empty",
    "Intersection distributes over union",
    "Union distributes over intersection",
    "Union absorption",
    "Intersection absorption",
    "Subset is equivalent to union equality",
    "Subset is equivalent to intersection equality",
]
INVALID_TITLES = [
    "Invalid: union does not distribute over intersection on the right",
    "Invalid: the stated intersection distributive law is incomplete",
    "Invalid: union and intersection are not equal",
    "Invalid: subset is not equivalent to union equality with A",
]


def test_set_algebra_laws_fixture_has_the_expected_passing_proofs():
    results = validator.check_file(FIXTURE)
    cases = validator.parse_multi_proof_file(FIXTURE.read_text())
    assert [case.title for case in cases] == VALID_TITLES + INVALID_TITLES
    assert [result.proof_id for result in results] == [
        str(number) for number in range(1, len(cases) + 1)
    ]
    assert all(result.passed for result in results), [
        result for result in results if not result.passed
    ]
    assert [result.expected_valid for result in results] == (
        [True] * len(VALID_TITLES) + [False] * len(INVALID_TITLES)
    )
    assert all("'Reiteration' does not justify" in result.message for result in results[-4:])
