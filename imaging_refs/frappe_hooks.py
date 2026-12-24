"""Register before_submit on a custom Imaging Report. See docs/frappe.md."""

from . import InvalidReference, Source, check


def _source(frappe, name):
    if not isinstance(name, str) or not name.strip():
        raise InvalidReference("Missing image source.")
    try:
        record = frappe.get_doc("Imaging Source", name)
        record.check_permission("read")
    except (frappe.DoesNotExistError, frappe.PermissionError):
        raise InvalidReference("Image source unavailable.") from None
    if record.docstatus != 1:
        raise InvalidReference("Image source must be submitted.")
    return Source(
        record.study_uid, record.series_uid, record.instance_uid, record.frame_count
    )


def before_submit(doc, method=None):
    """Check all rows at submission, caching only for this call and user."""
    import frappe

    if not doc.evidence:
        frappe.throw(frappe._("At least one image reference is required."))
    sources = {}
    for index, row in enumerate(doc.evidence, start=1):
        try:
            name = row.source
            if not isinstance(name, str) or name not in sources:
                sources[name] = _source(frappe, name)
            check(
                sources[name],
                study_uid=doc.study_uid,
                series_uid=row.series_uid,
                instance_uid=row.instance_uid,
                frame=row.frame_number,
            )
        except InvalidReference as exc:
            frappe.throw(frappe._("Evidence row {0}: {1}").format(index, str(exc)))
