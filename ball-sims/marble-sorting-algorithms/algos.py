"""The sorting algorithms, written as plain Python on a list of values, each one logging the steps a viewer sees.

Every function takes the starting list and returns (ops, result). The ops, in order:
  ("cmp", i, j)          compare the marbles in main cups i and j (pivot comparisons name the pivot's cup)
  ("swap", i, j)         swap the marbles in main cups i and j
  ("down", i, k)         move the marble in main cup i to front-shelf cup k
  ("up", [(k, i), ...])  move front-shelf marbles back up, all at once
  ("look", i)            look at one marble (radix sort reads its digit)
  ("lift", i) / ("drop", i)   raise and lower the pivot
  ("range", lo, hi)      the part being worked on (cups lo..hi glow softly); ("range", None) clears it
  ("done", i)            cup i holds its final marble
"""
import math


def bubble(a):
    a, ops, n = list(a), [], len(a)
    for end in range(n - 1, 0, -1):
        swapped = False
        for i in range(end):
            ops.append(("cmp", i, i + 1))
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                ops.append(("swap", i, i + 1))
                swapped = True
        ops.append(("done", end))
        if not swapped:
            break
    return ops, a


def cocktail(a):
    a, ops, n = list(a), [], len(a)
    lo, hi = 0, n - 1
    while lo < hi:
        new_hi = lo
        for i in range(lo, hi):
            ops.append(("cmp", i, i + 1))
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                ops.append(("swap", i, i + 1))
                new_hi = i
        ops.append(("done", hi))
        hi = new_hi
        new_lo = hi
        for i in range(hi, lo, -1):
            ops.append(("cmp", i - 1, i))
            if a[i - 1] > a[i]:
                a[i - 1], a[i] = a[i], a[i - 1]
                ops.append(("swap", i - 1, i))
                new_lo = i
        ops.append(("done", lo))
        lo = new_lo
    return ops, a


def selection(a):
    a, ops, n = list(a), [], len(a)
    for i in range(n - 1):
        m = i
        ops.append(("lift", m))
        for j in range(i + 1, n):
            ops.append(("cmp", m, j))
            if a[j] < a[m]:
                ops.append(("drop", m))
                m = j
                ops.append(("lift", m))
        ops.append(("drop", m))
        if m != i:
            a[i], a[m] = a[m], a[i]
            ops.append(("swap", i, m))
        ops.append(("done", i))
    return ops, a


def insertion(a):
    a, ops, n = list(a), [], len(a)
    for i in range(1, n):
        j = i
        while j > 0:
            ops.append(("cmp", j - 1, j))
            if a[j - 1] > a[j]:
                a[j - 1], a[j] = a[j], a[j - 1]
                ops.append(("swap", j - 1, j))
                j -= 1
            else:
                break
    return ops, a


def shell(a):
    a, ops, n = list(a), [], len(a)
    gap = n // 2
    while gap > 0:
        for i in range(gap, n):
            j = i
            while j >= gap:
                ops.append(("cmp", j - gap, j))
                if a[j - gap] > a[j]:
                    a[j - gap], a[j] = a[j], a[j - gap]
                    ops.append(("swap", j - gap, j))
                    j -= gap
                else:
                    break
        gap //= 2
    return ops, a


def merge(a):
    a, ops = list(a), []

    def sort(lo, hi):
        if hi - lo < 1:
            return
        mid = (lo + hi) // 2
        sort(lo, mid)
        sort(mid + 1, hi)
        ops.append(("range", lo, hi))
        i, j, k, out = lo, mid + 1, lo, []
        while i <= mid and j <= hi:
            ops.append(("cmp", i, j))
            if a[i] <= a[j]:
                ops.append(("down", i, k)); out.append(a[i]); i += 1
            else:
                ops.append(("down", j, k)); out.append(a[j]); j += 1
            k += 1
        while i <= mid:
            ops.append(("down", i, k)); out.append(a[i]); i += 1; k += 1
        while j <= hi:
            ops.append(("down", j, k)); out.append(a[j]); j += 1; k += 1
        a[lo:hi + 1] = out
        ops.append(("up", [(q, q) for q in range(lo, hi + 1)]))
        ops.append(("range", None))

    sort(0, len(a) - 1)
    return ops, a


def quick(a):
    a, ops = list(a), []

    def sort(lo, hi):
        if lo >= hi:
            if lo == hi:
                ops.append(("done", lo))
            return
        ops.append(("range", lo, hi))
        ops.append(("lift", hi))
        p = a[hi]
        i = lo
        for j in range(lo, hi):
            ops.append(("cmp", j, hi))
            if a[j] < p:
                if i != j:
                    a[i], a[j] = a[j], a[i]
                    ops.append(("swap", i, j))
                i += 1
        if i != hi:
            a[i], a[hi] = a[hi], a[i]
            ops.append(("swap", i, hi))
        else:
            ops.append(("drop", hi))
        ops.append(("done", i))
        ops.append(("range", None))
        sort(lo, i - 1)
        sort(i + 1, hi)

    sort(0, len(a) - 1)
    return ops, a


def heap(a):
    a, ops, n = list(a), [], len(a)

    def sift(root, end):
        while 2 * root + 1 <= end:
            c = 2 * root + 1
            if c + 1 <= end:
                ops.append(("cmp", c, c + 1))
                if a[c] < a[c + 1]:
                    c += 1
            ops.append(("cmp", root, c))
            if a[root] < a[c]:
                a[root], a[c] = a[c], a[root]
                ops.append(("swap", root, c))
                root = c
            else:
                return

    for s in range((n - 2) // 2, -1, -1):
        sift(s, n - 1)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        ops.append(("swap", 0, end))
        ops.append(("done", end))
        ops.append(("range", 0, end - 1))
        sift(0, end - 1)
        ops.append(("range", None))
    ops.append(("done", 0))
    return ops, a


def radix(a, base=4):
    """LSD radix sort in base 4: every pass drops each marble, left to right, into the front-shelf bin of its digit
    (four bins of four cups), then lifts them all back up in bin order."""
    a, ops, n = list(a), [], len(a)
    passes = max(1, math.ceil(math.log(max(a) + 1, base)))
    for d in range(passes):
        fill = [0] * base
        size = n // base
        dest = [None] * n
        for i in range(n):
            ops.append(("look", i))
            digit = (a[i] // base ** d) % base
            k = digit * size + fill[digit]
            fill[digit] += 1
            ops.append(("down", i, k))
            dest[k] = a[i]
        a = dest
        ops.append(("up", [(k, k) for k in range(n)]))
    return ops, a


ALGOS = [
    ("bubble", "Bubble Sort", "O(n²)", bubble),
    ("cocktail", "Cocktail Shaker Sort", "O(n²)", cocktail),
    ("selection", "Selection Sort", "O(n²)", selection),
    ("insertion", "Insertion Sort", "O(n²)", insertion),
    ("shell", "Shell Sort", "faster than O(n²)", shell),
    ("heap", "Heap Sort", "O(n log n)", heap),
    ("merge", "Merge Sort", "O(n log n)", merge),
    ("quick", "Quick Sort", "O(n log n)", quick),
    ("radix", "Radix Sort", "O(n · k)", radix),
]

BONUS = [("bogo", "Bogo Sort", "O(n · n!)", None)]

# the idea of each sort in plain words, for a young audience (on its card and under the rack as it starts)
RULES = {
    "bubble": "Swap neighbors that are in the wrong order",
    "cocktail": "Bubble Sort, but going back and forth",
    "selection": "Find the reddest marble, move it to the front",
    "insertion": "Slide each marble left until it fits",
    "shell": "Fix far-apart marbles first, then neighbors",
    "heap": "Keep moving the most purple marble to the end",
    "merge": "Split into small groups, then zip them together",
    "quick": "Pick a leader. Redder ones go left",
    "radix": "Drop marbles into bins, then scoop them back",
    "bogo": "Shuffle and hope for the best",
}   # the end gag: shuffle until it happens to come out sorted


if __name__ == "__main__":
    import random
    for seed in range(1, 6):
        a = list(range(16))
        random.Random(seed).shuffle(a)
        for key, name, _, fn in ALGOS:
            ops, res = fn(a)
            assert res == sorted(a), (key, res)
        counts = {k: sum(1 for o in fn(a)[0] if o[0] in ("cmp", "swap", "down", "look")) for k, _, _, fn in ALGOS}
        print(seed, a, counts)
