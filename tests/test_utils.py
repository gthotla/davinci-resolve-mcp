from __future__ import annotations

import pytest

from src.utils.exceptions import ValidationError
from src.utils.parsers import frames_to_timecode, parse_json_response, timecode_to_frames
from src.utils.validators import require_non_empty, validate_frame_rate


class TestValidators:
    def test_require_non_empty_valid(self) -> None:
        assert require_non_empty("hello") == "hello"

    def test_require_non_empty_raises(self) -> None:
        with pytest.raises(ValidationError):
            require_non_empty("")

    def test_validate_frame_rate_valid(self) -> None:
        assert validate_frame_rate(24) == 24
        assert validate_frame_rate(29.97) == 29.97

    def test_validate_frame_rate_invalid(self) -> None:
        with pytest.raises(ValidationError):
            validate_frame_rate(10)


class TestParsers:
    def test_parse_json_response_plain(self) -> None:
        raw = '{"key": "value"}'
        assert parse_json_response(raw) == {"key": "value"}

    def test_parse_json_response_code_block(self) -> None:
        raw = '```json\n{"key": "value"}\n```'
        assert parse_json_response(raw) == {"key": "value"}

    def test_timecode_conversion_roundtrip(self) -> None:
        tc = "00:01:00:00"
        frames = timecode_to_frames(tc, 24)
        assert frames == 1440
        assert frames_to_timecode(frames, 24) == tc
