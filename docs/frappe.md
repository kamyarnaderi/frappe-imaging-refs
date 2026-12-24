# Check a report at submission

Use a disposable Frappe development site with synthetic records only. This package is a Python dependency for an existing custom app. It has no installer for DocTypes or permissions.

## 1. Prepare the app

Install the package in the bench environment with `bench pip install /path/to/frappe-imaging-refs`. Create these DocTypes in your own app. Use the exact field names below. Make the fields required and leave “Allow on Submit” off.

| DocType | Settings | Fields |
| --- | --- | --- |
| Imaging Source | Submittable | `study_uid`, `series_uid`, `instance_uid` (Data), `frame_count` (Int) |
| Imaging Evidence | Child table | `source` (Link to Imaging Source), `series_uid`, `instance_uid` (Data), `frame_number` (Int) |
| Imaging Report | Submittable | `study_uid` (Data), `evidence` (Table of Imaging Evidence) |

Give a source curator permission to create and submit sources. Give the report author read access to sources and permission to create and submit reports. Keep the two roles separate. Store the report coordinates when the reference is chosen. Fetching them again from the linked record at submission would make the comparison meaningless.

## 2. Register the event

Merge the following entry into your app's `hooks.py`. Preserve existing event handlers.

```python
doc_events = {
    "Imaging Report": {
        "before_submit": "imaging_refs.frappe_hooks.before_submit",
    },
}
```

Reload the development processes and clear your sandbox site's cache. See Frappe's [document events](https://docs.frappe.io/framework/user/en/python-api/hooks#doc-events) and [document permissions](https://docs.frappe.io/framework/user/en/api/document#doccheck_permission).

## 3. Exercise the boundary

1. Submit a synthetic source with study `2.25.101`, series `2.25.102`, instance `2.25.103` and 12 frames.
2. Start a report for study `2.25.101`. Add one evidence row linked to that source with the same series and instance and frame 13. Submission should fail on row 1.
3. Set the frame to 12 and change the row's instance to `2.25.104`. Submission should still fail.
4. Restore the original instance. Submission should now pass the hook.
5. On a new report, repeat with a draft source or another study. Expect a rejection.

## Limits

The adapter loads each distinct source once per submission. It cannot cover direct database writes, subsequent cancellation, access through a separate viewer or simultaneous edits. Frappe may log or display errors outside this hook. Keep all testing synthetic. The automated hook tests use a test double and do not exercise the Frappe ORM, site permissions or database transactions.
