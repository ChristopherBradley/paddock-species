#!/usr/bin/env python3
"""Per-year SU accounting for the multi-year 9 km national run.

Reads the orchestrator's own job ledgers ($ORCH/ledger_<year>.txt, one PBS job id per line)
rather than run_national.sh's $M/chunkjobs.txt, because `presegment` deletes and rebuilds
chunkjobs.txt on every pass -- so after a second pass that file names only the jobs of the
LAST pass and undercounts the year. The ledgers are append-and-dedup, so they survive passes.

A job's SU is read from its PBS epilogue ("Service Units:" in
/scratch/xe2/cb8590/paddock-species-logs/<id>.gadi-pbs.OU), which exists only once the job has
ENDED. Live jobs therefore contribute 0 -- every number here is billed-so-far, never a forecast.
"""
import json, os, re, sys

LOGS = "/scratch/xe2/cb8590/paddock-species-logs"
ORCH = "/scratch/xe2/cb8590/paddock-species-data/derived/orch"
SU_RE = re.compile(r"Service Units:\s*([0-9.]+)")
EX_RE = re.compile(r"Exit Status:\s*(-?\d+)")


def job_facts(jid):
    """(su, exit_status) for one job id; (0.0, None) while it is still running."""
    p = f"{LOGS}/{jid}.gadi-pbs.OU"
    try:
        txt = open(p, errors="replace").read()
    except OSError:
        return 0.0, None
    m, e = SU_RE.search(txt), EX_RE.search(txt)
    return (float(m.group(1)) if m else 0.0), (int(e.group(1)) if e else None)


def year_cost(year):
    led = f"{ORCH}/ledger_{year}.txt"
    if not os.path.exists(led):
        return {"year": year, "su": 0.0, "jobs": 0, "ended": 0, "failed": []}
    ids, seen = [], set()
    for line in open(led):
        jid = line.strip().split()[0] if line.strip() else ""
        if jid and jid not in seen:
            seen.add(jid)
            ids.append(jid)
    su = 0.0
    ended = 0
    failed = []
    for jid in ids:
        s, ex = job_facts(jid)
        su += s
        if ex is not None:
            ended += 1
            if ex != 0:
                failed.append(f"{jid}:{ex}")
    return {"year": year, "su": round(su, 2), "jobs": len(ids), "ended": ended, "failed": failed}


if __name__ == "__main__":
    years = sys.argv[1:] or []
    rows = [year_cost(y) for y in years]
    total = round(sum(r["su"] for r in rows), 2)
    print(json.dumps({"years": rows, "total_su": total}, indent=None))
