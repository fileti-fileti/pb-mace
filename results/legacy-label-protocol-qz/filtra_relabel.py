#!/usr/bin/env python3
"""filtra_relabel.py — portão por frame da rotulagem qz (REFTRAJ).

    python3 filtra_relabel.py vacancia-14wat/relabel_qz/loteA            # tabela + resumo (lê relabel.out)
    python3 filtra_relabel.py vacancia-14wat/relabel_qz/loteA --resumo   # só o resumo (bom para acompanhar)

Por frame (= cada 'ENERGY| Total FORCE_EVAL'): SCF convergiu? Fe(III) min / Fe(II) max do Mulliken.
Aceito = convergiu E Fe(III) min >= F3MIN E Fe(II) max <= F2MAX. Grava aceitos.txt (índices do POOL ORIGINAL).
"""
import os, re, sys

F3MIN, F2MAX = 4.40, 0.50
if any("interface-1np" in os.path.abspath(x) for x in sys.argv[1:] if not x.startswith("-")):
    F3MIN, F2MAX = 3.90, 0.70   # interface: Fe57 de superfície ~4,0 / Fe64 ~0,65 no estado fundamental (teste ATOMIC 08/11)
F3MIN = float(os.environ.get("PORTAO_F3MIN", F3MIN)); F2MAX = float(os.environ.get("PORTAO_F2MAX", F2MAX))


def rotulos(d, inp="relabel.inp"):
    """Rótulo de kind (Fe2/Fe3/...) por átomo, na ordem do input."""
    L = open(os.path.join(d, inp)).read().splitlines()
    lab, dentro = [], False
    for l in L:
        s = l.split()
        if not s:
            continue
        u = s[0].upper()
        if u == "&COORD":
            dentro = True; continue
        if u.startswith("&END") and len(s) > 1 and s[1].upper() == "COORD":
            dentro = False; continue
        if dentro and u == "@INCLUDE":
            for m in open(os.path.join(d, s[1].strip("'\""))):
                t = m.split()
                if len(t) >= 4 and not t[0].startswith("&"):
                    lab.append(t[0])
            continue
        if dentro and len(s) >= 4 and not s[0].startswith(("&", "#", "!")) and u not in ("UNIT", "SCALED"):
            lab.append(s[0])
        if u == "COORD_FILE_NAME" and not lab:
            X = open(os.path.join(d, s[1])).read().splitlines()
            lab = [x.split()[0] for x in X[2:2 + int(X[0].split()[0])]]
    if not lab:
        sys.exit("ERRO: não achei as coordenadas/rótulos no input")
    return lab


def main():
    d = sys.argv[1]
    so_resumo = "--resumo" in sys.argv
    lab = rotulos(d)
    idx_pool = [int(x) for x in open(os.path.join(d, "indices.txt")).read().split()]
    out = os.path.join(d, "relabel.out")
    fr, ev, mul, emul = [], [], {}, False
    for l in open(out, errors="replace"):
        if "Mulliken Population Analysis" in l:
            mul, emul = {}, True; continue
        if emul:
            t = l.split()
            if l.lstrip().startswith("# Total charge"):
                emul = False
            elif len(t) == 7 and t[0].isdigit():
                mul[int(t[0])] = float(t[6])
            continue
        if "SCF run converged" in l or "outer SCF loop converged" in l:
            ev.append("ok")
        elif "NOT converged" in l or "FAILED to converge" in l:
            ev.append("falha")
        elif "ENERGY| Total FORCE_EVAL" in l:
            conv = ("falha" not in ev) and ("ok" in ev)
            f3 = [s for i, s in mul.items() if lab[i - 1] == "Fe3"]
            f2 = [abs(s) for i, s in mul.items() if lab[i - 1] == "Fe2"]
            fr.append(dict(E=float(l.split()[-1]), conv=conv,
                           f3=min(f3) if f3 else float("nan"), f2=max(f2) if f2 else float("nan")))
            ev, mul = [], {}
    aceitos, linhas = [], []
    for k, f in enumerate(fr):
        p = idx_pool[k] if k < len(idx_pool) else -1
        if not f["conv"]:
            st = "NAO_CONV"
        elif (f["f3"] != f["f3"] or f["f3"] >= F3MIN) and (f["f2"] != f["f2"] or f["f2"] <= F2MAX):   # NaN = sem Fe (água pura)
            st = "OK"; aceitos.append(p)
        else:
            st = "ESTADO"
        linhas.append(f"{k + 1:4d} pool {p:4d}  E {f['E']:.6f}  Fe3min {f['f3']:+.2f}  Fe2max {f['f2']:+.2f}  {st}")
    if not so_resumo:
        print("\n".join(linhas))
    n = len(fr)
    nc = sum(not f["conv"] for f in fr)
    print(f"{d}: {n}/{len(idx_pool)} frames feitos | OK {len(aceitos)} | NAO_CONV {nc} | ESTADO {n - nc - len(aceitos)}"
          f"  (portão Fe3 >= {F3MIN}, Fe2 <= {F2MAX})")
    open(os.path.join(d, "aceitos.txt"), "w").write("\n".join(map(str, aceitos)) + "\n")


if __name__ == "__main__":
    main()
