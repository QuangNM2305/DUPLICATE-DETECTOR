from dupdetect.mutation_testing import run_mutation_tests


def test_all_representative_mutants_are_killed():
    result = run_mutation_tests()
    assert result["killed"] == result["total"]
    assert result["mutation_score"] == 1.0
