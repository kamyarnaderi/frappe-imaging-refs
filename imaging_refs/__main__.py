"""Run offline with python -m imaging_refs."""

from . import InvalidReference, Source, check


def main():
    source = Source("2.25.101", "2.25.102", "2.25.103", 12)
    link = {
        "study_uid": "2.25.101",
        "series_uid": "2.25.102",
        "instance_uid": "2.25.103",
        "frame": 12,
    }
    for label, changes in [
        ("Frame 12 of 12", {}),
        ("A different study", {"study_uid": "2.25.201"}),
        ("A stale image link", {"instance_uid": "2.25.203"}),
        ("Frame 13 of 12", {"frame": 13}),
    ]:
        try:
            check(source, **(link | changes))
        except InvalidReference as exc:
            print(f"BLOCK  {label} - {exc}")
        else:
            print(f"PASS   {label}")


if __name__ == "__main__":
    main()
