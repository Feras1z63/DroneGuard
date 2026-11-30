"""Read-only ArduPilot SITL receiver. Stop with Ctrl-C to close the JSONL stream."""
import datetime as dt
import json
import math
import sys
import time
from pymavlink import mavutil

def main(path):
    link = mavutil.mavlink_connection("udpin:127.0.0.1:14551", dialect="ardupilotmega")
    last = {}
    with open(path, "x", encoding="utf-8", buffering=1) as out:
        try:
            while True:
                m=link.recv_match(blocking=True, timeout=2)
                record=dict(received_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                            rx_mono_ns=time.monotonic_ns(),mission_id="SIM-01")
                if m is None:
                    record["kind"]="receive_timeout"
                elif m.get_type()=="BAD_DATA":
                    record["kind"]="decode_error"
                else:
                    src=(m.get_srcSystem(),m.get_srcComponent())
                    seq=m.get_seq()
                    delta=(seq-last[src])%256 if src in last else None
                    last[src]=seq
                    record.update(kind=m.get_type(),sysid=src[0],compid=src[1],
                                  seq=seq,sequence_delta=delta)
                    if m.get_type()=="GLOBAL_POSITION_INT":
                        record.update(boot_ms=m.time_boot_ms, lat_deg=m.lat/1e7, lon_deg=m.lon/1e7,
                                      alt_msl_m=m.alt/1000, rel_home_m=m.relative_alt/1000,
                                      ground_speed_mps=math.hypot(m.vx,m.vy)/100)
                    elif m.get_type()=="HEARTBEAT":
                        record.update(mode=mavutil.mode_string_v10(m),system_status=m.system_status,
                                      armed=bool(m.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED))
                    elif m.get_type() in ("SYSTEM_TIME","GPS_RAW_INT"):
                        record["payload"]=m.to_dict()
                out.write(json.dumps(record)+"\n")
        except KeyboardInterrupt:
            pass
        finally:
            link.close()

if __name__=="__main__":
    main(sys.argv[1])
