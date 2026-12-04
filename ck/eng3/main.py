import json
import os
import sys
import urllib.request

ENV = os.environ.get("MAKEFUN_ENV_URL")
BLACK, WHITE = 1, -1
MAN, KING = 100, 165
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
                    jmp.append((rr * 8 + ff, jr * 8 + jf))
        NEI[s] = tuple(nei)
        JMP[s] = tuple(jmp)
        # black moves toward rank 8 (dr = +1), white toward rank 1 (dr = -1)
        FWD[s] = (
            tuple(rr * 8 + ff for dr, df in ((1, -1), (1, 1)) for rr, ff in ((r + dr, f + df),) if 0 <= rr < 8 and 0 <= ff < 8),
            tuple(rr * 8 + ff for dr, df in ((-1, -1), (-1, 1)) for rr, ff in ((r + dr, f + df),) if 0 <= rr < 8 and 0 <= ff < 8),
        )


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
        for over, land in JMP[s]:
            moves.append((over, land))
    else:
        for over, land in JMP[s]:
            dr = (land >> 3) - (s >> 3)
            if (side == BLACK and dr > 0) or (side == WHITE and dr < 0):
                moves.append((over, land))
    return moves


def _capdfs(start, cur, them, occ, cap, side, king, out):
    got = False
    for over, land in JMP[cur]:
        bo = 1 << over
        bl = 1 << land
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
            ds = NEI[s]
        else:
            ds = FWD[s][0] if side == BLACK else FWD[s][1]
        for t in ds:
            if not (occ >> t) & 1:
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
        m = ((mm & ~RANK_7 & ~RANK_8 & ~FILE_A & ~FILE_B) << 7)
        land = ((m & them) << 7)
        m = ((mm & ~RANK_7 & ~RANK_8 & ~FILE_G & ~FILE_H) << 9)
        land |= ((m & them) << 9)
        m = ((km & ~RANK_7 & ~RANK_8 & ~FILE_A & ~FILE_B) << 7)
        land |= ((m & them) << 7)
        m = ((km & ~RANK_7 & ~RANK_8 & ~FILE_G & ~FILE_H) << 9)
        land |= ((m & them) << 9)
        m = ((km & ~RANK_1 & ~RANK_2 & ~FILE_G & ~FILE_H) >> 7)
        land |= ((m & them) >> 7)
        m = ((km & ~RANK_1 & ~RANK_2 & ~FILE_A & ~FILE_B) >> 9)
        land |= ((m & them) >> 9)
    else:
        m = ((mm & ~RANK_1 & ~RANK_2 & ~FILE_G & ~FILE_H) >> 7)
        land = ((m & them) >> 7)
        m = ((mm & ~RANK_1 & ~RANK_2 & ~FILE_A & ~FILE_B) >> 9)
        land |= ((m & them) >> 9)
        m = ((km & ~RANK_1 & ~RANK_2 & ~FILE_G & ~FILE_H) >> 7)
        land |= ((m & them) >> 7)
        m = ((km & ~RANK_1 & ~RANK_2 & ~FILE_A & ~FILE_B) >> 9)
        land |= ((m & them) >> 9)
        m = ((km & ~RANK_7 & ~RANK_8 & ~FILE_A & ~FILE_B) << 7)
        land |= ((m & them) << 7)
        m = ((km & ~RANK_7 & ~RANK_8 & ~FILE_G & ~FILE_H) << 9)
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
_ADV = (0, 1, 3, 6, 10, 15, 22, 0)
for s in range(64):
    r, f = s >> 3, s & 7
    PST_MAN[s] = _ADV[r] + (3 if 2 <= f <= 5 and 2 <= r <= 5 else 0) - (2 if f in (0, 7) else 0)
    PST_KING[s] = 3 * min(f, 7 - f) + 2 * min(r, 7 - r) + 4


def evaluate(b, w, k, side, mobility):
    mat = 0
    pos = 0
    m = b
    while m:
        z = m & -m
        s = z.bit_length() - 1
        m -= z
        if k & z:
            mat += KING
            pos += PST_KING[s]
        else:
            mat += MAN
            pos += PST_MAN[s]
    m = w
    while m:
        z = m & -m
        s = z.bit_length() - 1
        m -= z
        if k & z:
            mat -= KING
            pos -= PST_KING[63 - s]
        else:
            mat -= MAN
            pos -= PST_MAN[63 - s]
    pieces = b.bit_count() + w.bit_count()
    v = mat + pos + mat * (24 - pieces) // 96
    v += mobility * 4 * side
    v += 6 * ((b & RANK_1 & ~k).bit_count() - (w & RANK_8 & ~k).bit_count())
    return v if side == BLACK else -v


TT = {}
NODES = 0
LIMIT = 0
ABORT = False
KILL = [[0, 0] for _ in range(64)]
HIST = {}


class Stop(Exception):
    pass


def order(moves, ttmove, ply, caps, k):
    if caps:
        moves.sort(key=lambda m: -((m >> 12).bit_count()))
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
    moves = gen_all(b, w, k, side)
    if not moves:
        return -MATE + ply
    caps = (moves[0] >> 12) != 0
    if depth <= 0 and not caps:
        return evaluate(b, w, k, side, len(moves))
    if depth <= 0:
        depth = 1
    key = (b, w, k, side, quiet)
    old = TT.get(key)
    ttmove = -1
    if old is not None:
        ttmove = old[3]
        if old[0] >= depth:
            if old[1] == 0 or old[1] == 1 and old[2] >= beta or old[1] == 2 and old[2] <= alpha:
                return old[2]
    order(moves, ttmove, ply, caps, k)
    alpha0 = alpha
    best = -INF
    bestmove = moves[0]
    first = True
    for idx, m in enumerate(moves):
        nb, nw, nk = apply(b, w, k, side, m)
        nq = quiet if (m >> 12) else quiet + 1
        if first:
            val = -search(nb, nw, nk, -side, depth - 1, -beta, -alpha, nq, ply + 1)
            first = False
        else:
            nd = depth - 1
            if not caps and depth >= 3 and idx >= 3:
                nd = depth - 2
            val = -search(nb, nw, nk, -side, nd, -alpha - 1, -alpha, nq, ply + 1)
            if val > alpha and (nd < depth - 1 or val < beta):
                val = -search(nb, nw, nk, -side, depth - 1, -beta, -alpha, nq, ply + 1)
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


def choose(state, legal):
    global NODES, LIMIT, ABORT
    b, w, k, side, quiet = state
    opts = []
    for text in legal:
        s = sq_of_name(text[:2])
        t = sq_of_name(text[-2:])
        cap = 0
        p = s
        for i in range(2, len(text), 2):
            q = sq_of_name(text[i:i + 2])
            for over, land in JMP[p]:
                if land == q:
                    cap |= 1 << over
                    break
            p = q
        mv = s | (t << 6) | (cap << 12)
        nb, nw, nk = apply(b, w, k, side, mv)
        opts.append((text, mv, (nb, nw, nk, -side, quiet if cap else quiet + 1)))
    if len(opts) == 1:
        return opts[0][0]
    NODES = 0
    LIMIT = 60000
    best = opts[0][0]
    root = [x[1:] for x in opts]
    for depth in range(1, 10):
        try:
            alpha = -INF
            scored = []
            for mv, child in root:
                val = -search(*child[:3], child[3], depth - 1, -INF, -alpha, child[4], 1)
                scored.append((val, mv))
                if val > alpha:
                    alpha = val
            scored.sort(key=lambda x: -x[0])
            best = scored[0][1]
            btext = opts[[x[1] for x in opts].index(best)][0]
            root = [(mv, child) for mv, child in root]
            # move best first next iteration
            root.sort(key=lambda x: 0 if x[0] == best else 1)
        except Stop:
            break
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
            g = post("/move", {"game": g["game"], "move": choose(st, g["legal_moves"])})
        print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
    print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)
