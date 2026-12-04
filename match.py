#!/usr/bin/env python3
"""Run one fixed ladder level against a bot, using the official env server."""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request

KIT = os.environ.get(
    "CK_KIT",
    "/Users/quyun/AI/makefun-work/ck/tiny-checkers-01-run-20261201-kit",
)
PRACTICE = os.path.join(KIT, "practice/trial-0/input/env/gauntlet.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", required=True)
    ap.add_argument("--level", default="depth-1")
    ap.add_argument("--games", type=int, default=24)
    ap.add_argument("--seed", default="11" * 32)
    ap.add_argument("--port", type=int, default=18181)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    args.bot = os.path.abspath(args.bot)

    base = json.load(open(PRACTICE))
    levels = {lv["id"]: lv for lv in base["ladder"]["levels"]}
    if args.level not in levels:
        sys.exit(f"unknown level {args.level}: {sorted(levels)}")
    level = levels[args.level]
    data = dict(base)
    data["schedule_seed"] = 12345
    data["house_seed"] = args.seed
    ladder = dict(base["ladder"])
    ladder["levels"] = [level]
    data["ladder"] = ladder
    data["plan"] = {
        "width": 1,
        "target": {
            "half_width": 1,
            "z": 1.645,
            "min_units": args.games,
            "max_units": args.games,
            "saturation": 0,
            "futility": None,
        },
    }

    work = tempfile.mkdtemp(prefix="ckmatch-")
    envdata = os.path.join(work, "env")
    envstate = os.path.join(work, "state")
    os.makedirs(envdata)
    os.makedirs(envstate)
    with open(os.path.join(envdata, "gauntlet.json"), "w") as f:
        json.dump(data, f)

    e = dict(os.environ)
    e.update(
        MAKEFUN_ENV_DATA_DIR=envdata,
        MAKEFUN_STATE_DIR=envstate,
        MAKEFUN_ENV_PORT=str(args.port),
        MAKEFUN_ENV_HOST="127.0.0.1",
    )
    srv = subprocess.Popen(
        ["node", os.path.join(KIT, "program/env/server.mjs")],
        env=e,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    ready = os.path.join(envstate, "ready")
    for _ in range(300):
        if os.path.exists(ready):
            break
        if srv.poll() is not None:
            print(srv.stderr.read()[-2000:])
            sys.exit("env server exited")
        time.sleep(0.05)
    else:
        sys.exit("env server did not become ready")

    e2 = dict(os.environ)
    e2["MAKEFUN_ENV_URL"] = f"http://127.0.0.1:{args.port}"
    t0 = time.time()
    bot = subprocess.run(
        [sys.executable, os.path.join(args.bot, "main.py")],
        env=e2,
        cwd=args.bot,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    dt = time.time() - t0
    srv.send_signal(signal.SIGTERM)
    try:
        srv.wait(timeout=10)
    except subprocess.TimeoutExpired:
        srv.kill()

    state_file = os.path.join(envstate, "export", "state.json")
    out = {"level": args.level, "seed": args.seed, "seconds": round(dt, 1)}
    if os.path.exists(state_file):
        st = json.load(open(state_file))
        games = st.get("games", [])
        tally = {"win": 0, "draw": 0, "loss": 0}
        for g in games:
            tally[g["outcome"]] = tally.get(g["outcome"], 0) + 1
        out.update(
            games=len(games),
            wins=tally["win"],
            draws=tally["draw"],
            losses=tally["loss"],
            reasons={r: sum(1 for g in games if g["reason"] == r) for r in {g["reason"] for g in games}},
            plies=round(sum(len(g["moves"]) for g in games) / max(1, len(games)), 1),
        )
    else:
        out["error"] = "no state export"
    out["stderr_tail"] = bot.stderr.strip().splitlines()[-6:]
    if args.json:
        print(json.dumps(out))
    else:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    if args.keep:
        print(f"kept {work}")
    else:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
