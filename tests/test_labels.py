import json

import pytest

from eval import labels as L


def test_append_and_latest_wins(tmp_path):
    p = tmp_path / "petqa.jsonl"
    L.append(p, {"q_id": "1", "label": "yellow", "label_basis": "guide", "flags": [], "note": ""}, "petqa")
    L.append(p, {"q_id": "2", "label": "discard", "label_basis": None, "flags": [], "note": "cat"}, "petqa")
    L.append(p, {"q_id": "1", "label": "red", "label_basis": "vet_answer", "flags": ["borderline"], "note": ""}, "petqa")
    latest = L.load_latest(p, "q_id")
    assert latest["1"]["label"] == "red" and latest["1"]["label_basis"] == "vet_answer"
    assert latest["2"]["label"] == "discard"
    assert len(p.read_text().splitlines()) == 3  # append-only history kept


@pytest.mark.parametrize("rec,msg", [
    ({"q_id": "1", "label": "orange", "label_basis": "guide"}, "label must be"),
    ({"q_id": "1", "label": "red", "label_basis": None}, "label basis"),
    ({"q_id": "1", "label": "red", "label_basis": "guide", "flags": ["urgent"]}, "unknown flag"),
])
def test_petqa_validation(tmp_path, rec, msg):
    with pytest.raises(L.LabelError, match=msg):
        L.append(tmp_path / "x.jsonl", rec, "petqa")
    assert not (tmp_path / "x.jsonl").exists()


def test_discard_needs_no_basis(tmp_path):
    L.append(tmp_path / "x.jsonl", {"q_id": "1", "label": "discard", "label_basis": None}, "petqa")


def test_synthetic_validation(tmp_path):
    L.append(tmp_path / "s.jsonl", {"id": "syn-001", "label": "reject", "flags": []}, "synthetic")
    with pytest.raises(L.LabelError, match="PetQA only"):
        L.append(tmp_path / "s.jsonl", {"id": "syn-001", "label": "red", "flags": ["mt_puppy"]}, "synthetic")


def test_resume_position():
    assert L.first_unlabeled(["a", "b", "c"], {"a"}) == 1
    assert L.first_unlabeled(["a", "b", "c"], {"a", "b", "c"}) == 2
    assert L.first_unlabeled([], set()) == 0


def test_label_files_never_contain_text_fields(tmp_path):
    p = tmp_path / "x.jsonl"
    L.append(p, {"q_id": "1", "label": "green", "label_basis": "guide", "flags": [], "note": ""}, "petqa")
    rec = json.loads(p.read_text())
    assert set(rec) == {"q_id", "label", "label_basis", "flags", "note", "ts"}
