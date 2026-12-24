# Contributing to Frappe Imaging Refs

Start with [the example](examples/check.py). Index two synthetic DICOM JSON instances. Both have frame 1, but only the chosen instance matches the report. A useful first contribution would be to work on this task from the [roadmap](README.md#roadmap).

> Add a three-instance study example with one deliberately duplicated UID.

Fork the repository and create a topic branch from `main`. Use a fresh Python 3.10+ virtual environment and run these commands from the root.

```sh
python -m pip install '.[dicom]'
python -m examples.check
python -m unittest discover -s tests -v
```

For integration changes, also run `bash integration/run.sh` with Docker and OpenSSL. Use only its disposable site. Name the checks you ran and any you skipped. For a bug fix, include a failing example and a regression test that passes after the change.

## Public feedback

Include the number of instances, expected rejection and field names. Never attach a dataset. Use English or Persian. Reproduce the issue with generated inputs. Keep private code, personal records, screenshots of real systems, credentials and logs out of issues and commits.

برای گزارش خطا، از مثال ساختگی استفاده کنید. لطفاً اطلاعات واقعی افراد یا شرکت‌ها را نفرستید.
