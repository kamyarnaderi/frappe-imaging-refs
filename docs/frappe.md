# Check a report at submission

Use synthetic records on a disposable development site. To exercise the complete test setup, run the following command at the repository root with Docker and OpenSSL installed.

```sh
bash integration/run.sh
```

The script uses the Frappe bench in the ERPNext v16.64.1 image. It creates a new site, registers `imaging_refs` as an app and installs it. The [test script](../integration/site_test.py) creates the DocTypes below and checks the hook against real submissions. No existing site credentials are used. The site disappears when the script exits.

## 1. Prepare the schema

The app registers the event handler. It leaves DocType definitions and permissions to the host site. If reproducing the test manually, create these custom DocTypes in your own sandbox. Make the fields required and leave “Allow on Submit” off.

| DocType | Settings | Fields |
| --- | --- | --- |
| Imaging Source | Submittable | `study_uid`, `series_uid`, `instance_uid` (Data), `frame_count` (Int) |
| Imaging Evidence | Child table | `source` (Link to Imaging Source), `series_uid`, `instance_uid` (Data), `frame_number` (Int) |
| Imaging Report | Submittable | `study_uid` (Data), `evidence` (Table of Imaging Evidence) |

Give a source curator permission to create and submit sources. Give the report author read access to sources and permission to create and submit reports. Keep the two roles separate. Store the report coordinates when the reference is chosen. Fetching them again from the linked record at submission would make the comparison meaningless.

## 2. Connect the event

Use just one of these approaches.

- **Installed app.** The [container script](../integration/run.sh) puts the package on the bench Python path, registers it in the new bench’s app list and runs `bench --site synthetic.localhost install-app imaging_refs`. The app’s [hooks.py](../imaging_refs/hooks.py) already declares the handler.
- **Dependency of your existing app.** Install with `bench pip install /path/to/frappe-imaging-refs`. Expose the event handler under your installed app’s namespace. Frappe resolves dotted hook paths through installed apps.

For the dependency approach, add an adapter to `my_app/events.py`, replacing `my_app` with your own app name.

```python
from imaging_refs.frappe_hooks import before_submit

def validate_evidence(doc, method=None):
    before_submit(doc, method)
```

Merge the following into the existing app’s `hooks.py`, preserving any other handlers.

```python
doc_events = {
    "Imaging Report": {
        "before_submit": "my_app.events.validate_evidence",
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

The adapter loads each distinct source once per submission. It cannot cover direct database writes, subsequent cancellation, access through a separate viewer or simultaneous edits. Frappe may log or display errors outside this hook. Keep all testing synthetic. The unit tests use a test double. The site workflow uses the Frappe ORM and a temporary database. It exercises a privileged submission and a separate Guest read check. It cannot certify your own role configuration.
