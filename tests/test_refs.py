import unittest
from dataclasses import replace
from types import SimpleNamespace

from imaging_refs import InvalidReference, Source, check

try:
    from pydicom.dataset import Dataset
except ImportError:
    Dataset = None


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.source = Source("2.25.101", "2.25.102", "2.25.103", 12)
        self.link = {
            "study_uid": "2.25.101",
            "series_uid": "2.25.102",
            "instance_uid": "2.25.103",
            "frame": 1,
        }

    def test_first_and_last(self):
        for frame in (1, 12):
            check(self.source, **(self.link | {"frame": frame}))

    def test_every_uid_matters(self):
        for key in ("study_uid", "series_uid", "instance_uid"):
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(InvalidReference, "mismatch"),
            ):
                check(self.source, **(self.link | {key: "2.25.901"}))

    def test_bad_frame(self):
        for value in (0, -1, 13, True, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(InvalidReference):
                check(self.source, **(self.link | {"frame": value}))

    def test_bad_source_count(self):
        for count in (False, None, "5", 0, -1, 1.5):
            with self.subTest(count=count), self.assertRaises(InvalidReference):
                replace(self.source, frame_count=count)

    def test_invalid_identifiers(self):
        for uid in ("", "1.02", "1.", "1..2", "1.۲", "1." + "9" * 63, None):
            with self.subTest(uid=uid), self.assertRaises(InvalidReference):
                replace(self.source, study_uid=uid)

    def test_error_omits_input(self):
        with self.assertRaises(InvalidReference) as error:
            check(self.source, **(self.link | {"study_uid": "DO-NOT-ECHO"}))
        self.assertNotIn("DO-NOT-ECHO", str(error.exception))

    def test_missing_dataset_fields(self):
        with self.assertRaises(InvalidReference):
            Source.from_dataset(SimpleNamespace())

    @unittest.skipIf(Dataset is None, "Install the dicom extra to test pydicom")
    def test_synthetic_dataset(self):
        ds = Dataset()
        ds.StudyInstanceUID = self.source.study_uid
        ds.SeriesInstanceUID = self.source.series_uid
        ds.SOPInstanceUID = self.source.instance_uid
        self.assertEqual(Source.from_dataset(ds).frame_count, 1)
        ds.NumberOfFrames = "12"
        self.assertEqual(Source.from_dataset(ds), self.source)
        check(Source.from_dataset(ds), **self.link)
