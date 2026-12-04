from app.evaluations.runner import run_evaluations


def test_versioned_evaluation_dataset_passes():
    report = run_evaluations()
    assert report["passed"] == report["total"]
