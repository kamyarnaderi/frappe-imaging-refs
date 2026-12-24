# Frappe Imaging Refs

[راهنمای فارسی](docs/fa.md) · [Frappe setup](docs/frappe.md) · [MIT license](LICENSE)

A report points to frame 12. Someone replaces the linked image with a different instance that also has 12 frames. A range check alone would let the report through.

This Python library compares the study, series and SOP instance identifiers saved with the report against an independent source record. Then it checks the frame number. The included Frappe hook runs these checks before a custom report is submitted.

**Scope** — An educational prototype for synthetic data only. It has no clinical validation. It does not interpret images, authenticate sources, identify patients, de-identify records or implement a DICOM viewer.

## Run the offline example

Clone the project and run these commands from its root with Python 3.10 or later. No Frappe site, network connection or image files are needed for the demo.

```sh
python -m imaging_refs
python -m unittest discover -s tests -v
```

```text
PASS   Frame 12 of 12
BLOCK  A different study - Study mismatch.
BLOCK  A stale image link - Instance mismatch.
BLOCK  Frame 13 of 12 - Frame exceeds the instance frame count.
```

## Try a synthetic DICOM dataset

Install the optional dependency in a virtual environment with `python -m pip install '.[dicom]'`. Run the tests again to include the pydicom test.

```python
from pydicom.dataset import Dataset
from imaging_refs import Source, check

image = Dataset()
image.StudyInstanceUID = "2.25.101"
image.SeriesInstanceUID = "2.25.102"
image.SOPInstanceUID = "2.25.103"
image.NumberOfFrames = 12

check(
    Source.from_dataset(image),
    study_uid="2.25.101",
    series_uid="2.25.102",
    instance_uid="2.25.103",
    frame=12,
)
```

Change the instance in the call to `"2.25.104"` to trigger `InvalidReference`. The library uses [one-based DICOM frame numbers](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_10.3.html). A missing NumberOfFrames defaults to one. The example uses a frame within one instance, never an index into a list of files.

## Connect a Frappe sandbox

The [integration guide](docs/frappe.md) defines three custom DocTypes and shows how to register the hook in an existing app. The adapter checks read permission and source submission status. Tests exercise a simulated Frappe API. A live site integration test is still needed.

A successful check only means the supplied fields agree. An incorrect source record, a coordinated change to both sides, or a later change to the source can escape detection. UID checks cover basic text format and length only.

## Contribute

A useful first contribution is a small synthetic example that breaks a check. Include the expected result and a regression test. Please keep real identifiers, screenshots, logs, exports, scans and company material out of issues and pull requests. All examples here are invented.
