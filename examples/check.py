from imaging_refs import InvalidReference, check
from imaging_refs.dicom_json import index_instances


def instance(uid):
    return {
        tag: {"vr": "UI", "Value": [value]}
        for tag, value in [
            ("0020000D", "2.25.101"),
            ("0020000E", "2.25.102"),
            ("00080018", uid),
        ]
    }


sources = index_instances([instance("2.25.103"), instance("2.25.104")])
target = sources["2.25.103"]
for uid in sources:
    try:
        check(
            target,
            study_uid=target.study_uid,
            series_uid=target.series_uid,
            instance_uid=uid,
            frame=1,
        )
    except InvalidReference as exc:
        assert uid != target.instance_uid and str(exc) == "Instance mismatch."
        print("Blocked the other instance")
    else:
        assert uid == target.instance_uid
        print("Accepted the original instance")
