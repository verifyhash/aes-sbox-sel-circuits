# Combined AES S-Box / Inverse S-Box (`aes-sbox-sel`) at AND-Depth 6: 148-Gate (`d=28`) and 149-Gate (`d=27`) Circuits

Machine-verified, zero-dead-gate straight-line programs strictly over the 2-input gate basis `{AND, XOR, XNOR}` (zero `NOT` gates) for the **combined forward/inverse FIPS-197 AES S-box** (`aes-sbox-sel`, 9 inputs -> 8 outputs: `c = 0` computes AES S-box, `c = 1` computes AES Inverse S-box).

Both circuits achieve **AND-depth 6** (`41 AND` gates, `0 NOT` gates) and strictly reduce the smallest known gate count at `AND-depth <= 6` relative to both the **NIST Circuit Complexity Repository** (`usnistgov/Circuits`, November 2026) and **`Joe-b-20/xor-circuit-research`** (November 2026).

---

## Summary of Results

| Circuit | Total Gates | AND | XOR | XNOR | NOT | Gate Depth (`GD`) | AND-Depth (`AD`) | Files |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`aes_sbox_sel_a41_ad6_g148_gd28`** | **148** | 41 | 101 | 6 | 0 | **28** | **6** | [JSON](circuits/aes_sbox_sel_a41_ad6_g148_gd28.json) / [SLP](circuits/aes_sbox_sel_a41_ad6_g148_gd28.slp) |
| **`aes_sbox_sel_a41_ad6_g149_gd27`** | **149** | 41 | 102 | 6 | 0 | **27** | **6** | [JSON](circuits/aes_sbox_sel_a41_ad6_g149_gd27.json) / [SLP](circuits/aes_sbox_sel_a41_ad6_g149_gd27.slp) |

### Full Comparison Against Published Prior Art (`aes-sbox-sel`)

| Source | Circuit | Gates | AND | XOR+XNOR+NOT | NOT | `GD` | `AD` | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| NIST `usnistgov/Circuits` (Nov 2026) | `aes-sbox-sel-a41-ad6-g151-gd24-xx110-10` | 151 | 41 | 110 | 0 | 24 | 6 | Smallest `aes-sbox-sel` in NIST repo |
| NIST `usnistgov/Circuits` (Nov 2026) | `aes-sbox-sel-a40-ad7-g153-gd28-xx113-6` | 153 | 40 | 113 | 0 | 28 | 7 | Best `AD=7` in NIST repo |
| `Joe-b-20/xor-circuit-research` (Nov 2026) | `aes-sbox-sel-a41-ad6-g150-gd23-xx109-44` | 150 | 41 | 109 | 0 | 23 | 6 | Previous smallest `AD=6` circuit |
| `Joe-b-20/xor-circuit-research` (Nov 2026) | `aes-sbox-sel-a40-ad7-g146-gd34-xxn106-41-1` | 146 | 40 | 106 | 1 | 34 | 7 | Smaller total gates via higher `AD=7`, `GD=34`, and 1 `NOT` |
| **This Release (`VerifyHash`)** | **`aes_sbox_sel_a41_ad6_g149_gd27`** | **149** | **41** | **108** | **0** | **27** | **6** | **`-1` gate vs `Joe-b-20` `AD=6` (`-2` vs NIST)** |
| **This Release (`VerifyHash`)** | **`aes_sbox_sel_a41_ad6_g148_gd28`** | **148** | **41** | **107** | **0** | **28** | **6** | **New smallest `AD <= 6` (`-2` vs `Joe-b-20`, `-3` vs NIST; `-6` depth & `-1` AD vs `146@d34,AD7`)** |

*Note on Pareto trade-offs:* At `GD <= 23` (`AD=6`), `Joe-b-20`'s `150g @ d23` remains smaller; at `AD = 7` / `GD = 34` (allowing `NOT`), `Joe-b-20`'s `146g @ d34` uses fewer total gates. This release strictly advances the **`AD <= 6`** gate-count frontier to **148 gates** (`GD=28`) and **149 gates** (`GD=27`) strictly over `{AND, XOR, XNOR}`.

---

## Algebraic Structure

The combined circuit exploits the rank-4 multiplicative automorphism $\lambda = \texttt{0xae} \in \mathbb{F}_{2^8}^*$, for which both $I \oplus \lambda A^{-1}$ and $A \oplus \lambda I$ have $\mathbb{F}_2$-rank **4**, allowing a single shared 33-AND, AND-depth-4 $\mathbb{F}_{2^8}$ inverter (`9 + 2 + 4 + 18` ANDs) wrapped by two rank-4 `select`-gated stages (`4 + 33 + 4 = 41` ANDs, total AND-depth 6):
- **Input Stage (`AD0 + AD1`):** 4 input linear combinations (`V_in`), 4 `AND` gates with `c`, directly merged via 13-input linear minimization into the generalized $\mathbb{F}_{2^4}$ tower basis change (`4A + 31X` for `148g`, `4A + 32X` for `149g`).
- **Core Inverter (`AD2–AD5`):** 9-AND Karatsuba norm + 6-AND `XNOR` $\mathbb{F}_{2^4}$ inversion + 18-AND / 25-XOR Baur–Strassen transposed output recombination.
- **Output Stage (`AD6`):** 4 `V_in` XORs + 4 `AND` gates with `c` + depth-balanced 15-XOR recombination.

---

## Verification

```bash
python3 verify_aes_sbox_sel.py
sha256sum -c SHA256SUMS
```

---

## References

1. NIST, *FIPS PUB 197: Advanced Encryption Standard (AES)*, 2001.
2. J. Boyar and R. Peralta, *A Small Depth-16 Circuit for the AES S-Box*, SEC 2012.
3. NIST Circuit Complexity Project, `usnistgov/Circuits` (`data/slp/aes/aes-sbox-sel/`), accessed December 2026.
4. `Joe-b-20/xor-circuit-research` (`circuits/aes-sbox-sel/`), November 2026.
