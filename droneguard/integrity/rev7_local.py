"""Rev7 core: verify preserved local commitments, not checkpoint receipts.

A pinned-server session grant is still required to authenticate the chain root.
No per-checkpoint receipt, receipt timestamp, nonce chain or server end receipt
is consumed. This is NOT evidence of independent capture time or remote anchoring.
Run on a quiescent evidence copy; the caller must not modify it during analysis.
"""
from pathlib import Path
from collections import Counter
import re

from ..core import keys as K
from ..core.canonical import digest, file_sha256
from .verify import _load, _evidence_path, _raw_root

PROFILE = "rev7_core_local_v1"
LOCAL_OK = "LOCAL_VERIFIED"


def verify_local(flight_dir, trust, now_ms, *, flight_id=None):
    d = Path(flight_dir)
    fid = flight_id or d.name
    out = {"profile": PROFILE, "remote_receipt_eligibility": False,
           "flight_id": fid, "policy": {"bound_to_run": False},
           "session": {"session_id": None, "local_final": False, "complete": False},
           "segments": [], "findings": [], "chain": {}}

    def finding(code, **kw):
        out["findings"].append(dict(code=code, **kw))

    def signed(env, pub, kid):
        return env["signature"]["key_id"] == kid and K.verify_envelope(env, pub)

    def local_metadata(name):
        meta = d / "metadata"
        path = meta / name
        if meta.is_symlink() or path.is_symlink():
            raise ValueError("unsafe metadata path")
        return _load(path) if path.is_file() else None

    try:
        p, a = (local_metadata(n) for n in ("mission_rules.signed.json", "run_authorisation.json"))
        if trust.check(p, "custodian") != "VALID" or trust.check(a, "custodian") != "VALID":
            raise ValueError("policy or authorisation signature invalid")
        policy, auth = p["payload"], a["payload"]
        ph = digest(policy)
        if (auth.get("type") != "run_authorisation" or auth.get("flight_id") != fid
                or auth.get("policy_hash") != ph or auth.get("mission_id") != policy.get("mission_id")):
            raise ValueError("policy/run binding invalid")
        out["policy"] = dict(bound_to_run=True, policy_hash=ph, clock=auth["clock"],
                             evidence_link=auth.get("evidence_link"), software=auth.get("software"),
                             home=auth.get("home"))
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        finding("POLICY_NOT_TRUSTED", detail=str(error))
        return out

    try:
        enrol, req, grant = (local_metadata(n) for n in ("collector_enrolment.json", "session_request.json", "session_grant.json"))
        status, pub = K.check_enrolment(enrol, trust, now_ms)
        kid = auth["collector_key_id"]
        if status != "VALID" or K.key_id_of(K.unb64(pub)) != kid or not signed(req, pub, kid):
            raise ValueError("collector enrolment or session request invalid")
        q, g = req["payload"], grant["payload"]
        sid = q["session_id"]
        if (not isinstance(sid, str) or not sid or q.get("type") != "session_open"
                or q.get("flight_id") != fid or q.get("policy_hash") != ph
                or trust.check(grant, "server") != "VALID" or g.get("type") != "session_grant"
                or g.get("session_id") != sid or g.get("flight_id") != fid
                or g.get("request_digest") != digest(q)):
            raise ValueError("session root binding invalid")
        prev = digest(g)
        out["session"]["session_id"] = sid
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        finding("LOCAL_SESSION_UNBOUND", detail=str(error))
        return out

    chain_ok, final = True, False
    checkpoint_dir = d / "checkpoints"
    if checkpoint_dir.is_symlink():
        finding("LOCAL_CHAIN_INVALID", detail="unsafe checkpoint directory")
        return out
    paths = sorted(checkpoint_dir.glob("cp_*.json"))
    for seq, path in enumerate(paths, 1):
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("unsafe checkpoint file")
            env = _load(path)
            cp = env["payload"]
            if (path.name != f"cp_{seq:06d}.json" or final
                    or not signed(env, pub, kid) or cp.get("type") != "checkpoint"
                    or type(cp.get("seq")) is not int or cp.get("seq") != seq or cp.get("flight_id") != fid or cp.get("session_id") != sid
                    or cp.get("policy_hash") != ph or cp.get("mission_id") != policy["mission_id"]
                    or cp.get("prev_checkpoint_digest") != prev or cp.get("signing_key_id") != kid
                    or type(cp.get("final")) is not bool or not isinstance(cp.get("segments"), list)):
                raise ValueError("invalid local checkpoint signature, sequence or binding")
            prev = digest(cp)
            final = cp["final"]
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            chain_ok = False
            finding("LOCAL_CHAIN_INVALID", seq=seq, detail=str(error))
            break
        out["chain"][str(seq)] = {"checkpoint_digest": prev, "local_result": LOCAL_OK}
        for e in cp["segments"]:
            seg = {"segment_id": None, "source": None, "checkpoint_seq": seq,
                   "local_result": "ERROR"}
            try:
                name, source = e["segment_id"], e["source_id"]
                if not isinstance(name, str) or not isinstance(source, str):
                    raise ValueError("invalid segment identity")
                seg.update(segment_id=name, source=source)
                f = _evidence_path(d, name)
                if (source == "telemetry" and not re.fullmatch(r"telemetry/seg_\d+\.jsonl", name)
                        or source == "clock" and not re.fullmatch(r"clock/seg_\d+\.jsonl", name)
                        or source == "onboard_bin" and not re.fullmatch(r"onboard/[^/]+\.BIN", name)
                        or source == "video" and not name.startswith("video/")):
                    raise ValueError("source/path mismatch")
                if source not in ("telemetry", "clock", "onboard_bin", "video"):
                    raise ValueError("unsupported evidence source")
                if type(e.get("size")) is not int or e["size"] < 0 or not isinstance(e.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", e["sha256"]):
                    raise ValueError("invalid signed segment size or digest")
                if e.get("status") != "ok":
                    result = "FAILED_BEFORE_SUBMISSION"
                elif not f.is_file():
                    result = "MISSING_EVIDENCE"
                else:
                    observed, size = file_sha256(f)
                    result = LOCAL_OK if observed == e["sha256"] and size == e["size"] else "HASH_MISMATCH"
                seg["local_result"] = result
            except (KeyError, TypeError, ValueError, AttributeError, OSError, RuntimeError) as error:
                seg["detail"] = str(error)
            out["segments"].append(seg)
    # Reject all duplicate segment commitments, even identical ones. Do not let a dict overwrite hide one.
    counts = Counter(s["segment_id"] for s in out["segments"])
    for s in out["segments"]:
        if counts[s["segment_id"]] > 1:
            s["local_result"] = "DUPLICATE_SEGMENT"
        if s["local_result"] != LOCAL_OK:
            finding(s["local_result"], segment_id=s["segment_id"])
    try:
        raw = _raw_root(d)
        for path in sorted(raw.rglob("*")):
            if path.is_symlink():
                finding("ERROR", detail="symbolic link in raw evidence inventory", segment_id=path.relative_to(raw).as_posix())
            elif path.is_file() and path.relative_to(raw).as_posix() not in counts:
                finding("UNEXPECTED_EVIDENCE", segment_id=path.relative_to(raw).as_posix())
    except (OSError, ValueError, RuntimeError) as error:
        finding("ERROR", detail=str(error))
    out["session"]["local_final"] = bool(paths and chain_ok and final)
    if not out["session"]["local_final"]:
        finding("LOCAL_TAIL_UNKNOWN")
    return out
