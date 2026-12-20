from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_backend_source_files_exist():
    for relative in ["ml-service/app.py", "ml-service/inference.py",
                     "ml-service/schema.json", "ml-service/examples.json",
                     "ml-service/advisory.py",
                     "ml-service/knowledge/attack_guidance.json",
                     "ml-service/requirements.txt", "README.md"]:
        assert (ROOT / relative).exists(), f"missing {relative}"


def test_model_and_data_files_exist():
    assert (ROOT / "ml-service/model/nslkdd_model.pkl").exists()
    assert (ROOT / "ml-service/model/nslkdd_family_model.pkl").exists()
    official_test = ROOT / "dataset/KDDTest+.csv"
    merged = ROOT / "dataset/NSL-KDD_merged.csv"
    assert official_test.exists() or merged.exists()
