"""Disposable site smoke test. Invoke only through run.sh."""

import frappe

from imaging_refs.dicom_json import from_dicom_json
from imaging_refs.frappe_hooks import before_submit


def create_type(name, specs, child=False):
    fields = [
        {
            "fieldname": key,
            "label": key.replace("_", " ").title(),
            "fieldtype": kind,
            "options": options,
            "reqd": 1,
        }
        for key, kind, options in specs
    ]
    permissions = (
        []
        if child
        else [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "submit": 1}
        ]
    )
    frappe.get_doc(
        {
            "doctype": "DocType",
            "name": name,
            "module": "Custom",
            "custom": 1,
            "istable": int(child),
            "is_submittable": int(not child),
            "fields": fields,
            "permissions": permissions,
        }
    ).insert()


def exercise():
    study = ("study_uid", "Data", None)
    ids = [("series_uid", "Data", None), ("instance_uid", "Data", None)]
    create_type("Imaging Source", [study, *ids, ("frame_count", "Int", None)])
    create_type(
        "Imaging Evidence",
        [("source", "Link", "Imaging Source"), *ids, ("frame_number", "Int", None)],
        child=True,
    )
    create_type("Imaging Report", [study, ("evidence", "Table", "Imaging Evidence")])
    metadata = from_dicom_json(
        {
            "00080018": {"vr": "UI", "Value": ["2.25.103"]},
            "0020000D": {"vr": "UI", "Value": ["2.25.101"]},
            "0020000E": {"vr": "UI", "Value": ["2.25.102"]},
            "00280008": {"vr": "IS", "Value": ["12"]},
        }
    )
    source = frappe.get_doc({"doctype": "Imaging Source", **vars(metadata)}).insert()
    source.submit()
    frappe.db.commit()

    def report(frame=12, study_uid="2.25.101"):
        doc = frappe.new_doc("Imaging Report")
        doc.study_uid = study_uid
        doc.append(
            "evidence",
            {
                "source": source.name,
                "series_uid": "2.25.102",
                "instance_uid": "2.25.103",
                "frame_number": frame,
            },
        )
        doc.insert()
        return doc

    for args, reason in [
        ({"frame": 13}, "Frame exceeds"),
        ({"study_uid": "2.25.999"}, "Study mismatch"),
    ]:
        draft = report(**args)
        try:
            draft.submit()
        except frappe.ValidationError as exc:
            if reason not in str(exc):
                raise
            frappe.db.rollback()
        else:
            raise AssertionError(f"Expected rejection for {reason}")
    valid = report()
    frappe.set_user("Guest")
    try:
        before_submit(valid)
    except frappe.ValidationError as exc:
        if "Image source unavailable" not in str(exc):
            raise
    else:
        raise AssertionError("Guest could read a restricted image source")
    finally:
        frappe.set_user("Administrator")
    print("PASS: read permission enforced with a real Guest session.")
    valid.submit()
    valid.reload()
    if valid.docstatus != 1:
        raise AssertionError("Expected submitted report")
    print(
        "PASS: real Frappe rejected two inconsistent reports and submitted the valid report."
    )


if __name__ == "__main__":
    frappe.init(site="synthetic.localhost")
    try:
        frappe.connect()
        exercise()
    finally:
        frappe.destroy()
