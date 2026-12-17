import os
import sys

# Futoshiki solver: bitmask domains, queue-driven propagation
# (singleton elimination in rows/columns, inequality bound trimming,
# hidden singles in changed units), then MRV branching.

_PEERS = {}
_UNITS = {}
_MISC = {}


def _tables(n):
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(ps)
        units = []
        for r in range(n):
            units.append([r * n + c for c in range(n)])
        for c in range(n):
            units.append([r * n + c for r in range(n)])
        _PEERS[n] = peers
        _UNITS[n] = units
        full = (1 << n) - 1
        _MISC[n] = (
            [full & ~((1 << v) - 1) for v in range(n + 1)],
            [0] + [(1 << (v - 1)) - 1 for v in range(1, n + 1)],
            [(i // n, n + i % n) for i in range(n * n)],
        )
    return peers, _UNITS[n], _MISC[n]


def solve_one(n, givens, cons):
    n2 = n * n
    full = (1 << n) - 1
    peers, units, (above, below, unit_of) = _tables(n)
    greater = [[] for _ in range(n2)]  # cells that must exceed i
    smaller = [[] for _ in range(n2)]  # cells that must stay below i
    for a, b in cons:
        greater[a].append(b)
        smaller[b].append(a)
    # above/below: masks of values strictly above / below v (1-based)

    dom0 = [full] * n2
    seed = []
    for i, g in enumerate(givens):
        if g:
            dom0[i] = 1 << (g - 1)
            seed.append(i)
    for a, b in cons:
        seed.append(a)
        seed.append(b)

    def propagate(dom, stack, all_units=False):
        inq = bytearray(n2)
        dirty = bytearray(2 * n)
        dirty_list = []
        if all_units:
            dirty_list = list(range(2 * n))
            for u in dirty_list:
                dirty[u] = 1
        for i in stack:
            inq[i] = 1
            for u in unit_of[i]:
                if not dirty[u]:
                    dirty[u] = 1
                    dirty_list.append(u)

        def touch(i):
            if not inq[i]:
                inq[i] = 1
                stack.append(i)
            for u in unit_of[i]:
                if not dirty[u]:
                    dirty[u] = 1
                    dirty_list.append(u)

        while True:
            while stack:
                i = stack.pop()
                inq[i] = 0
                d = dom[i]
                if d == 0:
                    return False
                if d & (d - 1) == 0:
                    nd = ~d
                    for p in peers[i]:
                        dp = dom[p]
                        if dp & d:
                            dp &= nd
                            if dp == 0:
                                return False
                            dom[p] = dp
                            touch(p)
                lo = (d & -d).bit_length()  # smallest value still possible
                hi = d.bit_length()  # largest value still possible
                am = above[lo]
                for j in greater[i]:
                    dj = dom[j]
                    nj = dj & am
                    if nj != dj:
                        if nj == 0:
                            return False
                        dom[j] = nj
                        touch(j)
                bm = below[hi]
                for j in smaller[i]:
                    dj = dom[j]
                    nj = dj & bm
                    if nj != dj:
                        if nj == 0:
                            return False
                        dom[j] = nj
                        touch(j)
            # hidden singles in units whose cells changed: a value
            # that fits in only one cell of the unit goes there
            if not dirty_list:
                return True
            scan, dirty_list = dirty_list, []
            for u in scan:
                dirty[u] = 0
            changed = False
            for u in scan:
                unit = units[u]
                seen = 0
                twice = 0
                for i in unit:
                    d = dom[i]
                    twice |= seen & d
                    seen |= d
                if seen != full:
                    return False
                singles = seen & ~twice
                if singles:
                    for i in unit:
                        hit = dom[i] & singles
                        if hit and dom[i] != hit:
                            if hit & (hit - 1):
                                return False
                            dom[i] = hit
                            changed = True
                            touch(i)
            if not changed and not stack:
                return True

    def search(dom):
        # MRV: the open cell with the fewest values left
        best = -1
        best_bits = n + 1
        for i in range(n2):
            c = dom[i].bit_count()
            if 1 < c < best_bits:
                best_bits = c
                best = i
                if c == 2:
                    break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[best] = bit
            if propagate(child, [best]):
                got = search(child)
                if got is not None:
                    return got
        return None

    if not propagate(dom0, seed, all_units=True):
        return None
    solved = search(dom0)
    return [d.bit_length() for d in solved]


def run(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos = 1
    out_lines = []
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        cons = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            cons.append((r1 * n + c1, r2 * n + c2))
        grid = solve_one(n, givens, cons)
        for r in range(n):
            out_lines.append(" ".join(map(str, grid[r * n:(r + 1) * n])))
    return ("\n".join(out_lines) + "\n").encode()


def main():
    try:
        names = [f for f in os.listdir("/input") if f.endswith(".in")]
    except OSError:
        names = []
    if names:
        for name in names:
            with open("/input/" + name, "rb") as fh:
                result = run(fh.read())
            with open("/output/" + name[:-3] + ".out", "wb") as fh:
                fh.write(result)
    else:
        sys.stdout.buffer.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
