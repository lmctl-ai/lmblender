"""Strict parser for lmblender's terminal LMCODE_RETURN frame."""
import json
from pathlib import Path


def parse_frame_text(text: str) -> dict:
    lines = text.splitlines()
    assert len(lines) == 3 and lines[0] == "LMCODE_RETURN_BEGIN" and lines[2] == "LMCODE_RETURN_END", (
        f"expected terminal LMCODE_RETURN frame, got: {text!r}"
    )
    return json.loads(lines[1])


def parse_frame_file(path) -> dict:
    return parse_frame_text(Path(path).read_text(encoding="utf-8"))
