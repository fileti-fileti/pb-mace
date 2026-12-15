#!/usr/bin/env python3
"""consolida_dataset.py — passo 2 do consolidador: todos os rótulos qz -> extxyz do MACE (train / valid / test).

    cd ~/prussian-blue/cubo/dataset
    $CONDA_PREFIX/bin/python3 consolida_dataset.py              # ensaio: só o relatório (nada é gravado)
    $CONDA_PREFIX/bin/python3 consolida_dataset.py --grava      # grava consolidado/{todos,train,valid,test}.xyz + frames.tsv
        [--val 0.10] [--test 0.05] [--semente 2026] [--forca]

Fontes: os mesmos blocos do inventario_rotulos.py (relabel.out + indices.txt, exclusões iguais), as parcial_* de cada
bloco e o legado agua-pura/REFTRAJ.out. Por arquivo de saída:
  * frames do .out (cada 'ENERGY| Total FORCE_EVAL'): convergência e portão Fe(III) min / Fe(II) max do Mulliken,
    com o portão do filtra_relabel.py (interface-1np: 3,90/0,70; demais 4,40/0,50; sem Fe: só convergência);
  * geometria e forças do <PROJECT>-pos-1.xyz / <PROJECT>-frc-1.xyz da MESMA pasta, casadas pela ENERGIA do comentário
    (E = ..., 10 casas) e não pela posição no arquivo: o CP2K anexa a esses arquivos a cada tentativa (loteA: 5 FE e
    50 frames de forças). Frame sem par de energia (ou parcial antiga sem frc) não entra e é contado.
Duplicatas (o mesmo frame rotulado em blocos/pools diferentes, cadeias refeitas, parciais): chave = espécies +
posições arredondadas a 1e-4 Å; fica o de MENOR energia válida e o ΔE entre cópias vai para o relatório.
Unidades: energia Ha -> eV, forças Ha/bohr -> eV/Å (CODATA 2018). Saída com REF_energy / REF_forces (chaves padrão do
MACE recente: --energy_key REF_energy --forces_key REF_forces), config_type por sistema/evento, pbc T T T, célula do
&CELL ABC do input. Divisão por GRUPO inteiro (janela jNN nos eventos; trechos de 20 frames consecutivos do pool nas
AIMD), estratificada por config_type, para frames correlacionados não caírem dos dois lados.
Sem --forca, não grava se houver bloco principal sem PROGRAM ENDED (rótulo ainda rodando ou morto).
"""
import glob, hashlib, os, random, re, sys
from collections import Counter, defaultdict
import numpy as np

DS = os.path.dirname(os.path.abspath(__file__))
FORA = ("/testes", "_v1_", "/parcial_", "_mic", "agua-no-cubo", "interface-1np_v1", "/arquivo_dataset")
HA_EV = 27.211386245988
HAB_EVA = HA_EV / 0.529177210903


def arg(nome, padrao):
    return type(padrao)(sys.argv[sys.argv.index(nome) + 1]) if nome in sys.argv else padrao


def le_inp(inp):
    """PROJECT, célula ABC e rótulos de kind por átomo (Fe2/Fe3/...), como o filtra_relabel.py."""
    d = os.path.dirname(inp); proj, abc, lab, dentro, pilha = None, None, [], False, []
    for l in open(inp, errors="replace"):
        s = l.split("!")[0].split()
        if not s:
            continue
        u = s[0].upper()
        if u.startswith("&END"):
            if len(s) > 1 and s[1].upper() == "COORD":
                dentro = False
            if pilha:
                pilha.pop()
            continue
        if u.startswith("&"):
            pilha.append(u[1:])
            if u == "&COORD":
                dentro = True
            continue
        if u in ("PROJECT", "PROJECT_NAME") and "GLOBAL" in pilha:
            proj = s[1]
        elif u == "ABC" and pilha and pilha[-1] == "CELL":
            abc = [float(x) for x in s[-3:]]
        elif dentro and u == "@INCLUDE":
            for m in open(os.path.join(d, s[1].strip("'\""))):
                t = m.split()
                if len(t) >= 4 and not t[0].startswith("&"):
                    lab.append(t[0])
        elif dentro and len(s) >= 4 and u not in ("UNIT", "SCALED"):
            lab.append(s[0])
        elif u == "COORD_FILE_NAME" and not lab:
            X = open(os.path.join(d, s[1])).read().splitlines()
            lab = [x.split()[0] for x in X[2:2 + int(X[0].split()[0])]]
    return proj, abc, lab


def portao(caminho):
    """Fe(III) mín / Fe(II) máx por sistema. Cubos: as duplicatas mostram dois estados que passam no 4,40 (cópia alta
    da 1ª geração bNN com Fe3min 4,40–4,47, ΔE até 0,09 Ha; cópia baixa das cadeias kNN com 4,50–4,54). Histograma de
    Fe3min: pico bom 4,51–4,54 (cubo-puro) e 4,50–4,53 (cubo222), cauda ruim 4,30–4,47 e poucos frames ambíguos entre os
    dois -> corte no pé do pico bom: 4,51 e 4,50."""
    if "interface-1np" in caminho:
        return (3.90, 0.70)
    if "cubo-puro" in caminho:
        return (4.51, 0.50)
    if "cubo222" in caminho:
        return (4.50, 0.50)
    return (4.40, 0.50)


def frames_out(out, lab, f3min, f2max):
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
            f3 = min(f3) if f3 else float("nan"); f2 = max(f2) if f2 else float("nan")
            ok = conv and (f3 != f3 or f3 >= f3min) and (f2 != f2 or f2 <= f2max)
            fr.append(dict(E=float(l.split()[-1]), conv=conv, ok=ok, f3=f3, f2=f2))
            ev, mul = [], {}
    return fr


class PorEnergia(dict):
    """frames de um XMOL indexados pela energia do comentário; busca com tolerância (o .out e o comentário imprimem a
    energia com nº de casas diferente) e, havendo repetição, a ÚLTIMA ocorrência (tentativa mais nova)."""
    def busca(self, E, tol=1e-8):
        for ch in (f"{E:.6f}", f"{E + 1e-6:.6f}", f"{E - 1e-6:.6f}"):
            for e, v in reversed(self.get(ch, [])):
                if abs(e - E) < tol:
                    return v
        return None


def le_tabela(f):
    """forças no formato tabela do CP2K ('ATOMIC FORCES in [a.u.]', sem energia): lista de (espécies, array) na ordem."""
    L, sp, F, dentro = [], [], [], False
    for l in open(f, errors="replace"):
        if "ATOMIC FORCES in" in l:
            sp, F, dentro = [], [], True; continue
        if dentro and l.strip().startswith("SUM OF ATOMIC FORCES"):
            L.append((sp, np.array(F))); dentro = False; continue
        t = l.split()
        if dentro and len(t) >= 6 and t[0].isdigit():
            sp.append(t[2]); F.append([float(x) for x in t[3:6]])
    return L


def le_xmol(f):
    R = PorEnergia()
    if not f or not os.path.isfile(f):
        return R
    with open(f, errors="replace") as h:
        prim = next((l for l in h if l.strip()), "")
    if not prim.split() or not prim.split()[0].isdigit():
        return le_tabela(f)
    with open(f, errors="replace") as h:
        while True:
            l = h.readline()
            if not l:
                break
            if not l.strip():
                continue
            n = int(l.split()[0]); c = h.readline()
            m = re.search(r"E\s*=\s*(-?\d+\.\d+)", c)
            sp, X = [], np.empty((n, 3))
            for i in range(n):
                t = h.readline().split(); sp.append(t[0]); X[i] = [float(x) for x in t[1:4]]
            if m:
                e = float(m.group(1)); R.setdefault(f"{e:.6f}", []).append((e, (sp, X)))
    return R


def acha(d, proj, tipo):
    """<PROJECT>-<tipo>-1.xyz; se não existir, o único *-<tipo>-1.xyz da pasta (vacancia-14wat: o template fixa o
    FILENAME das forças, que saem em REFTRAJ-frc-1.xyz)."""
    f = os.path.join(d, f"{proj}-{tipo}-1.xyz")
    if os.path.isfile(f):
        return f
    c = sorted(glob.glob(os.path.join(d, f"*-{tipo}-1.xyz")))
    return c[0] if len(c) == 1 else None


def config_type(rel):
    t = rel.split("/")
    if t[0] == "eventos":
        return f"{'interface' if t[1].startswith('interface') else t[1]}_{t[2]}"
    base = {"agua-pura-new": "agua_350K", "agua-pura": "agua_300K_legado", "cubo-puro-new": "cubo_puro",
            "cubo222-new": "cubo222", "vacancia-14wat": "vacancia_aimd"}
    if t[0] == "interface-1np-new":
        return "interface_longa" if "longa" in t else "interface_aimd"
    return base.get(t[0], t[0])


def grupo(rel, ct, idx_pool):
    m = re.search(r"/rotulos/(j\d+)", rel)
    if rel.startswith("eventos/") and m:
        return f"{ct}:{m.group(1)}"
    return f"{ct}:{idx_pool // 20 if idx_pool >= 0 else 'x'}"


def main():
    grava, forca = "--grava" in sys.argv, "--forca" in sys.argv
    fval, ftest, sem = arg("--val", 0.10), arg("--test", 0.05), arg("--semente", 2026)
    fontes = []                                    # (pasta do bloco, saída, input, índices do pool)
    blocos = sorted(os.path.dirname(f) for f in glob.glob(os.path.join(DS, "**", "relabel.out"), recursive=True)
                    if os.path.isfile(os.path.join(os.path.dirname(f), "indices.txt")))
    blocos = [b for b in blocos if not any(x in os.path.relpath(b, DS).join("//") for x in FORA)]
    abertos = []; fatias = {}
    for b in blocos:
        pars = sorted(glob.glob(os.path.join(b, "parcial_*", "relabel.out")))
        proj_b = le_inp(os.path.join(b, "relabel.inp"))[0]; fm = acha(b, proj_b, "frc")
        semf = [o for o in pars if acha(os.path.dirname(o), proj_b, "frc") is None]
        if pars and semf and fm:
            T = le_xmol(fm)
            if isinstance(T, list):                # loteA: REFTRAJ-frc-1.xyz acumulou as tentativas, em ordem
                seq = semf + [os.path.join(b, "relabel.out")]
                n = [open(o, errors="replace").read().count("ENERGY| Total FORCE_EVAL") for o in seq]
                if sum(n) == len(T):
                    i0 = 0
                    for o, m in zip(seq, n):
                        fatias[o] = T[i0:i0 + m]; i0 += m
        idx = [int(x) for x in open(os.path.join(b, "indices.txt")).read().split()]
        if "PROGRAM ENDED" not in open(os.path.join(b, "relabel.out"), errors="replace").read():
            abertos.append(os.path.relpath(b, DS))
        for out in [os.path.join(b, "relabel.out")] + sorted(glob.glob(os.path.join(b, "parcial_*", "relabel.out"))):
            fontes.append((b, out, os.path.join(b, "relabel.inp"), idx))
    leg = os.path.join(DS, "agua-pura", "REFTRAJ.out")
    if os.path.isfile(leg):
        fontes.append((os.path.dirname(leg), leg, os.path.join(DS, "agua-pura", "REFTRAJ.inp"), list(range(1, 171))))
    C = defaultdict(Counter); quadros = {}; dE = []; Fmax = []; tabelas = []; Cd = defaultdict(list); pares = []
    for b, out, inp, idx in fontes:
        rel = os.path.relpath(b, DS); ct = config_type(rel)
        proj, abc, lab = le_inp(inp)
        d = os.path.dirname(out)
        P = le_xmol(acha(d, proj, "pos")); F = fatias[out] if out in fatias else le_xmol(acha(d, proj, "frc"))
        FR = frames_out(out, lab, *portao(b))
        if isinstance(F, list):                    # forças em tabela (sem E): só por ordem, e só se a contagem bate
            tabelas.append(f"{os.path.relpath(d, DS)} ({len(F)} tabelas / {len(FR)} FE)")
        for k, f in enumerate(FR):
            c = C[ct]; c["FE"] += 1
            if not f["conv"]:
                c["nao_conv"] += 1; continue
            if not f["ok"]:
                c["estado"] += 1; continue
            pp = P.busca(f["E"]) if not isinstance(P, list) else None
            ff = (F[k] if len(F) == len(FR) else None) if isinstance(F, list) else F.busca(f["E"])
            if pp is None or ff is None:
                c["sem_par"] += 1; continue
            (sp, X), (spf, Fo) = pp, ff
            if sp != spf or len(sp) != len(lab):
                c["especies"] += 1; continue
            chave = hashlib.md5((" ".join(sp) + np.round(X, 4).tobytes().hex()).encode()).hexdigest()
            q = dict(ct=ct, rel=os.path.relpath(out, DS), k=k + 1, pool=idx[k] if k < len(idx) else -1, sp=sp, X=X,
                     F=Fo * HAB_EVA, E=f["E"] * HA_EV, abc=abc, f3=f["f3"], f2=f["f2"])
            if chave in quadros:
                c["dup"] += 1; dE.append(abs(quadros[chave]["E"] - q["E"])); Cd[ct].append(dE[-1])
                if dE[-1] / HA_EV > 1e-3:
                    a_, b_ = sorted([quadros[chave], q], key=lambda x: x["E"])
                    pares.append(f"{ct}\t{dE[-1] / HA_EV:.5f}\t{a_['rel']}\t{a_['k']}\t{a_['f3']:.2f}\t{a_['f2']:.2f}"
                                 f"\t{b_['rel']}\t{b_['k']}\t{b_['f3']:.2f}\t{b_['f2']:.2f}")
                if q["E"] < quadros[chave]["E"]:
                    quadros[chave] = q
                continue
            quadros[chave] = q; c["novos"] += 1; Fmax.append(np.abs(q["F"]).max())
    Q = list(quadros.values()); porct = Counter(q["ct"] for q in Q)
    print(f"{'config_type':24s} {'FE':>6s} {'n.conv':>6s} {'estado':>6s} {'s/par':>6s} {'dup':>5s} {'FINAL':>6s}")
    for ct in sorted(C):
        c = C[ct]
        print(f"{ct:24s} {c['FE']:6d} {c['nao_conv']:6d} {c['estado']:6d} {c['sem_par'] + c['especies']:6d} {c['dup']:5d} {porct[ct]:6d}")
    print(f"{'TOTAL':24s} {sum(c['FE'] for c in C.values()):6d} {'':6s} {'':6s} {'':6s} {'':5s} {len(Q):6d}")
    if dE:
        dE = np.array(dE) / HA_EV
        print(f"\nduplicatas: {len(dE)} | ΔE entre cópias (Ha): mediana {np.median(dE):.1e}, máx {dE.max():.1e}, "
              f"> 1e-4: {(dE > 1e-4).sum()}, > 1e-3: {(dE > 1e-3).sum()}, > 1e-2: {(dE > 1e-2).sum()}  (fica a de menor E)")
        for ct in sorted(Cd):
            v = np.array(Cd[ct]) / HA_EV
            print(f"   {ct:22s} {len(v):4d} pares | > 1e-4: {(v > 1e-4).sum():3d} | > 1e-3: {(v > 1e-3).sum():3d} | "
                  f"> 1e-2: {(v > 1e-2).sum():3d} | máx {v.max():.1e} Ha")
    if pares:
        with open(os.path.join(DS, "duplicatas_dE.tsv"), "w") as h:
            h.write("config_type\tdE_Ha\tbaixa_origem\tframe\tFe3min\tFe2max\talta_origem\tframe\tFe3min\tFe2max\n")
            h.write("\n".join(pares) + "\n")
        print(f"   pares com ΔE > 1e-3 Ha -> duplicatas_dE.tsv ({len(pares)}; 'baixa' = cópia que fica)")
    for ct in sorted(porct):
        g = [q["f3"] - portao(q["rel"])[0] for q in Q if q["ct"] == ct and q["f3"] == q["f3"]]
        if g:
            print(f"   {ct:22s} Fe3min − portão: mín {min(g):+.3f} | aceitos a < 0,03 do corte: {sum(x < 0.03 for x in g)}")
    Fmax = np.array([np.abs(q["F"]).max() for q in Q])
    print(f"|F| máx por frame (eV/Å): mediana {np.median(Fmax):.2f}, p99 {np.percentile(Fmax, 99):.2f}, máx {Fmax.max():.2f}"
          f" ({sum(Fmax > 15)} frames > 15)")
    if tabelas:
        print(f"\nforças em formato tabela ({len(tabelas)}): " + "; ".join(tabelas[:15]))
    if abertos:
        print(f"\nblocos principais SEM PROGRAM ENDED ({len(abertos)}): " + ", ".join(abertos[:20]))
    G = defaultdict(list)
    fam = lambda ct: re.sub(r"TSr?$", "", ct)      # TS e TSr sorteiam junto com o evento-mãe (W4a, W4b): com 4–5
    for q in Q:                                    # janelas sozinhos, 1 janela (25% dos frames de TS) ia para valid
        q["grupo"] = grupo(q["rel"], q["ct"], q["pool"]); G[fam(q["ct"])].append(q["grupo"])
    rnd = random.Random(sem); dest = {}
    for ct, gs in sorted(G.items()):              # v8: cota em FRAMES (não em grupos): grupos de tamanho desigual
        tam = Counter(gs); u = sorted(tam); rnd.shuffle(u); n = len(u); N = sum(tam.values())
        alvo_v = fval * N if n >= 4 else 0; alvo_t = ftest * N if n >= 8 else 0; nv = nt = 0
        for g in u:                                # (ex.: agua_350K, último trecho do pool com 2 frames)
            if abs(nv + tam[g] - alvo_v) < abs(nv - alvo_v):     # só entra se aproxima da cota
                dest[g] = "valid"; nv += tam[g]
            elif abs(nt + tam[g] - alvo_t) < abs(nt - alvo_t):
                dest[g] = "test"; nt += tam[g]
            else:
                dest[g] = "train"
    cnt = Counter((q["ct"], dest[q["grupo"]]) for q in Q)
    print(f"\ndivisão por grupo (val {fval}, test {ftest}, semente {sem}):")
    for ct in sorted(porct):
        print(f"  {ct:24s} train {cnt[(ct, 'train')]:5d} | valid {cnt[(ct, 'valid')]:4d} | test {cnt[(ct, 'test')]:4d} "
              f"| {len({q['grupo'] for q in Q if q['ct'] == ct})} grupos (sorteio: {fam(ct)})")
    if not grava:
        print("\n(ensaio: nada gravado; --grava para escrever consolidado/)"); return
    if abertos and not forca:
        sys.exit("\nNÃO gravado: há blocos sem PROGRAM ENDED (use --forca para gravar mesmo assim)")
    O = os.path.join(DS, "consolidado"); os.makedirs(O, exist_ok=True)
    arqs = {k: open(os.path.join(O, f"{k}.xyz"), "w") for k in ("todos", "train", "valid", "test")}
    tsv = open(os.path.join(O, "frames.tsv"), "w"); tsv.write("i\tconfig_type\tgrupo\tdestino\torigem\tframe\tpool\tE_eV\n")
    for i, q in enumerate(sorted(Q, key=lambda q: (q["ct"], q["rel"], q["k"])), 1):
        a, b, c = q["abc"]
        txt = [f"{len(q['sp'])}",
               f'Lattice="{a:.6f} 0.0 0.0 0.0 {b:.6f} 0.0 0.0 0.0 {c:.6f}" Properties=species:S:1:pos:R:3:REF_forces:R:3 '
               f'REF_energy={q["E"]:.8f} config_type={q["ct"]} grupo={q["grupo"]} pbc="T T T"']
        txt += [f"{s:2s} {x:14.8f} {y:14.8f} {z:14.8f} {fx:14.8f} {fy:14.8f} {fz:14.8f}"
                for s, (x, y, z), (fx, fy, fz) in zip(q["sp"], q["X"], q["F"])]
        bloco = "\n".join(txt) + "\n"; arqs["todos"].write(bloco); arqs[dest[q["grupo"]]].write(bloco)
        tsv.write(f"{i}\t{q['ct']}\t{q['grupo']}\t{dest[q['grupo']]}\t{q['rel']}\t{q['k']}\t{q['pool']}\t{q['E']:.6f}\n")
    for f in list(arqs.values()) + [tsv]:
        f.close()
    print(f"\n-> {O}/ todos.xyz train.xyz valid.xyz test.xyz frames.tsv ({len(Q)} frames)")


if __name__ == "__main__":
    main()
