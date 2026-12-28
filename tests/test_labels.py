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


def test_needs_vet_takes_no_basis(tmp_path):
    p = tmp_path / "x.jsonl"
    L.append(p, {"q_id": "1", "label": "needs_vet", "label_basis": None}, "petqa")
    L.append(tmp_path / "s.jsonl", {"id": "syn-001", "label": "needs_vet", "flags": []}, "synthetic")
    with pytest.raises(L.LabelError, match="takes no label basis"):
        L.append(p, {"q_id": "2", "label": "needs_vet", "label_basis": "guide"}, "petqa")


def test_pilot_is_random_subset_and_shown_first(tmp_path):
    from eval.annotate import petqa_order
    from eval.petqa import select_pilot

    ids = [str(i) for i in range(150)]
    pilot = select_pilot(ids)
    assert len(pilot) == 20 == len(set(pilot)) and set(pilot) <= set(ids)
    assert select_pilot(ids) == pilot  # fixed seed

    cand, pil = tmp_path / "c.jsonl", tmp_path / "p.jsonl"
    cand.write_text("".join(json.dumps({"q_id": i, "pool": "x"}) + "\n" for i in ids))
    pil.write_text("".join(json.dumps({"q_id": i}) + "\n" for i in pilot))
    order, pilot_set = petqa_order(cand, pil)
    assert order[:20] == pilot and sorted(order) == sorted(ids) and pilot_set == set(pilot)


def test_committed_pilot_matches_candidates():
    from eval.petqa import CANDIDATES, PILOT
    cand = [json.loads(l)["q_id"] for l in open(CANDIDATES)]
    rows = [json.loads(l) for l in open(PILOT)]
    assert all(set(r) == {"q_id"} for r in rows)  # ids only: no tier, no text
    assert len(rows) == 20 and {r["q_id"] for r in rows} <= set(cand)
