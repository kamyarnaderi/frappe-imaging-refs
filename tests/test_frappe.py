"""Contract tests with a small Frappe double, no server or database."""

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from imaging_refs.frappe_hooks import before_submit


def reject(message):
    raise ValueError(message)


class HookTests(unittest.TestCase):
    def setUp(self):
        self.image = SimpleNamespace(
            study_uid="2.25.11",
            series_uid="2.25.12",
            instance_uid="2.25.13",
            frame_count=4,
            docstatus=1,
            check_permission=Mock(),
        )
        self.frappe = SimpleNamespace(
            get_doc=Mock(return_value=self.image),
            throw=reject,
            _=str,
            PermissionError=PermissionError,
            DoesNotExistError=LookupError,
        )
        modules = patch.dict(sys.modules, frappe=self.frappe)
        modules.start()
        self.addCleanup(modules.stop)
        self.doc = SimpleNamespace(
            study_uid="2.25.11", evidence=[self.row(1), self.row(4)]
        )

    def row(self, frame):
        return SimpleNamespace(
            source="DEMO",
            series_uid="2.25.12",
            instance_uid="2.25.13",
            frame_number=frame,
        )

    def test_reads_once_per_source_per_submission(self):
        before_submit(self.doc, "before_submit")
        self.frappe.get_doc.assert_called_once_with("Imaging Source", "DEMO")
        self.image.check_permission.assert_called_once_with("read")
        self.image.docstatus = 2
        with self.assertRaisesRegex(ValueError, "must be submitted"):
            before_submit(self.doc)

    def test_second_row_checked(self):
        self.doc.evidence[1].frame_number = 5
        with self.assertRaisesRegex(ValueError, "row 2: Frame"):
            before_submit(self.doc)

    def test_independent_sources(self):
        self.doc.evidence[1].source = "OTHER"
        other = SimpleNamespace(**vars(self.image))
        other.study_uid = "2.25.21"
        self.frappe.get_doc.side_effect = [self.image, other]
        with self.assertRaisesRegex(ValueError, "row 2: Study"):
            before_submit(self.doc)

    def test_no_evidence(self):
        self.doc.evidence = []
        with self.assertRaisesRegex(ValueError, "required"):
            before_submit(self.doc)

    def test_missing_link(self):
        self.doc.evidence[0].source = ""
        with self.assertRaisesRegex(ValueError, "Missing image source"):
            before_submit(self.doc)
        self.frappe.get_doc.assert_not_called()

    def test_inaccessible(self):
        self.image.check_permission.side_effect = PermissionError("DEMO")
        with self.assertRaisesRegex(
            ValueError, "^Evidence row 1: Image source unavailable.$"
        ):
            before_submit(self.doc)

    def test_deleted(self):
        self.frappe.get_doc.side_effect = LookupError("DEMO")
        with self.assertRaisesRegex(
            ValueError, "^Evidence row 1: Image source unavailable.$"
        ):
            before_submit(self.doc)

    def test_draft(self):
        self.image.docstatus = 0
        with self.assertRaisesRegex(ValueError, "must be submitted"):
            before_submit(self.doc)
