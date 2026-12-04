import json
import os
import sys
import urllib.request
import urllib.error

F = "abcdefgh"
ENV = os.environ.get("MAKEFUN_ENV_URL")
INF = 10**9


def sq(name):
    return (int(name[1]) - 1) * 4 + (ord(name[0]) - 97) // 2


def bit(i):
    return 1 << i


def name(i):
    r, q = divmod(i, 4)
    return F[2 * q + (r & 1)] + str(r + 1)


ADJ = [[] for _ in range(32)]
JUMP = [[] for _ in range(32)]
OVER = [[-1] * 32 for _ in range(32)]
for i in range(32):
    r, q = divmod(i, 4)
    x = 2 * q + (r & 1)
    y = r
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        xx, yy = x + dx, y + dy
        if 0 <= xx < 8 and 0 <= yy < 8:
            j = yy * 4 + (xx - (yy & 1)) // 2
            ADJ[i].append(j)
        xx, yy = x + 2 * dx, y + 2 * dy
        if 0 <= xx < 8 and 0 <= yy < 8:
            over = (y + dy) * 4 + (x + dx - ((y + dy) & 1)) // 2
            to = yy * 4 + (xx - (yy & 1)) // 2
            JUMP[i].append((over, to))
            OVER[i][to] = over


def parse(pos):
    a = pos.split()
    b = w = k = 0
    for i, c in enumerate(a[0]):
        if c == "b":
            b |= bit(i)
        elif c == "B":
            b |= bit(i)
            k |= bit(i)
        elif c == "w":
            w |= bit(i)
        elif c == "W":
            w |= bit(i)
            k |= bit(i)
    return b, w, k, 1 if a[1] == "b" else -1, int(a[2])


def apply(b, w, k, side, path):
    us, them = (b, w) if side == 1 else (w, b)
    p = path[0]
    piece = 2 if k & bit(p) else 1
    k &= ~bit(p)
    us &= ~bit(p)
    them2 = them
    for q in path[1:]:
        over = OVER[p][q]
        if over >= 0:
            them2 &= ~bit(over)
            k &= ~bit(over)
        p = q
    us |= bit(p)
    if piece == 2 or (p // 4 == 7 if side == 1 else p // 4 == 0):
        k |= bit(p)
    if side == 1:
        b, w = us, them2
    else:
        w, b = us, them2
    return b, w, k, -side


def move_text(path):
    return "".join(name(i) for i in path)


def captures(b, w, k, side, i, path, cap):
    us, them = (b, w) if side == 1 else (w, b)
    man = not (k & bit(i))
    forward = side == 1
    out = []
    for over, to in JUMP[i]:
        if them & bit(over) and not ((b | w) & bit(to)):
            rr = to // 4
            if man and ((side == 1 and rr <= i // 4) or (side == -1 and rr >= i // 4)):
                continue
            nu = (us & ~bit(i)) | bit(to)
            nt = them & ~bit(over)
            nk = (k & ~bit(i) & ~bit(over))
            if not man or (rr == 7 if side == 1 else rr == 0):
                nk |= bit(to)
            if man and (rr == 7 if side == 1 else rr == 0):
                out.append((tuple(path + [to]), cap | bit(over)))
                continue
            if side == 1:
                got = captures(nu, nt, nk, side, to, path + [to], cap | bit(over))
            else:
                got = captures(nt, nu, nk, side, to, path + [to], cap | bit(over))
            if got:
                out.extend(got)
            else:
                out.append((tuple(path + [to]), cap | bit(over)))
    return out


def legal_moves(b, w, k, side):
    us, them = (b, w) if side == 1 else (w, b)
    caps = []
    m = us
    while m:
        z = m & -m
        i = z.bit_length() - 1
        m -= z
        caps.extend(captures(b, w, k, side, i, [i], 0))
    if caps:
        return list(dict.fromkeys(caps))
    out = []
    m = us
    while m:
        z = m & -m
        i = z.bit_length() - 1
        m -= z
        king = k & z
        for j in ADJ[i]:
            if not ((b | w) & bit(j)):
                if king or (side == 1 and j // 4 > i // 4) or (side == -1 and j // 4 < i // 4):
                    out.append(((i, j), 0))
    return out


def evalb(b, w, k):
    v = 0
    m = b
    while m:
        z = m & -m
        i = z.bit_length() - 1
        m -= z
        v += 130 if k & z else 100
        v += (i // 4) * 2
        if k & z:
            v += 8
        elif i // 4 == 0:
            v += 6
    m = w
    while m:
        z = m & -m
        i = z.bit_length() - 1
        m -= z
        v -= 130 if k & z else 100
        v -= (7 - i // 4) * 2
        if k & z:
            v -= 8
        elif i // 4 == 7:
            v -= 6
    return v


TT = {}
NODES = 0
LIMIT = 0
ABORT = False


def search(b, w, k, side, depth, alpha, beta, quiet, ply):
    global NODES, ABORT
    NODES += 1
    if NODES >= LIMIT:
        ABORT = True
        return 0
    if quiet >= 40 or ply >= 400:
        return 0
    moves = legal_moves(b, w, k, side)
    if not moves:
        return -30000 + ply
    capture = moves[0][1] != 0
    if depth <= 0 and not capture:
        return evalb(b, w, k) if side == 1 else -evalb(b, w, k)
    key = (b, w, k, side, quiet)
    old = TT.get(key)
    if old and old[0] >= depth:
        if old[1] == 0 or old[1] == 1 and old[2] >= beta or old[1] == 2 and old[2] <= alpha:
            return old[2]
    if capture:
        depth = max(depth, 1)
    best_move = old[3] if old else None
    moves.sort(key=lambda x: (x[0] != best_move, -x[1].bit_count(), x[0][-1]))
    alpha0 = alpha
    best = -30000
    flag = 2
    for n, (path, cap) in enumerate(moves):
        nb, nw, nk, ns = apply(b, w, k, side, path)
        q = 0 if cap else quiet + 1
        if n == 0:
            val = -search(nb, nw, nk, ns, depth - 1, -beta, -alpha, q, ply + 1)
        else:
            val = -search(nb, nw, nk, ns, depth - 1, -alpha - 1, -alpha, q, ply + 1)
            if not ABORT and alpha < val < beta:
                val = -search(nb, nw, nk, ns, depth - 1, -beta, -alpha, q, ply + 1)
        if ABORT:
            return 0
        if val > best:
            best = val
        if val > alpha:
            alpha = val
            flag = 0
        if alpha >= beta:
            break
    if best <= alpha0:
        flag = 2
    elif best >= beta:
        flag = 1
    else:
        flag = 0
    TT[key] = (depth, flag, best, moves[0][0])
    return best


def root(game):
    b, w, k, side, quiet = parse(game["position"])
    opts = []
    for text in game["legal_moves"]:
        path = tuple(sq(text[i:i + 2]) for i in range(0, len(text), 2))
        nb, nw, nk, ns = apply(b, w, k, side, path)
        cap = any(OVER[path[i]][path[i + 1]] >= 0 for i in range(len(path) - 1))
        opts.append((text, path, (nb, nw, nk, ns), 0 if cap else quiet + 1))
    order = opts
    best = opts[0][0]
    for depth in range(1, 8):
        alpha = -INF
        scored = []
        for text, path, state, q in order:
            val = -search(state[0], state[1], state[2], state[3], depth, -INF, -alpha, q, 1)
            if ABORT:
                break
            scored.append((val, text, path, state, q))
            if val > alpha:
                alpha = val
        if ABORT:
            break
        scored.sort(key=lambda x: (-x[0], x[1]))
        best = scored[0][1]
        order = [(x[1], x[2], x[3], x[4]) for x in scored]
        if alpha > 20000:
            break
    return best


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
            NODES = 0
            ABORT = False
            LIMIT = 70000
            g = post("/move", {"game": g["game"], "move": root(g)})
        print(f"game {g['game']}: {g['outcome']} by {g['reason']}", file=sys.stderr)
    print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost", file=sys.stderr)
