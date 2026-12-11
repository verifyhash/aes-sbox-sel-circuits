#!/usr/bin/env python3
"""Independent zero-dependency verifier for VerifyHash aes-sbox-sel circuits.

Computes both the FIPS-197 AES S-box (c=0) and AES Inverse S-box (c=1) from scratch
over GF(2)[x]/(x^8 + x^4 + x^3 + x + 1) (no hardcoded lookup tables), exhaustively
verifies all 512 (c, x) inputs on every JSON and SLP circuit in circuits/, checks
exact gate/depth/AND-depth/zero-NOT/zero-dead-gate invariants, and validates must-fail
mutation controls.
"""
import copy
import json
import pathlib
import re


def gf_mul(a: int, b: int) -> int:
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return r


def gf_inv(a: int) -> int:
    if a == 0:
        return 0
    r, base, e = 1, a, 254
    while e:
        if e & 1:
            r = gf_mul(r, base)
        base = gf_mul(base, base)
        e >>= 1
    return r


def aes_sbox_ref(x: int) -> int:
    b = gf_inv(x)
    y = 0
    for i in range(8):
        bit = (
            ((b >> i) & 1)
            ^ ((b >> ((i + 4) % 8)) & 1)
            ^ ((b >> ((i + 5) % 8)) & 1)
            ^ ((b >> ((i + 6) % 8)) & 1)
            ^ ((b >> ((i + 7) % 8)) & 1)
        )
        y |= bit << i
    return y ^ 0x63


SBOX_REF = [aes_sbox_ref(x) for x in range(256)]
INVSBOX_REF = [0] * 256
for _x, _y in enumerate(SBOX_REF):
    INVSBOX_REF[_y] = _x
assert SBOX_REF[0x00] == 0x63 and SBOX_REF[0x53] == 0xED
assert INVSBOX_REF[0x63] == 0x00 and INVSBOX_REF[0xED] == 0x53


def eval_sel(gates, outputs):
    n = len(gates)
    dep = [0] * 9
    ad = [0] * 9
    counts = {"AND": 0, "XOR": 0, "XNOR": 0}
    for i, (op, a, b) in enumerate(gates):
        if op not in counts:
            raise ValueError(f"Unsupported gate op {op!r}")
        if not (0 <= a < 9 + i and 0 <= b < 9 + i):
            raise ValueError(f"Invalid wire reference at gate {i}: ({a}, {b})")
        counts[op] += 1
        dep.append(max(dep[a], dep[b]) + 1)
        ad.append(max(ad[a], ad[b]) + (1 if op == "AND" else 0))

    used = [False] * (9 + n)
    stack = list(outputs)
    while stack:
        w = stack.pop()
        if w < 9 or used[w]:
            continue
        used[w] = True
        _, a, b = gates[w - 9]
        stack.append(a)
        stack.append(b)
    dead = sum(1 for i in range(n) if not used[9 + i])
    if dead != 0:
        raise ValueError(f"Circuit contains {dead} unused gate(s)")

    mismatches = 0
    for c in (0, 1):
        ref = INVSBOX_REF if c else SBOX_REF
        for x in range(256):
            w = [c] + [(x >> (7 - i)) & 1 for i in range(8)]
            for op, a, b in gates:
                va, vb = w[a], w[b]
                if op == "AND":
                    w.append(va & vb)
                elif op == "XOR":
                    w.append(va ^ vb)
                else:
                    w.append(1 ^ va ^ vb)
            y = 0
            for oi, ow in enumerate(outputs):
                y |= w[ow] << (7 - oi)
            if y != ref[x]:
                mismatches += 1

    max_d = max(dep[ow] for ow in outputs)
    max_ad = max(ad[ow] for ow in outputs)
    return mismatches, counts, max_d, max_ad


def parse_slp(path: pathlib.Path):
    name2id = {"c": 0}
    for i in range(8):
        name2id[f"x{i}"] = 1 + i
    gates = []
    outputs = [None] * 8
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(t\d+)\s*=\s*(AND|XOR|XNOR)\((\w+),\s*(\w+)\)$", line)
        if m:
            out_n, op, a_n, b_n = m.groups()
            name2id[out_n] = 9 + len(gates)
            gates.append([op, name2id[a_n], name2id[b_n]])
            continue
        mo = re.match(r"^y(\d)\s*=\s*(\w+)$", line)
        if mo:
            outputs[int(mo.group(1))] = name2id[mo.group(2)]
            continue
        raise ValueError(f"Unparsed SLP line: {line!r}")
    assert all(o is not None for o in outputs)
    return gates, outputs


def run_negative_controls(gates, outputs):
    g1 = copy.deepcopy(gates)
    for g in g1:
        if g[0] == "XOR":
            g[0] = "XNOR"
            break
    mm1, *_ = eval_sel(g1, outputs)
    assert mm1 > 0, "Negative control 1 (XOR->XNOR) unexpectedly passed!"

    o2 = list(outputs)
    o2[0], o2[1] = o2[1], o2[0]
    mm2, *_ = eval_sel(gates, o2)
    assert mm2 > 0, "Negative control 2 (output swap) unexpectedly passed!"


def main():
    root = pathlib.Path(__file__).resolve().parent / "circuits"
    json_files = sorted(root.glob("*.json"))
    assert json_files
    for jf in json_files:
        data = json.loads(jf.read_text())
        mm, cnt, max_d, max_ad = eval_sel(data["gates"], data["outputs"])
        assert mm == 0, f"{jf.name}: {mm} mismatches!"
        exp = data["counts"]
        assert cnt["AND"] == exp["AND"] and cnt["XOR"] == exp["XOR"] and cnt["XNOR"] == exp["XNOR"]
        assert len(data["gates"]) == exp["total"] and max_d == exp["depth"] and max_ad == exp["and_depth"]
        run_negative_controls(data["gates"], data["outputs"])
        sf = jf.with_suffix(".slp")
        sgates, souts = parse_slp(sf)
        assert sgates == data["gates"] and souts == data["outputs"]
        mm_s, *_ = eval_sel(sgates, souts)
        assert mm_s == 0
        print(
            f"[PASS] {jf.name} (+ {sf.name}): {len(data['gates'])}g "
            f"({cnt['AND']}A + {cnt['XOR']}X + {cnt['XNOR']}XN, 0 NOT), "
            f"depth={max_d}, AND-depth={max_ad} | 512/512 exact + 2/2 negative controls rejected"
        )
    print(f"ALL {len(json_files)} AES-SBOX-SEL CIRCUITS VERIFIED 512/512 OK.")


if __name__ == "__main__":
    main()
