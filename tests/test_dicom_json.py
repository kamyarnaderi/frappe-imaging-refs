import unittest

from imaging_refs import InvalidReference, Source, check
from imaging_refs.dicom_json import from_dicom_json, index_instances


def metadata(instance="2.25.103"):
    return {
        "00080018": {"vr": "UI", "Value": [instance]},
        "0020000D": {"vr": "UI", "Value": ["2.25.101"]},
        "0020000E": {"vr": "UI", "Value": ["2.25.102"]},
        "00280008": {"vr": "IS", "Value": [12]},
    }


class MetadataTests(unittest.TestCase):
    def test_find_by_instance_even_if_server_order_changes(self):
        for order in [
            (metadata(), metadata("2.25.104")),
            (metadata("2.25.104"), metadata()),
        ]:
            index = index_instances(iter(order))
            check(
                index["2.25.103"],
                study_uid="2.25.101",
                series_uid="2.25.102",
                instance_uid="2.25.103",
                frame=12,
            )

    def test_ambiguous_or_empty(self):
        for items in ([], [metadata(), metadata()]):
            with self.assertRaises(InvalidReference):
                index_instances(items)

    def test_omitted_count_defaults_to_one(self):
        obj = metadata()
        del obj["00280008"]
        self.assertEqual(from_dicom_json(obj).frame_count, 1)

    def test_integer_string(self):
        for value in ("12", "0012", " +12 ", 12):
            obj = metadata()
            obj["00280008"]["Value"] = [value]
            self.assertEqual(from_dicom_json(obj).frame_count, 12)

    def test_bad_frame_counts(self):
        for value in (
            0,
            1.5,
            True,
            None,
            "1.0",
            "۳",
            "-5",
            "1e2",
            "0" * 13,
            2147483648,
        ):
            obj = metadata()
            obj["00280008"]["Value"] = [value]
            with self.subTest(value=value), self.assertRaises(InvalidReference):
                from_dicom_json(obj)

    def test_malformed_tag(self):
        for entry in (
            None,
            {},
            {"vr": "IS"},
            {"vr": "UI", "Value": ["2.25.1"]},
            {"vr": "IS", "Value": []},
            {"vr": "IS", "Value": [1, 2]},
            {"vr": "IS", "Value": [1], "BulkDataURI": "unused"},
        ):
            with self.subTest(entry=entry), self.assertRaises(InvalidReference):
                from_dicom_json(metadata() | {"00280008": entry})

    def test_no_unrelated_attributes_in_result_or_errors(self):
        obj = metadata() | {"7FE00010": {"vr": "OB", "BulkDataURI": "NEVER-FETCH"}}
        self.assertEqual(
            from_dicom_json(obj), Source("2.25.101", "2.25.102", "2.25.103", 12)
        )
        with self.assertRaises(InvalidReference) as error:
            from_dicom_json(metadata("DO-NOT-ECHO"))
        self.assertNotIn("DO-NOT-ECHO", str(error.exception))

    def test_invalid_input(self):
        for value in (None, [metadata()], {}, {"00080018": {"Value": None}}):
            with self.assertRaises(InvalidReference):
                from_dicom_json(value)

    def test_pydicom_roundtrip(self):
        try:
            from pydicom.dataset import Dataset
        except ImportError:
            self.skipTest("Install the dicom extra to test pydicom")
        ds = Dataset.from_json(metadata())
        self.assertEqual(from_dicom_json(ds.to_json_dict()), Source.from_dataset(ds))
