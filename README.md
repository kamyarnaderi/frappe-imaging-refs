# Frappe Imaging Refs

[راهنمای فارسی](docs/fa.md) · [Frappe setup](docs/frappe.md) · [MIT license](LICENSE)

A report points to frame 12. Someone replaces the linked image with a different instance that also has 12 frames. A range check alone would let the report through.

This Python library compares the study, series and SOP instance identifiers saved with the report against an independent source record. Then it checks the frame number. The included Frappe hook runs these checks before a custom report is submitted.

**Scope** — An educational prototype for synthetic data only. It has no clinical validation. It does not interpret images, authenticate sources, identify patients, de-identify records or implement a DICOM viewer.

## Try multiple instances

Index two synthetic DICOM JSON instances. Both have frame 1, but only the chosen instance matches the report.

| Component | Tested environment |
| --- | --- |
| Runtime | Python 3.10+ · CI on 3.10 and 3.13 |
| Integration | Frappe v16 in `frappe/erpnext:v16.64.1` |

Run the [example](examples/check.py) from the repository root inside a fresh virtual environment. It uses only generated inputs.

```sh
python -m pip install '.[dicom]'
python -m examples.check
```

[Contribution guide](CONTRIBUTING.md) · [Roadmap](#roadmap) · [Test runs](https://github.com/kamyarnaderi/frappe-imaging-refs/actions) · [Give feedback](https://github.com/kamyarnaderi/frappe-imaging-refs/issues/new?template=feedback.md)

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

## Match references against DICOMweb metadata

An imaging server can return a series in a different order each time. Use the SOP Instance UID as a lookup key. This example runs offline and needs no external libraries.

```python
from imaging_refs import check
from imaging_refs.dicom_json import index_instances

metadata = [{
    "00080018": {"vr": "UI", "Value": ["2.25.103"]},
    "0020000D": {"vr": "UI", "Value": ["2.25.101"]},
    "0020000E": {"vr": "UI", "Value": ["2.25.102"]},
    "00280008": {"vr": "IS", "Value": ["12"]},
}]
sources = index_instances(metadata)
check(sources["2.25.103"], study_uid="2.25.101", series_uid="2.25.102",
      instance_uid="2.25.103", frame=12)
```

The [metadata reader](imaging_refs/dicom_json.py) extracts the study, series, SOP instance and frame count. It accepts a positive integer or integer string for the count, as described in the [DICOM JSON model](https://dicom.nema.org/medical/dicom/current/output/chtml/part18/sect_F.2.3.html). Use complete metadata. A missing count means one frame, even when a server omitted the attribute from a partial response. Malformed attributes and duplicate instances raise `InvalidReference`. A missing dictionary key raises `KeyError`. No URLs are fetched. The returned identifiers may still be sensitive.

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

Run `bash integration/run.sh` with Docker and OpenSSL for a disposable Frappe v16 site. The script starts MariaDB and Redis, installs the hook, creates three custom DocTypes and submits synthetic reports. It publishes no ports and removes its containers on exit. The [integration guide](docs/frappe.md) explains how to reproduce the checks.

The [unit tests](tests) cover invalid references, permission errors, metadata parsing and a pydicom round trip. The [site workflow](https://github.com/kamyarnaderi/frappe-imaging-refs/actions/workflows/site.yml) exercises the real document lifecycle separately.

A successful check only means the supplied fields agree. An incorrect source record, a coordinated change to both sides, or a later change to the source can escape detection. UID checks cover basic text format and length only.

## Contribute

A useful first contribution is a small synthetic example that breaks a check. Include the expected result and a regression test. Please keep real identifiers, screenshots, logs, exports, scans and company material out of issues and pull requests. All examples here are invented.

## Roadmap

- [ ] Add a three-instance study example with one deliberately duplicated UID.
- [ ] Report all mismatched rows together, preserving their positions and omitting identifiers.

These are proposed changes. Please discuss scope in an issue before starting a larger change.
