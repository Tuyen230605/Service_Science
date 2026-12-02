"""Demo tuong tac cho bao cao Nhom 8: keo tha tham so, xem tung buoc tinh.

Chay tu thu muc goc repo:
    .venv/bin/python -m FinalProject.demo.server          # mo http://localhost:8000
    .venv/bin/python -m FinalProject.demo.server --port 8080

Server chi dung lai ma cua bao cao, khong viet lai cong thuc:
  - queueing.py      : Erlang C (M/M/c) cho tung gio
  - run_analysis.py  : tham so mac dinh, nguong, chi phi
  - r3_analysis.py   : ghep lich ca bang quy hoach nguyen (MILP)
  - simulate.py      : mo phong su kien roi rac (DES)
Moi so la ket qua mo hinh voi tham so gia dinh, khong phai du lieu do thuc.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import FinalProject.analysis.queueing as q
import FinalProject.analysis.r3_analysis as r3
import FinalProject.analysis.run_analysis as ra
from FinalProject.analysis.simulate import SimConfig, run, summarize

HERE = os.path.dirname(os.path.abspath(__file__))
H = ra.HOURS
NAMES = ("A0", "A1", "A2")


def defaults() -> dict:
    return {
        "hn_m3_month": ra.HN_PETROL_M3_MONTH,
        "stores": ra.HN_STORES,
        "days_per_month": ra.DAYS_PER_MONTH,
        "moto_volume_share": ra.MOTO_VOLUME_SHARE,
        "litres_car": ra.LITRES_PER_VISIT[1],
        "litres_moto": ra.LITRES_PER_VISIT[2],
        "hourly_share": list(ra.HOURLY_SHARE),
        "demand_scale": 1.0,
        "service_car": ra.SERVICE_ASIS[1],
        "service_moto": ra.SERVICE_ASIS[2],
        "pay_share": ra.PAY_SHARE,
        "adoption": 1.0,
        "cv": ra.CV_SERVICE,
        "balk_queue": ra.BALK_QUEUE,
        "target_wq": ra.TARGET_WQ_MEAN,
        "target_t": ra.TARGET_T,
        "target_tail": ra.TARGET_TAIL,
        "c_max": ra.C_MAX,
        "pt_max": r3.PT_MAX,
        "cost_hour": ra.COST_PER_SERVER_HOUR,
        "tech_day": ra.TECH_COST_DAY,
        "servers_a0": list(ra.SERVERS_ASIS),
        "sim_days": ra.DAYS,
        "seed": ra.SEED,
    }


def _num(x):
    """JSON khong co inf/nan: doi thanh None."""
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def _clean(obj):
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if hasattr(obj, "tolist"):        # numpy mang hoac so
        return _clean(obj.tolist())
    return _num(obj)


def model(p: dict) -> dict:
    """Dung lai chuoi tinh cua bao cao voi bo tham so p."""
    d = defaults()
    d.update(p or {})
    p = d

    # --- [0] hieu chinh quy mo nhu cau (run_analysis.py, dong 39-46)
    litres_store_day = p["hn_m3_month"] * 1000 / p["stores"] / p["days_per_month"]
    visits_car = litres_store_day * (1 - p["moto_volume_share"]) / p["litres_car"]
    visits_moto = litres_store_day * p["moto_volume_share"] / p["litres_moto"]
    visits_day = visits_car + visits_moto
    mix = {1: visits_car / visits_day, 2: visits_moto / visits_day}
    share = [max(0.0, float(s)) for s in p["hourly_share"]][:H]
    lam = [int(round(visits_day * w * p["demand_scale"])) for w in share]
    lam = [max(l, 1) for l in lam]

    # --- thoi gian phuc vu: AS-IS, va TO-BE voi ty le khach tra truoc
    svc_asis = {1: p["service_car"], 2: p["service_moto"]}
    pump_only = {k: v * (1 - p["pay_share"]) for k, v in svc_asis.items()}
    a = p["adoption"]
    svc_tobe = {k: a * pump_only[k] + (1 - a) * svc_asis[k] for k in svc_asis}
    es_asis = sum(mix[k] * svc_asis[k] for k in svc_asis)
    es_tobe = sum(mix[k] * svc_tobe[k] for k in svc_tobe)

    tw, tt, tail, cmax = p["target_wq"], p["target_t"], p["target_tail"], int(p["c_max"])

    def ok(m):
        return m["stable"] and m["Wq"] <= tw + 1e-9 and m["P_gt_target"] <= tail + 1e-12

    def full(lam_h, mu, c):
        m = q.metrics(lam_h, mu, c, tt)
        m["a"] = lam_h / mu
        m["P0"] = q.p_zero(lam_h, mu, c) if m["stable"] else None
        m["feasible"] = ok(m)
        return m

    def requirement(es):
        mu = 60.0 / es
        req, trace = [], []
        for h in range(H):
            rows = [full(lam[h], mu, c) for c in range(1, cmax + 1)]
            c_star = next((r["c"] for r in rows if r["feasible"]), None)
            req.append(c_star if c_star is not None else cmax)
            trace.append({"rows": rows, "c_star": c_star})
        return req, trace

    req1, trace1 = requirement(es_asis)
    req2, trace2 = requirement(es_tobe)

    # --- [2] ghep ca (r3_analysis.shift_plan, MILP)
    plans = {}
    for nm, req in (("A1", req1), ("A2", req2)):
        try:
            plans[nm] = r3.shift_plan(req, pt_max=int(p["pt_max"]))
            plans[nm]["error"] = None
        except Exception as e:  # khong ghep duoc
            plans[nm] = {"shifts": [], "cover": [0] * H, "paid": None, "n_ft": 0, "n_pt": 0,
                         "servers": list(req), "error": str(e)}

    servers = {"A0": [int(max(1, min(cmax, s))) for s in p["servers_a0"]][:H],
               "A1": plans["A1"]["servers"], "A2": plans["A2"]["servers"]}
    es = {"A0": es_asis, "A1": es_asis, "A2": es_tobe}
    paid = {"A0": sum(servers["A0"]),
            "A1": plans["A1"]["paid"], "A2": plans["A2"]["paid"]}
    tech = {"A0": 0, "A1": 0, "A2": p["tech_day"]}

    scen = {}
    for nm in NAMES:
        mu = 60.0 / es[nm]
        hours = [full(lam[h], mu, servers[nm][h]) for h in range(H)]
        tot = sum(lam)
        stable = all(m["stable"] for m in hours)
        pk = range(ra.PEAK[0], ra.PEAK[1])
        pk_l = sum(lam[h] for h in pk)
        scen[nm] = {
            "servers": servers[nm], "mean_service": es[nm], "mu": mu, "hours": hours,
            "paid": paid[nm], "tech": tech[nm],
            "cost": None if paid[nm] is None else paid[nm] * p["cost_hour"] + tech[nm],
            "Wq_day": sum(lam[h] * hours[h]["Wq"] for h in range(H)) / tot if stable else None,
            "P_gt_day": sum(lam[h] * hours[h]["P_gt_target"] for h in range(H)) / tot,
            "P_gt_peak": sum(lam[h] * hours[h]["P_gt_target"] for h in pk) / pk_l,
            "n_fail": sum(not m["feasible"] for m in hours),
            "util": sum(lam) * es[nm] / 60.0 / sum(servers[nm]),
        }

    return _clean({
        "params": p,
        "calib": {"litres_store_day": litres_store_day, "visits_car": visits_car,
                  "visits_moto": visits_moto, "visits_day": visits_day,
                  "mix_car": mix[1], "mix_moto": mix[2], "share_sum": sum(share)},
        "lambda": lam,
        "service": {"asis": svc_asis, "pump_only": pump_only, "tobe": svc_tobe,
                    "es_asis": es_asis, "es_tobe": es_tobe},
        "req": {"A1": req1, "A2": req2},
        "trace": {"A1": trace1, "A2": trace2},
        "plans": {nm: {k: plans[nm][k] for k in ("shifts", "cover", "paid", "n_ft", "n_pt", "error")}
                  for nm in plans},
        "scen": scen,
        "open_hour": ra.OPEN_HOUR, "peak": list(ra.PEAK),
    })


def simulate(p: dict) -> dict:
    """Mo phong DES ba phuong an voi cung dong xe den (cung seed)."""
    m = model(p)
    p = m["params"]
    lam = m["lambda"]
    mix = {1: m["calib"]["mix_car"], 2: m["calib"]["mix_moto"]}
    svc = {"A0": m["service"]["asis"], "A1": m["service"]["asis"], "A2": m["service"]["tobe"]}
    days = int(max(1, min(60, p["sim_days"])))
    out = {}
    t0 = time.time()
    for nm in NAMES:
        s_cls = {int(k): v for k, v in svc[nm].items()}
        cfg = SimConfig(hourly_lambda=lam, class_mix=mix,
                        mean_service_min=sum(mix[k] * s_cls[k] for k in s_cls),
                        cv_service=p["cv"], servers_by_hour=m["scen"][nm]["servers"],
                        days=days, seed=int(p["seed"]), service_by_class=s_cls,
                        balk_queue=int(p["balk_queue"]))
        reqs, util = run(cfg)
        tt = p["target_t"]
        s = summarize(reqs, tt)
        pk = summarize([r for r in reqs if ra.PEAK[0] * 60 <= r.t_arrival < ra.PEAK[1] * 60], tt)
        by_h = []
        for h in range(H):
            sub = [r for r in reqs if h * 60 <= r.t_arrival < (h + 1) * 60]
            sh = summarize(sub, tt) if any(not r.balked for r in sub) else None
            by_h.append(None if sh is None else {"Wq": sh["Wq_mean"], "P_gt": sh["P_wait_gt_target"],
                                                 "balk": sh["balk_rate"]})
        out[nm] = {"Wq": s["Wq_mean"], "P_gt": s["P_wait_gt_target"], "balk": s["balk_rate"],
                   "P_wait": s["P_wait_gt_0"], "Wq_p90": s["Wq_p90"],
                   "peak_Wq": pk["Wq_mean"], "peak_P": pk["P_wait_gt_target"],
                   "peak_balk": pk["balk_rate"], "util": util["utilization"],
                   "n": s["n_arrivals"], "by_hour": by_h}
    return _clean({"days": days, "seed": p["seed"], "elapsed": time.time() - t0, "scen": out})


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/api/defaults":
            return self._send(200, json.dumps(defaults()))
        self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            p = json.loads(self.rfile.read(n) or b"{}")
            if self.path == "/api/calc":
                return self._send(200, json.dumps(model(p)))
            if self.path == "/api/simulate":
                return self._send(200, json.dumps(simulate(p)))
            self._send(404, json.dumps({"error": "not found"}))
        except Exception as e:
            self._send(400, json.dumps({"error": f"{type(e).__name__}: {e}"}))

    def log_message(self, fmt, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Demo dang chay: http://localhost:{args.port}  (Ctrl+C de dung)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
