from tempfile import TemporaryDirectory
from pathlib import Path
from copy import deepcopy
from test_integrity import Rig

with TemporaryDirectory() as tmp:
    r = Rig(Path(tmp))
    r.anchored(3)
    assert r.cp.close("test") is not None

    original = r.export()

    cases = [
        ("Normal closure", True, True,
         ("VERIFIED", "VERIFIED", "VERIFIED", True)),
        ("Missing closure receipt", False, True,
         ("MISSING", "VERIFIED", "INCOMPLETE", False)),
        ("Missing closure and last receipt", False, False,
         ("MISSING", "MISSING_RECEIPT", "INCOMPLETE", False))
    ]

    for name, end, last, expected in cases:
        data = deepcopy(original)

        if not end:
            data["end"] = None

        if not last:
            data["checkpoints"] = data["checkpoints"][:-1]

        v = r.verify(export=data)

        actual = (
            v["session"]["end"],
            v["segments"][-1]["result"],
            v["summary"]["evidence_integrity"],
            v["session"]["complete"]
        )

        print("\nScenario:", name)
        print("Closure:", actual[0])
        print("Last segment:", actual[1])
        print("Evidence integrity:", actual[2])
        print("Session complete:", actual[3])

        assert actual == expected

        if not end:
            assert any(
                f["code"] == "CHAIN_INCOMPLETE"
                and "tail coverage is Unknown" in f["detail"]
                for f in v["findings"]
            )
            print("Tail coverage: Unknown")

        print("Test: PASS")

    print("\nSESSION CLOSURE TESTS: 3/3 PASS")
