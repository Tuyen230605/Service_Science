"""Kiem tra bo sung sau buoi ra soat (Muc 6, 8): lap lai nhieu lan, tach nguyen nhan,
va A2 khi chi khach DA PHAI CHO moi kip tra truoc.

Chay tu thu muc goc repo (sau run_analysis va r3_analysis):
    python -m FinalProject.analysis.review_checks

Khong sua simulate.py, run_analysis.py, r3_analysis.py; chi doc tham so va ham cua chung.
Moi so lieu la ket qua mo phong voi tham so gia dinh.

Ba viec:
  [1] Lap lai 30 lan, moi lan 20 ngay voi seed khac nhau: trung binh va khoang tin cay 95%
      cua cac chi so gio 17-19, them phan vi 90% thoi gian cho va muc su dung nhan luc.
  [2] Tach nguyen nhan: giu 6 nguoi co dinh nhung bo pha thanh toan ("A0 + tra truoc").
  [3] A2 sat quy tac hon: khach chi tra truoc khi da cho it nhat PREPAY_MIN_WAIT phut;
      xe khong phai cho (hoac cho qua ngan) van tra tai tru nhu AS-IS. Thu ty le dung
      ung dung 100% va 50% trong so khach du thoi gian.

Dau ra: tables/r3_replications.tex, analysis/data/review_checks_log.txt
"""
from __future__ import annotations

import heapq
import os

import numpy as np

import FinalProject.analysis.run_analysis as ra
import FinalProject.analysis.r3_analysis as r3
from FinalProject.analysis.simulate import SimConfig, Request, summarize, _generate_arrivals, _servers_at

REPS = 30
PREPAY_MIN_WAIT = 0.5          # G: can khoang 30 giay de thao tac tra tren ung dung


def _lognormal_unit(rng, cv):
    """He so nhan co trung binh 1 va CV cho truoc (lognormal), giong simulate._service_sample."""
    if abs(cv - 1.0) < 1e-9:
        return float(rng.exponential(1.0))
    s2 = np.log(1.0 + cv ** 2)
    return float(rng.lognormal(-s2 / 2.0, np.sqrt(s2)))


def run_day_prepay(cfg: SimConfig, rng, day, start_rid, svc_full, svc_pump, adopt, min_wait):
    """Nhu simulate.run_day, nhung thoi gian o tru chon LUC BAT DAU phuc vu:
    khach dung ung dung VA da cho >= min_wait phut thi chi con pha bom; con lai nhu AS-IS."""
    reqs = _generate_arrivals(rng, cfg, day, start_rid)
    z = {r.rid: _lognormal_unit(rng, cfg.cv_service) for r in reqs}
    uses_app = {r.rid: rng.uniform() < adopt for r in reqs}
    busy, waiting = [], []
    i, n = 0, len(reqs)
    busy_minutes = 0.0
    prepaid = 0

    def try_start(now):
        nonlocal busy_minutes, prepaid
        while waiting and len(busy) < _servers_at(cfg, now):
            _, _, req = heapq.heappop(waiting)
            ok = uses_app[req.rid] and (now - req.t_arrival) >= min_wait
            prepaid += ok
            req.service = (svc_pump if ok else svc_full)[req.priority] * z[req.rid]
            req.t_start = now
            req.t_end = now + req.service
            busy_minutes += req.service
            heapq.heappush(busy, req.t_end)

    next_shift = 60.0 if len(cfg.servers_by_hour) > 1 else float("inf")
    while i < n or waiting or busy:
        t_arr = reqs[i].t_arrival if i < n else float("inf")
        t_dep = busy[0] if busy else float("inf")
        t = min(t_arr, t_dep, next_shift)
        while busy and busy[0] <= t:
            heapq.heappop(busy)
        if t == next_shift:
            next_shift += 60.0
            if next_shift >= 60.0 * len(cfg.servers_by_hour):
                next_shift = float("inf")
        try_start(t)
        while i < n and reqs[i].t_arrival == t:
            if cfg.balk_queue is not None and len(waiting) >= cfg.balk_queue:
                reqs[i].balked = True
            else:
                heapq.heappush(waiting, ((0, reqs[i].t_arrival), reqs[i].rid, reqs[i]))
            i += 1
            try_start(t)
    return reqs, busy_minutes, prepaid


def run_prepay(servers, seed, adopt, min_wait=PREPAY_MIN_WAIT, days=ra.DAYS):
    cfg = ra.sim_config(servers, ra.SERVICE_ASIS, days=days, seed=seed)
    rng = np.random.default_rng(seed)
    out, busy, pre, rid = [], 0.0, 0, 1
    for d in range(1, days + 1):
        reqs, b, p = run_day_prepay(cfg, rng, d, rid, ra.SERVICE_ASIS, ra.SERVICE_TOBE, adopt, min_wait)
        out += reqs
        busy += b
        pre += p
        rid += len(reqs)
    served = sum(not r.balked for r in out)
    return out, busy / (days * sum(servers) * 60.0), pre / served


def metrics(reqs, util):
    s = summarize(reqs, ra.TARGET_T)
    pk = [r for r in reqs if ra.PEAK[0] * 60 <= r.t_arrival < ra.PEAK[1] * 60]
    ps = summarize(pk, ra.TARGET_T)
    return {"Wq": s["Wq_mean"], "peak_P": 100 * ps["P_wait_gt_target"], "peak_balk": 100 * ps["balk_rate"],
            "peak_p90": ps["Wq_p90"], "util": 100 * util}


def ci(xs):
    xs = np.asarray(xs, float)
    m = xs.mean()
    h = 1.96 * xs.std(ddof=1) / np.sqrt(len(xs))
    return m, h


def main():
    log = []

    def say(msg=""):
        print(msg)
        log.append(msg)

    req1, _ = r3.requirement(ra.MEAN_SERVICE_ASIS)
    req2, _ = r3.requirement(ra.MEAN_SERVICE_TOBE)
    sv = {"A0": ra.SERVERS_ASIS, "A1": r3.shift_plan(req1)["servers"], "A2": r3.shift_plan(req2)["servers"]}

    cases = [
        ("A0", "A0: 6 người cố định", sv["A0"], ra.SERVICE_ASIS, None),
        ("A0p", "A0 + trả trước (giữ 6 người)", sv["A0"], ra.SERVICE_TOBE, None),
        ("A1", "A1: lịch ca theo giờ", sv["A1"], ra.SERVICE_ASIS, None),
        ("A2", "A2: mọi xe bỏ pha thanh toán", sv["A2"], ra.SERVICE_TOBE, None),
        ("A2w", "A2: chỉ xe đã chờ mới trả trước", sv["A2"], None, 1.0),
        ("A2w50", "A2: như trên, một nửa dùng ứng dụng", sv["A2"], None, 0.5),
    ]
    res = {k: [] for k, *_ in cases}
    share = {k: [] for k, *_ in cases}
    for rep in range(REPS):
        seed = ra.SEED + 1000 * (rep + 1)
        for key, _, servers, svc, adopt in cases:
            if adopt is None:
                reqs, u = r3.run(ra.sim_config(servers, svc, days=ra.DAYS, seed=seed))
                res[key].append(metrics(reqs, u["utilization"]))
            else:
                reqs, u, pre = run_prepay(servers, seed, adopt)
                res[key].append(metrics(reqs, u))
                share[key].append(pre)

    say(f"[1-3] {REPS} lan lap x {ra.DAYS} ngay; trung binh +- nua khoang tin cay 95%")
    cols = ("Wq", "peak_P", "peak_balk", "peak_p90", "util")
    summary = {}
    for key, lab, *_ in cases:
        summary[key] = {c: ci([r[c] for r in res[key]]) for c in cols}
        rng_P = (min(r["peak_P"] for r in res[key]), max(r["peak_P"] for r in res[key]))
        rng_B = (min(r["peak_balk"] for r in res[key]), max(r["peak_balk"] for r in res[key]))
        extra = f" | ty le xe tra truoc {100*np.mean(share[key]):.1f}%" if share[key] else ""
        say(f"    {key:6s} " + " ".join(f"{c} {summary[key][c][0]:.2f}+-{summary[key][c][1]:.2f}" for c in cols)
            + f" | P>5 17-19 min-max {rng_P[0]:.2f}-{rng_P[1]:.2f} | bo di min-max {rng_B[0]:.2f}-{rng_B[1]:.2f}"
            + f" | so lan P>5 vuot 5%: {sum(r['peak_P'] > 5 for r in res[key])}/{REPS}"
            + f" | so lan bo di vuot 1%: {sum(r['peak_balk'] > 1 for r in res[key])}/{REPS}" + extra)

    def cell(m, h, nd=1):
        return f"{m:.{nd}f} $\\pm$ {h:.{nd}f}"

    path = os.path.join(ra.TABLES, "r3_replications.tex")
    with open(path, "w", encoding="utf-8") as f:
        f.write("% Sinh tu analysis/review_checks.py; khong sua tay.\n")
        f.write("\\begin{tabular}{@{}lccccc@{}}\n\\toprule\n")
        f.write("Phương án & \\shortstack{Chờ TB cả ngày\\\\(phút)} & \\shortstack{Chờ quá 5 phút\\\\17--19 (\\%)} & "
                "\\shortstack{Bỏ đi\\\\17--19 (\\%)} & \\shortstack{$W_q^{90}$ 17--19\\\\(phút)} & "
                "\\shortstack{Nhân viên\\\\bận (\\%)} \\\\\n\\midrule\n")
        f.write("Ngưỡng & $\\le 2$ & $\\le 5$ & $\\le 1$ & -- & -- \\\\\n\\midrule\n")
        for key, lab, *_ in cases:
            s = summary[key]
            f.write(lab + " & " + " & ".join([cell(*s["Wq"], 2), cell(*s["peak_P"]), cell(*s["peak_balk"]),
                                               cell(*s["peak_p90"]), cell(*s["util"])]) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}\n")
    say(f"\nDa ghi {path}")
    with open(os.path.join(ra.DATA, "review_checks_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
