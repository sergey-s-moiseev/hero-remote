"""Read the clip table and validate local FBX inputs.

Frame bounds are in 30 Hz source time. An empty end means the actual FBX endpoint.
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
import re


COLUMNS = (
    "id", "source", "start", "end", "loop", "moving", "mask", "contact_frame",
    "ground", "anchor_from", "anchor_to", "alternates", "purpose", "bake_rate", "return_frames",
)


@dataclass(frozen=True)
class Clip:
    id: str
    source: str
    start: int
    end: int | None
    loop: bool
    moving: bool
    mask: str
    contact_frame: int | None
    ground: bool
    anchor_from: int | None
    anchor_to: int | None
    alternates: tuple[str, ...]
    purpose: str
    bake_rate: float = 1.0
    return_frames: int = 0


def _flag(value):
    if value not in ("0", "1"):
        raise ValueError("flags must be 0 or 1")
    return value == "1"


def _optional_frame(value):
    return int(value) if value else None


def _parse(row):
    clip = Clip(
        row["id"], row["source"], int(row["start"]), _optional_frame(row["end"]),
        _flag(row["loop"]), _flag(row["moving"]), row["mask"], _optional_frame(row["contact_frame"]),
        _flag(row["ground"]), _optional_frame(row["anchor_from"]), _optional_frame(row["anchor_to"]),
        tuple(row["alternates"].split(",")) if row["alternates"] else (), row["purpose"],
        float(row.get("bake_rate") or 1), int(row.get("return_frames") or 0),
    )
    if not re.fullmatch(r"[a-z][a-z0-9_]*", clip.id):
        raise ValueError("invalid id")
    if clip.mask not in ("all", "upper"):
        raise ValueError("mask must be all or upper")
    if not 0 < clip.bake_rate <= 1:
        raise ValueError("bake rate must be greater than 0 and at most 1")
    if clip.return_frames < 0 or (clip.return_frames and not clip.loop):
        raise ValueError("return frames must be nonnegative and are only allowed on loops")
    if clip.start < 0 or (clip.end is not None and clip.start >= clip.end):
        raise ValueError("start and end must form a nonempty range")
    if clip.contact_frame is not None and (
        clip.contact_frame < clip.start or (clip.end is not None and clip.contact_frame > clip.end)
    ):
        raise ValueError("contact frame is outside clip")
    if clip.anchor_from is not None or clip.anchor_to is not None:
        if None in (clip.anchor_from, clip.anchor_to):
            raise ValueError("both anchor frames are required")
        if not clip.start <= clip.anchor_from <= clip.anchor_to or (clip.end is not None and clip.anchor_to > clip.end):
            raise ValueError("anchor range is outside clip")
    for source in (clip.source, *clip.alternates):
        if not re.fullmatch(r"[A-Za-z0-9_]+\.fbx", source):
            raise ValueError(f"invalid FBX filename: {source}")
    return clip


def read_clips(path):
    clips = {}
    with Path(path).open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if tuple(reader.fieldnames or ()) not in (COLUMNS, COLUMNS[:-2]):
            raise ValueError(f"{path}: unexpected clip table header")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("incorrect number of fields")
                clip = _parse(row)
                if clip.id in clips:
                    raise ValueError("duplicate id")
            except ValueError as error:
                raise ValueError(f"{path}:{reader.line_num}: {row['id'] or '<empty id>'}: {error}") from error
            clips[clip.id] = clip
    if not clips:
        raise ValueError(f"{path}: empty clip table")
    return clips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clip-set", type=Path, default=Path(__file__).with_name("animation_clips.tsv"))
    parser.add_argument("--clips", type=Path, required=True)
    args = parser.parse_args()
    try:
        clips = read_clips(args.clip_set)
        missing = [
            f"{clip.id}: missing FBX {source}"
            for clip in clips.values() for source in (clip.source, *clip.alternates)
            if not (args.clips / source).is_file()
        ]
        if missing:
            raise ValueError("\n".join(missing))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(f"{len(clips)} clips: primary and alternate FBX sources present")


if __name__ == "__main__":
    main()
