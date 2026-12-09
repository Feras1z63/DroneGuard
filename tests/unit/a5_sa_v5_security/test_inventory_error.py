from pathlib import Path
from tempfile import TemporaryDirectory
from test_integrity import Rig

def test_inventory_error_cannot_be_verified():
    with TemporaryDirectory() as tmp:
        r = Rig(Path(tmp))
        r.anchored(3)
        assert r.cp.close("test") is not None

        original = r.verify()
        assert original["summary"]["evidence_integrity"] == "VERIFIED"

        target = Path(tmp) / "inventory_probe.txt"
        target.write_text("Synthetic test data")

        link = r.dir / "raw" / "unexpected_link.txt"
        link.symlink_to(target)

        result = r.verify()

        assert any(f["code"] == "ERROR" for f in result["findings"])
        assert result["summary"]["evidence_integrity"] == "INCOMPLETE"
