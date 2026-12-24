"""Read the reference fields of one in-memory DICOM JSON metadata object."""

import re
from collections.abc import Mapping

from . import InvalidReference, Source


def _one(obj, tag, vr):
    entry = obj.get(tag)
    if not isinstance(entry, Mapping) or entry.get("vr") != vr:
        raise InvalidReference(f"Missing or invalid DICOM attribute {tag}.")
    values = entry.get("Value")
    if (
        not isinstance(values, list)
        or len(values) != 1
        or "BulkDataURI" in entry
        or "InlineBinary" in entry
    ):
        raise InvalidReference(f"Expected one inline value for {tag}.")
    return values[0]


def from_dicom_json(metadata: Mapping) -> Source:
    """Extract four reference fields. Never fetch bulk data or retain the dataset."""
    if not isinstance(metadata, Mapping):
        raise InvalidReference("Expected one DICOM JSON metadata object.")
    frames = 1
    if "00280008" in metadata:
        frames = _one(metadata, "00280008", "IS")
        if isinstance(frames, str):
            if len(frames) > 12 or not re.fullmatch(r" *[+]?[0-9]+ *", frames):
                raise InvalidReference("Invalid Number of Frames.")
            frames = int(frames)
        if type(frames) is not int or not 1 <= frames <= 2147483647:
            raise InvalidReference("Invalid Number of Frames.")
    return Source(
        _one(metadata, "0020000D", "UI"),
        _one(metadata, "0020000E", "UI"),
        _one(metadata, "00080018", "UI"),
        frames,
    )


def index_instances(instances) -> dict[str, Source]:
    """Build a lookup by SOP Instance UID, rejecting ambiguous duplicates."""
    result = {}
    for metadata in instances:
        source = from_dicom_json(metadata)
        if source.instance_uid in result:
            raise InvalidReference("Duplicate SOP Instance UID.")
        result[source.instance_uid] = source
    if not result:
        raise InvalidReference("No instances supplied.")
    return result
