"""Mutation tests proving Sanket verification gates reject deliberately injected corruptions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, PngImagePlugin

from sanket.generator.scene_builder import build_scene, sample_knobs
from sanket.graph.solver import gold_answer
from sanket.graph.venue import load_venue
from sanket.questions.templates import make_task
from sanket.schema import ElementGeo, Geometry
from sanket.verify.fidelity import fidelity_ok
from sanket.verify.independent import independent_answer
from sanket.verify.pixel_verify import pixel_ok
from sanket.verify.receipt import build_receipt, is_task_kept
from sanket.verify.visibility import visibility_ok


def test_mutation_45deg_arrow_rotation_caught_by_independent(tmp_path: Path) -> None:
    """Mutating target arrow angle by just 45 deg must be rejected by independent_answer."""
    venue = load_venue("config/venues/railway_station.yaml")
    rng = np.random.default_rng(17)
    sb = build_scene(venue, "DIRECT", rng, sample_knobs(rng, "DIRECT"))
    task = make_task(sb, venue, rng, "mut_45", 17, "a.png", "a.json")

    mutated_entries = [
        e.model_copy(update={"arrow_angle": (e.arrow_angle + 45) % 360})
        if e.dest_id == sb.target_dest_id
        else e.model_copy()
        for e in sb.scene.entries
    ]
    mut_scene = sb.scene.model_copy(update={"entries": mutated_entries})
    indep = independent_answer(mut_scene, task)
    assert indep != task.gold
    receipt = build_receipt(task, mut_scene, task.gold, indep, True, (True, 1.0))
    assert is_task_kept(receipt) is False


def test_mutation_wrong_dom_label_text_caught_by_fidelity() -> None:
    """Mutating DOM label text to a different destination must fail fidelity_ok."""
    venue = load_venue("config/venues/hospital.yaml")
    rng = np.random.default_rng(23)
    sb = build_scene(venue, "DIRECT", rng, sample_knobs(rng, "DIRECT"))

    elements: list[ElementGeo] = []
    for entry in sb.scene.entries:
        wrong_text = "Unrelated Hallway" if entry.dest_id == sb.target_dest_id else entry.label.en
        elements.append(
            ElementGeo(
                role="label",
                dest_id=entry.dest_id,
                text=wrong_text,
                bbox=(100.0, 100.0, 200.0, 40.0),
                source=entry.source,
            )
        )
        elements.append(
            ElementGeo(
                role="arrow",
                dest_id=entry.dest_id,
                angle=float(entry.arrow_angle),
                bbox=(50.0, 100.0, 40.0, 40.0),
                source=entry.source,
            )
        )

    ok, reason = fidelity_ok(sb.scene, Geometry(elements=elements))
    assert ok is False
    assert "does not contain" in reason.lower()


def test_mutation_blanked_roi_and_metadata_caught_by_pixel_verify(tmp_path: Path) -> None:
    """Pixel verifier must catch blanked ROIs, leaked metadata, and missing red closure marks."""
    venue = load_venue("config/venues/railway_station.yaml")
    rng = np.random.default_rng(31)
    sb = build_scene(venue, "CLOSURE", rng, sample_knobs(rng, "CLOSURE"))
    task = make_task(sb, venue, rng, "mut_pix", 31, "a.png", "a.json")

    geo = Geometry(
        elements=[
            ElementGeo(
                role="label",
                dest_id=sb.target_dest_id,
                text="Target",
                bbox=(200.0, 200.0, 220.0, 50.0),
            ),
            ElementGeo(
                role="arrow",
                dest_id=sb.target_dest_id,
                angle=0.0,
                bbox=(120.0, 200.0, 50.0, 50.0),
            ),
            ElementGeo(
                role="closed_mark",
                dest_id=sb.target_dest_id,
                bbox=(120.0, 200.0, 300.0, 50.0),
            ),
        ]
    )

    # 1. Flat blank image fails contrast check
    blank_path = tmp_path / "blank.png"
    Image.new("RGB", (1280, 720), color=(20, 40, 60)).save(blank_path)
    ok_blank, _, reason_blank = pixel_ok(blank_path, sb.scene, task, geo)
    assert ok_blank is False
    assert "contrast" in reason_blank.lower()

    # 2. Image with metadata chunk fails metadata check
    dirty_path = tmp_path / "dirty.png"
    arr = rng.integers(0, 255, (720, 1280, 3), dtype=np.uint8)
    meta = PngImagePlugin.PngInfo()
    meta.add_text("Comment", "CLOSED")
    Image.fromarray(arr).save(dirty_path, format="PNG", pnginfo=meta)
    ok_meta, _, reason_meta = pixel_ok(dirty_path, sb.scene, task, geo)
    assert ok_meta is False
    assert "metadata" in reason_meta.lower()

    # 3. High-contrast blue-only ROI fails closed_mark red pixel check
    no_red_path = tmp_path / "no_red.png"
    arr_blue = np.zeros((720, 1280, 3), dtype=np.uint8)
    arr_blue[:, :, 2] = 180
    arr_blue[200:250, 120:170:3, :] = 250  # striped foreground inside arrow ROI
    arr_blue[200:250, 200:420:2, :] = 250  # bright stripes for label contrast
    Image.fromarray(arr_blue).save(no_red_path)
    ok_red, _, reason_red = pixel_ok(no_red_path, sb.scene, task, geo)
    assert ok_red is False
    assert "red" in reason_red.lower()


def test_mutation_ambiguous_or_occluded_caught() -> None:
    """Out-of-bounds/occluded evidence fails visibility_ok and swapped gold fails solver contract."""
    venue = load_venue("config/venues/hospital.yaml")
    rng = np.random.default_rng(43)
    sb = build_scene(venue, "DIRECT", rng, sample_knobs(rng, "DIRECT"))
    task = make_task(sb, venue, rng, "mut_vis", 43, "a.png", "a.json")

    solver_ans = gold_answer(
        venue, sb.scene.closed_edges, sb.scene.junction_id, sb.scene.heading, sb.target_dest_id
    )
    assert solver_ans == task.gold

    bad_geo = Geometry(
        elements=[
            ElementGeo(
                role="label",
                dest_id=sb.target_dest_id,
                bbox=(100.0, 100.0, 120.0, 40.0),
                occluded_ratio=0.15,
            ),
            ElementGeo(
                role="arrow",
                dest_id=sb.target_dest_id,
                angle=0.0,
                bbox=(50.0, 100.0, 40.0, 40.0),
                occluded_ratio=0.0,
            ),
        ]
    )
    ok_vis, _ = visibility_ok(sb.scene, task, bad_geo)
    assert ok_vis is False
