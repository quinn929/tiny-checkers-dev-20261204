import importlib.util
import random
import struct
import sys


def load(path):
    spec = importlib.util.spec_from_file_location("eng", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def root(eng, b, w, k, side, quiet, budget):
    eng.NODES = 0
    eng.LIMIT = budget
    eng.TT.clear()
    eng.HIST.clear()
    eng.KILL = [[0, 0] for _ in range(64)]
    moves = eng.gen_all(b, w, k, side)
    if not moves:
        return None, -eng.MATE
    caps = (moves[0] >> 12) != 0
    eng.order(moves, -1, 0, caps, k, side)
    best = moves[0]
    bestscore = 0
    try:
        for depth in range(1, 30):
            alpha = -eng.INF
            cur = None
            curscore = -eng.INF
            for mv in moves:
                nb, nw, nk = eng.apply(b, w, k, side, mv)
                val = -eng.search(nb, nw, nk, -side, depth - 1, -eng.INF, eng.INF, quiet, 1)
                if val > curscore:
                    curscore = val
                    cur = mv
                if val > alpha:
                    alpha = val
            best = cur
            bestscore = curscore
            moves.remove(best)
            moves.insert(0, best)
    except eng.Stop:
        pass
    return best, bestscore


def play(eng, budget, rng, opening=6):
    b, w, k, side, quiet = eng.parse("bbbbbbbbbbbb........wwwwwwwwwwww b 0")
    rec = []
    for ply in range(240):
        moves = eng.gen_all(b, w, k, side)
        if not moves:
            return rec, -1 if side == eng.BLACK else 1
        if quiet >= 40:
            return rec, 0
        if ply < opening:
            mv = rng.choice(moves)
            score = 0
        else:
            mv, score = root(eng, b, w, k, side, quiet, budget)
        if ply >= opening:
            rec.append((b, w, k, side, quiet, score))
        b, w, k = eng.apply(b, w, k, side, mv)
        quiet = 0 if (mv >> 12) else quiet + 1
        side = -side
    return rec, 0


def main():
    path = sys.argv[1]
    out = sys.argv[2]
    games = int(sys.argv[3])
    budget = int(sys.argv[4])
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    eng = load(path)
    rng = random.Random(seed)
    n = 0
    with open(out, "wb") as f:
        for g in range(games):
            rec, result = play(eng, budget, rng)
            for b, w, k, side, quiet, score in rec:
                black_score = score if side == eng.BLACK else -score
                f.write(struct.pack("<QQQbhi", b, w, k, side, quiet, black_score))
                n += 1
            print(g, len(rec), result, flush=True)
    print("positions", n)


if __name__ == "__main__":
    main()
