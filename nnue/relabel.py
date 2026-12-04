import importlib.util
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
        return -eng.MATE
    caps = (moves[0] >> 12) != 0
    eng.order(moves, -1, 0, caps, k, side)
    bestscore = 0
    try:
        for depth in range(1, 30):
            alpha = -eng.INF
            curscore = -eng.INF
            for mv in moves:
                nb, nw, nk = eng.apply(b, w, k, side, mv)
                val = -eng.search(nb, nw, nk, -side, depth - 1, -eng.INF, eng.INF, quiet, 1)
                if val > curscore:
                    curscore = val
                if val > alpha:
                    alpha = val
            bestscore = curscore
    except eng.Stop:
        pass
    return bestscore


def main():
    eng = load(sys.argv[1])
    src = sys.argv[2]
    dst = sys.argv[3]
    budget = int(sys.argv[4])
    n = 0
    with open(src, "rb") as f, open(dst, "wb") as g:
        while True:
            rec = f.read(struct.calcsize("<QQQbhi"))
            if not rec:
                break
            b, w, k, side, quiet, old = struct.unpack("<QQQbhi", rec)
            score = root(eng, b, w, k, side, quiet, budget)
            black = score if side == eng.BLACK else -score
            g.write(struct.pack("<QQQbhi", b, w, k, side, quiet, black))
            n += 1
            if n % 100 == 0:
                print(n, black, flush=True)
    print("done", n)


if __name__ == "__main__":
    main()
