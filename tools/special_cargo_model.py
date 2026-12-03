"""Host model of the special cargo jobs (docs/_special_cargo_plan.md, phase 2): the system walk and names of Elite's galaxies, the whole-LY distance as the game computes it,
the menu (destinations, fee, illegal marker), the reward byte, the jump countdown, delivery and failure. The Z80 code is tested against this model.

usage: python3 -I tools/special_cargo_model.py            self-checks, then prints the menu for a few start systems
       python3 -I tools/special_cargo_model.py SYSTEM [STATUS]   the menu from the named system of galaxy 1 (legal status STATUS, default 0)
All tuning constants are at the top: the reward formula is a proposal for the user to review."""
import math
import sys

PAIRS = "..LEXEGEZACEBISOUSESARMAINDIREA.ERATENBERALAVETIEDORQUANTEISRION"
GALAXY1 = (0x5A4A, 0x0248, 0xB753)           # the seed of galaxy 1 (the default commander's galaxySeed, 4A 5A 48 02 53 B7)

# --- tuning (proposal) ---
MIN_LY, MAX_LY = 3, 24        # destinations lie this far away (whole LY): 8 jumps of 7 LY could reach 56, the fuel and the pirates make about 24 plenty
REWARD_UNIT = 10              # the reward is stored as one byte of 10 Cr (1 to 127); the formula is in price()
JOB_JUMPS = 8                 # jumps allowed
MENU_MIN, MENU_MAX = 2, 9


def twist(s):
    w0, w1, w2 = s
    return (w1, w2, (w0 + w1 + w2) & 0xFFFF)


def next_system(s):
    for _ in range(4):
        s = twist(s)
    return s


def galaxy(seed=GALAXY1):
    s = seed
    for _ in range(256):
        yield s
        s = next_system(s)


def name(s):
    longname = s[0] & 0x40
    w = s
    out = ""
    for _ in range(4 if longname else 3):
        p = ((w[2] >> 8) & 0x1F) * 2
        w = twist(w)
        for c in PAIRS[p:p + 2]:
            if c != ".":
                out += c
    return out.capitalize()


def xy(s):
    return s[1] >> 8, s[0] >> 8                # x = high byte of seed word 1, y = high byte of word 0


def isqrt16(n):
    return math.isqrt(n)


def tenths(a, b):
    """distance in tenths of a light year between two (x, y): 4 * floor(sqrt(dx^2 + (dy/2)^2)), the game's squared_distance_to_cursor and CalculateDistance (the approximate
    root of the game can differ by one unit: tools/tests will compare against the emulator)"""
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1]) // 2
    return 4 * isqrt16(dx * dx + dy * dy)


def whole_ly(t):
    return (t + 5) // 10


def menu(here, status=0, rand=0, rank=0, galaxy_no=1, tech=0, seed=GALAXY1):
    """list of dicts for the systems offered at `here` (a seed triple); rand, rank and tech are the market random byte, the low byte of the kill score and the tech level"""
    x0, y0 = here if len(here) == 2 else xy(here)         # a seed triple or an (x, y) pair
    i = (rand ^ x0 ^ y0 ^ status ^ rank) & 0xFF
    j = (1 + status + galaxy_no + tech) & 0xFF
    n = MENU_MIN + ((i + j) % (MENU_MAX - MENU_MIN + 1))
    skip = i & 15                                         # systems skipped before the first line, then j & 7 + 1 before each next one
    out = []
    for k, s in enumerate(galaxy(seed)):
        if len(out) == n:
            break
        if skip:
            skip -= 1
            continue
        skip = (j & 7) + 1
        t = tenths((x0, y0), xy(s))
        ly = whole_ly(t)
        if ly < MIN_LY or ly > MAX_LY or s == here:
            continue
        h = (s[1] >> 8) ^ (s[2] >> 8) ^ j
        legal = 0
        if h & 3 == 0:                                    # one job in four is illegal
            top = min(60, 5 + status // 2)                # a clean pilot sees small ones, an offender dirtier ones
            legal = 1 + (h >> 2) % top
        byte, m, cost, tons = price(ly, legal, s)
        reward = byte * REWARD_UNIT
        out.append(dict(walk=k, name=name(s), seed=s, xy=xy(s), ly=ly, legal=legal, reward_byte=byte, reward=reward, m=m, cost=cost, tons=tons, fee=cost / 10))
    out.sort(key=lambda e: e['ly'])                           # closest first; the sort is stable, so equal distances keep the walk order (the Z80 insertion sort must do the same)
    return out


def price(ly, legal, s):
    """(reward byte, m, cost in tenths, tons) of a job: ly whole LY, legal 0 or the legality, s the system's seed (three words).
    The record holds the seed bytes w0lo, w0hi, w1lo, w1hi, w2lo, w2hi; the spread byte is w1lo xor w2lo, the tons seed w0lo xor w1hi, the freight seed w0hi xor w2hi.
    tons: 2 to 12; one job in 16 (tons seed low nibble 0) is freight: 21 to 30. m = jumps the 7 LY tank needs.
    Rate in half credits per LY: R2 = 4 + 2m + min(tons, 12) + 4 x max(0, tons - 12); pay in Cr = ((ly x R2) / 2) x f / 32 with f = 29 + spread / 32 (about +-10%), x 1.5 when illegal;
    reward byte = pay / 10 rounded (1 to 127: the cap is 1270 Cr); cost = byte x (27 + 3m) tenths of a credit: 30% of the pay for one jump, 3 points more per further jump."""
    w0, w1, w2 = s
    r = (w1 & 255) ^ (w2 & 255)
    r2 = (w0 & 255) ^ (w1 >> 8)
    r3 = (w0 >> 8) ^ (w2 >> 8)
    tons = 21 + r3 % 10 if r2 & 15 == 0 else 2 + (r2 >> 4) % 11
    m = (ly + 6) // 7
    r2h = 4 + 2 * m + min(tons, 12) + 4 * max(0, tons - 12)
    pay = (((ly * r2h) >> 1) * (29 + (r >> 5))) >> 5
    if legal:
        pay += pay >> 1
    byte = min(127, (pay + 5) // 10)
    return byte, m, byte * (27 + 3 * m), tons


def delivery_q(used, m):
    """the speed factor in quarters at delivery: 5 (+25%) within m jumps, 4 one jump slower, then 3, 2, 1"""
    k = used - m
    return 5 if k <= 0 else max(1, 5 - k)


def check_byte(x, y, start, rb):
    return x ^ y ^ start ^ rb ^ 0xA5


def jumps_left(counter_low, start):
    return JOB_JUMPS - ((counter_low - start) & 0xFF)


def job_valid(b):
    """b = the 5 saved bytes x, y, start, reward byte, check; the default sun bytes of a new game and an old save must fail"""
    return len(b) == 5 and b[3] != 0 and b[4] == check_byte(*b[:4])


def selftest():
    names = [name(s) for s in galaxy()]
    assert len(set(names)) > 200, "names are mostly distinct"
    lave = [s for s in galaxy() if name(s) == "Lave"]
    assert len(lave) == 1 and xy(lave[0]) == (0x14, 0xAD), (lave, "Lave is at x=&14, y=&AD (docs/_savegame.md)")
    assert "Leesti" in names and "Diso" in names and "Zaonce" in names
    assert not job_valid(bytes([0x27, 0x08, 0x01, 0x2A, 0x4D])), "the default sun bytes are not a job"
    assert job_valid(bytes([0x14, 0xAD, 7, 20, check_byte(0x14, 0xAD, 7, 20)]))
    assert jumps_left(10, 4) == 2 and jumps_left(1, 250) == 1 and jumps_left(3, 250) == -1 and jumps_left(7, 7) == 8      # wraps modulo 256
    for st in (0, 30, 200):
        for rand in (0, 17, 200):
            m = menu(lave[0], st, rand)
            assert MENU_MIN <= len(m) <= MENU_MAX or len(m) < MENU_MIN, len(m)
            assert [e['ly'] for e in m] == sorted(e['ly'] for e in m), 'closest first'
            for e in m:
                assert MIN_LY <= e["ly"] <= MAX_LY and 1 <= e["reward_byte"] <= 127 and e["cost"] >= 1 and 2 <= e["tons"] <= 30
    return lave[0]


def show(here, status=0, rand=0):
    print(f"from {name(here)} {xy(here)}, legal status {status}:")
    for k, e in enumerate(menu(here, status, rand), 1):
        print(f"  {k} {e['name']:<9} {e['ly']:>3} LY  {e['tons']:>2} t  fee {e['fee']:>5}  reward {e['reward']:>5}{'  *' if e['legal'] else ''}{'  (legal +%d)' % e['legal'] if e['legal'] else ''}")


if __name__ == "__main__":
    lave = selftest()
    print("selftest ok")
    if len(sys.argv) > 1:
        want = sys.argv[1].capitalize()
        here = next(s for s in galaxy() if name(s) == want)
        show(here, int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    else:
        for st, rand in ((0, 0), (0, 77), (40, 0), (120, 0)):
            show(lave, st, rand)
