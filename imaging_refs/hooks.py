"""Optional hook registration for a site with the custom Imaging Report schema."""

app_name = "imaging_refs"
app_title = "Frappe Imaging Refs"
app_publisher = "Kamyar Naderi"
app_description = "Check references in synthetic imaging reports"
app_license = "MIT"

doc_events = {
    "Imaging Report": {"before_submit": "imaging_refs.frappe_hooks.before_submit"}
}
