"""Small, offline checks for synthetic report-to-image links."""

import re
from dataclasses import dataclass


class InvalidReference(ValueError):
    """A fixed message that never interpolates a submitted value."""


def _uid(value: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 64:
        raise InvalidReference("Missing or invalid UID.")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))+", value):
        raise InvalidReference("Invalid UID format.")
    return value


def _positive(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise InvalidReference("Expected a positive whole number.")
    return value


@dataclass(frozen=True)
class Source:
    study_uid: str
    series_uid: str
    instance_uid: str
    frame_count: int

    def __post_init__(self):
        for uid in (self.study_uid, self.series_uid, self.instance_uid):
            _uid(uid)
        _positive(self.frame_count)

    @classmethod
    def from_dataset(cls, dataset):
        """Read only four attributes from an in-memory pydicom Dataset."""
        return cls(
            getattr(dataset, "StudyInstanceUID", None),
            getattr(dataset, "SeriesInstanceUID", None),
            getattr(dataset, "SOPInstanceUID", None),
            getattr(dataset, "NumberOfFrames", 1),
        )


def check(
    source: Source, *, study_uid: str, series_uid: str, instance_uid: str, frame: int
) -> None:
    """Compare a report's saved coordinates with an independent source record."""
    if _uid(study_uid) != source.study_uid:
        raise InvalidReference("Study mismatch.")
    if _uid(series_uid) != source.series_uid:
        raise InvalidReference("Series mismatch.")
    if _uid(instance_uid) != source.instance_uid:
        raise InvalidReference("Instance mismatch.")
    if _positive(frame) > source.frame_count:
        raise InvalidReference("Frame exceeds the instance frame count.")


__version__ = "0.2.0"
