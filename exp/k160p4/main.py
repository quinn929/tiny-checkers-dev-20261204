import json
import os
import sys
import urllib.request

ENV = os.environ.get("MAKEFUN_ENV_URL")
BLACK, WHITE = 1, -1
MAN, KING = 100, 160
MATE = 100000
INF = 10**9

FILE_A = 0x0101010101010101
FILE_B = FILE_A << 1
FILE_G = FILE_A << 6
FILE_H = 0x8080808080808080
RANK_1 = 0xFF
RANK_2 = 0xFF << 8
RANK_3 = 0xFF << 16
RANK_6 = 0xFF << 40
RANK_7 = 0xFF << 48
RANK_8 = 0xFF << 56
A7 = ~RANK_7 & ~RANK_8
A12 = ~RANK_1 & ~RANK_2
LFT = ~FILE_A & ~FILE_B
RGT = ~FILE_G & ~FILE_H

NEI = [()] * 64
FWD = [[(), ()] for _ in range(64)]
JMP = [()] * 64
for r in range(8):
    for f in range(8):
        if (r + f) & 1:
            continue
        s = r * 8 + f
        nei = []
        fwd = []
        jmp = []
        for dr, df in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            rr, ff = r + dr, f + df
            if 0 <= rr < 8 and 0 <= ff < 8:
                nei.append(rr * 8 + ff)
                jr, jf = r + 2 * dr, f + 2 * df
                if 0 <= jr < 8 and 0 <= jf < 8:
                    jmp.append((1 << (rr * 8 + ff), 1 << (jr * 8 + jf), jr * 8 + jf))
        NEI[s] = tuple(nei)
        JMP[s] = tuple(jmp)
        # black moves toward rank 8 (dr = +1), white toward rank 1 (dr = -1)
        FWD[s] = (
            tuple(rr * 8 + ff for dr, df in ((1, -1), (1, 1)) for rr, ff in ((r + dr, f + df),) if 0 <= rr < 8 and 0 <= ff < 8),
            tuple(rr * 8 + ff for dr, df in ((-1, -1), (-1, 1)) for rr, ff in ((r + dr, f + df),) if 0 <= rr < 8 and 0 <= ff < 8),
        )

BIT = [1 << s for s in range(64)]
STEPS = [[tuple((t, 1 << t) for t in FWD[s][c]) for c in (0, 1)] for s in range(64)]
STEPS_K = [STEPS[s][0] + STEPS[s][1] for s in range(64)]


def sq_of_name(s):
    return (int(s[1]) - 1) * 8 + (ord(s[0]) - 97)


def name_of_sq(s):
    return "abcdefgh"[s & 7] + str((s >> 3) + 1)


def parse(text):
    b = w = k = 0
    for i, c in enumerate(text.split()[0]):
        r, q = divmod(i, 4)
        f = 2 * q + (r & 1)
        s = r * 8 + f
        m = 1 << s
        if c in "bB":
            b |= m
        if c in "wW":
            w |= m
        if c in "BW":
            k |= m
    return b, w, k, BLACK if text.split()[1] == "b" else WHITE, int(text.split()[2])


def jumps_cfg(side, king):
    moves = []
    if king:
        for bo, bl, land in JMP[s]:
            moves.append((over, land))
    else:
        for bo, bl, land in JMP[s]:
            dr = (land >> 3) - (s >> 3)
            if (side == BLACK and dr > 0) or (side == WHITE and dr < 0):
                moves.append((over, land))
    return moves


def _capdfs(start, cur, them, occ, cap, side, king, out):
    got = False
    for bo, bl, land in JMP[cur]:
        if not (them & bo) or (occ & bl):
            continue
        dr = (land >> 3) - (cur >> 3)
        if not king and ((side == BLACK and dr < 0) or (side == WHITE and dr > 0)):
            continue
        got = True
        nt = them & ~bo
        no = occ & ~bo
        nc = cap | bo
        if not king and ((land >> 3) == (7 if side == BLACK else 0)):
            out.append(start | (land << 6) | (nc << 12))
        else:
            _capdfs(start, land, nt, no, nc, side, king, out)
    if not got and cap:
        out.append(start | (cur << 6) | (cap << 12))


def gen_captures(b, w, k, side):
    us = b if side == BLACK else w
    them = w if side == BLACK else b
    occ = b | w
    out = []
    m = us
    while m:
        z = m & -m
        s = z.bit_length() - 1
        m -= z
        _capdfs(s, s, them, occ, 0, side, (k & z) != 0, out)
    return out


def gen_quiet(b, w, k, side):
    us = b if side == BLACK else w
    occ = b | w
    out = []
    m = us
    while m:
        z = m & -m
        s = z.bit_length() - 1
        m -= z
        if k & z:
            ds = STEPS_K[s]
        else:
            ds = STEPS[s][0] if side == BLACK else STEPS[s][1]
        for t, bt in ds:
            if not (occ & bt):
                out.append(s | (t << 6))
    return out


def gen_all(b, w, k, side):
    if has_capture(b if side == BLACK else w, w if side == BLACK else b, k, side, b | w):
        return gen_captures(b, w, k, side)
    return gen_quiet(b, w, k, side)


def has_capture(us, them, k, side, occ):
    mm = us & ~k
    km = us & k
    if side == BLACK:
        m = ((mm & A7 & LFT) << 7)
        land = ((m & them) << 7)
        m = ((mm & A7 & RGT) << 9)
        land |= ((m & them) << 9)
        m = ((km & A7 & LFT) << 7)
        land |= ((m & them) << 7)
        m = ((km & A7 & RGT) << 9)
        land |= ((m & them) << 9)
        m = ((km & A12 & RGT) >> 7)
        land |= ((m & them) >> 7)
        m = ((km & A12 & LFT) >> 9)
        land |= ((m & them) >> 9)
    else:
        m = ((mm & A12 & RGT) >> 7)
        land = ((m & them) >> 7)
        m = ((mm & A12 & LFT) >> 9)
        land |= ((m & them) >> 9)
        m = ((km & A12 & RGT) >> 7)
        land |= ((m & them) >> 7)
        m = ((km & A12 & LFT) >> 9)
        land |= ((m & them) >> 9)
        m = ((km & A7 & LFT) << 7)
        land |= ((m & them) << 7)
        m = ((km & A7 & RGT) << 9)
        land |= ((m & them) << 9)
    return (land & ~occ) != 0


def apply(b, w, k, side, mv):
    s = mv & 63
    t = (mv >> 6) & 63
    cap = mv >> 12
    bs = 1 << s
    bt = 1 << t
    was_king = (k & bs) != 0
    if side == BLACK:
        b = (b & ~bs & ~cap) | bt
        w &= ~cap
    else:
        w = (w & ~bs & ~cap) | bt
        b &= ~cap
    k &= ~cap
    if was_king:
        k = (k & ~bs) | bt
    elif (side == BLACK and t >= 56) or (side == WHITE and t < 8):
        k |= bt
    return b, w, k


PST_MAN = [0] * 64
PST_KING = [0] * 64
_ADV = (0, 0, 2, 4, 7, 11, 16, 0)
for s in range(64):
    r, f = s >> 3, s & 7
    PST_MAN[s] = _ADV[r] + (3 if 2 <= f <= 5 and 2 <= r <= 5 else 0) - (1 if f in (0, 7) else 0) + ((8 if f in (2, 6) else 4 if f == 4 else 0) if r == 0 else 0)
    PST_KING[s] = 4 * (min(f, 7 - f) + min(r, 7 - r)) - 8


def _tab(pst, mirror=False):
    T = [[0] * 256 for _ in range(8)]
    for i in range(8):
        for m in range(256):
            v = 0
            for j in range(8):
                if m >> j & 1:
                    s = i * 8 + j
                    v += pst[63 - s] if mirror else pst[s]
            T[i][m] = v
    return T


PM = _tab(PST_MAN)
PK = _tab(PST_KING)
WM = _tab(PST_MAN, True)
WK = _tab(PST_KING, True)


def evaluate(b, w, k, side, mobility):
    mb = b & ~k
    kb = b & k
    mw = w & ~k
    kw = w & k
    mat = MAN * (mb.bit_count() - mw.bit_count()) + KING * (kb.bit_count() - kw.bit_count())
    pos = (PM[0][mb & 255] + PM[1][mb >> 8 & 255] + PM[2][mb >> 16 & 255] + PM[3][mb >> 24 & 255]
           + PM[4][mb >> 32 & 255] + PM[5][mb >> 40 & 255] + PM[6][mb >> 48 & 255] + PM[7][mb >> 56 & 255]
           + PK[0][kb & 255] + PK[1][kb >> 8 & 255] + PK[2][kb >> 16 & 255] + PK[3][kb >> 24 & 255]
           + PK[4][kb >> 32 & 255] + PK[5][kb >> 40 & 255] + PK[6][kb >> 48 & 255] + PK[7][kb >> 56 & 255]
           - WM[0][mw & 255] - WM[1][mw >> 8 & 255] - WM[2][mw >> 16 & 255] - WM[3][mw >> 24 & 255]
           - WM[4][mw >> 32 & 255] - WM[5][mw >> 40 & 255] - WM[6][mw >> 48 & 255] - WM[7][mw >> 56 & 255]
           - WK[0][kw & 255] - WK[1][kw >> 8 & 255] - WK[2][kw >> 16 & 255] - WK[3][kw >> 24 & 255]
           - WK[4][kw >> 32 & 255] - WK[5][kw >> 40 & 255] - WK[6][kw >> 48 & 255] - WK[7][kw >> 56 & 255])
    pieces = b.bit_count() + w.bit_count()
    v = mat + pos + mat * (24 - pieces) // 96
    return v if side == BLACK else -v


TT = {}
NODES = 0
LIMIT = 0
ABORT = False
KILL = [[0, 0] for _ in range(64)]
HIST = {}


class Stop(Exception):
    pass


def order(moves, ttmove, ply, caps, k, side):
    if caps:
        moves.sort(key=lambda m: -(((m >> 12).bit_count() << 2) + ((m >> 12) & k).bit_count()))
        if ttmove in moves:
            moves.remove(ttmove)
            moves.insert(0, ttmove)
        return moves
    k0, k1 = KILL[ply]
    h = HIST
    pm = PST_MAN
    pk = PST_KING
    def key(m):
        if m == ttmove:
            return -10000
        if m == k0:
            return -9000
        if m == k1:
            return -8000
        s = m & 63
        t = (m >> 6) & 63
        if not (k >> s) & 1 and (t >= 56 if side == BLACK else t < 8):
            return -7000 - h.get(m, 0) // 4
        if k & (1 << s):
            return -(pk[t] - pk[s]) - h.get(m, 0) // 4
        return -(pm[t] - pm[s]) * 2 - h.get(m, 0) // 4
    moves.sort(key=key)
    return moves


def search(b, w, k, side, depth, alpha, beta, quiet, ply):
    global NODES, ABORT
    NODES += 1
    if NODES > LIMIT:
        raise Stop
    if quiet >= 40 or ply >= 400:
        return 0
    key = b | w << 64 | k << 128 | (side > 0) << 192 | quiet << 193
    old = TT.get(key) if depth > 0 else None
    ttmove = -1
    if old is not None:
        ttmove = old[3]
        if old[0] >= depth:
            if old[1] == 0 or old[1] == 1 and old[2] >= beta or old[1] == 2 and old[2] <= alpha:
                return old[2]
    moves = gen_all(b, w, k, side)
    if not moves:
        return -MATE + ply
    caps = (moves[0] >> 12) != 0
    if depth == 1 and not caps and ply:
        sc = evaluate(b, w, k, side, len(moves))
        if sc + 120 <= alpha:
            return sc
    if depth <= 0 and not caps:
        return evaluate(b, w, k, side, len(moves))
    if depth <= 0:
        depth = 1
        if old is None:
            old = TT.get(key)
            if old is not None:
                ttmove = old[3]
                if old[0] >= depth:
                    if old[1] == 0 or old[1] == 1 and old[2] >= beta or old[1] == 2 and old[2] <= alpha:
                        return old[2]
    order(moves, ttmove, ply, caps, k, side)
    alpha0 = alpha
    best = -INF
    bestmove = moves[0]
    for idx, m in enumerate(moves):
        nb, nw, nk = apply(b, w, k, side, m)
        nq = quiet if (m >> 12) else quiet + 1
        nd = depth - 1
        if idx == 0:
            val = -search(nb, nw, nk, -side, nd, -beta, -alpha, nq, ply + 1)
        else:
            red = 1 if (not caps and idx >= 4 and depth >= 3) else 0
            val = -search(nb, nw, nk, -side, nd - red, -alpha - 1, -alpha, nq, ply + 1)
            if val > alpha:
                val = -search(nb, nw, nk, -side, nd, -beta, -alpha, nq, ply + 1)
        if val > best:
            best = val
            bestmove = m
        if val > alpha:
            alpha = val
        if alpha >= beta:
            if not caps:
                KILL[ply][1] = KILL[ply][0]
                KILL[ply][0] = m
                HIST[m] = HIST.get(m, 0) + depth * depth
            break
    flag = 0 if best > alpha0 and best < beta else 2 if best <= alpha0 else 1
    TT[key] = (depth, flag, best, bestmove)
    return best


LEFT = 26000000


def alloc(g):
    rg = max(0, 24 - g["game"])
    ours = g["plies"] // 2 + 1
    rm = rg * 60 + max(0, 60 - ours)
    return max(2000, min(40000, LEFT // max(1, rm)))


def choose(state, legal, budget):
    global NODES, LIMIT, ABORT, LEFT
    if len(TT) > 200000:
        TT.clear()
        HIST.clear()
    b, w, k, side, quiet = state
    opts = []
    for text in legal:
        s = sq_of_name(text[:2])
        t = sq_of_name(text[-2:])
        cap = 0
        p = s
        for i in range(2, len(text), 2):
            q = sq_of_name(text[i:i + 2])
            for bo, bl, land in JMP[p]:
                if land == q:
                    cap |= bo
                    break
            p = q
        mv = s | (t << 6) | (cap << 12)
        nb, nw, nk = apply(b, w, k, side, mv)
        opts.append((text, mv, (nb, nw, nk, -side, quiet if cap else quiet + 1)))
    if len(opts) == 1:
        return opts[0][0]
    NODES = 0
    LIMIT = int(os.environ.get("CK_NODES", "0")) or budget
    best = opts[0][0]
    root = [x[1:] for x in opts]
    for depth in range(1, 20):
        try:
            alpha = -INF
            scored = []
            for i, (mv, child) in enumerate(root):
                if i == 0:
                    val = -search(*child[:3], child[3], depth - 1, -INF, INF, child[4], 1)
                else:
                    val = -search(*child[:3], child[3], depth - 1, -alpha - 1, -alpha, child[4], 1)
                    if val > alpha:
                        val = -search(*child[:3], child[3], depth - 1, -INF, -alpha, child[4], 1)
                scored.append((val, mv))
                if val > alpha:
                    alpha = val
            scored.sort(key=lambda x: -x[0])
            best = scored[0][1]
            if os.environ.get("CK_DEBUG"):
                print(f"d{depth} n{NODES} s{scored[0][0]}", file=sys.stderr, flush=True)
            btext = opts[[x[1] for x in opts].index(best)][0]
            root = [(mv, child) for mv, child in root]
            # move best first next iteration
            root.sort(key=lambda x: 0 if x[0] == best else 1)
        except Stop:
            break
    LEFT -= NODES
    return next(text for text, mv, child in opts if mv == best)


def post(path, body):
    req = urllib.request.Request(ENV + path, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


if __name__ == "__main__":
    if not ENV:
        sys.exit("MAKEFUN_ENV_URL is not set")
    while True:
        g = post("/game", {})
        if g["status"] == "done":
            break
        while g["status"] == "your_move":
            st = parse(g["position"])
            g = post("/move", {"game": g["game"], "move": choose(st, g["legal_moves"], alloc(g))})
        print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
    print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)
