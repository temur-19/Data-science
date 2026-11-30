import argparse
import itertools
import re

NOP = "NOP"
DEPTH = 5

# var: (IF/ID/EX/MEM/WB ps, t_reg ps, ketma-ketlik, n)
VARIANTS = {
    1: ([200, 100, 200, 200, 100], 20, 1, 100),
    2: ([250, 150, 200, 300, 100], 20, 2, 200),
    3: ([300, 100, 250, 300, 100], 25, 3, 500),
    4: ([200, 150, 150, 250, 150], 10, 4, 1000),
    5: ([350, 200, 300, 350, 150], 30, 5, 50),
    6: ([250, 100, 300, 250, 100], 15, 1, 400),
    7: ([200, 200, 200, 200, 200], 20, 2, 10),
    8: ([300, 150, 200, 400, 100], 20, 3, 250),
}

SEQUENCES = {
    1: ["LDUR X1, [X0, #0]", "ADD X2, X1, X3", "SUB X4, X2, X5", "STUR X4, [X0, #8]"],
    2: ["ADD X1, X2, X3", "LDUR X4, [X1, #0]", "AND X5, X4, X6", "ORR X7, X1, X5"],
    3: ["SUBI X9, X9, #1", "ADD X10, X9, X11", "LDUR X12, [X10, #16]",
        "ADD X13, X12, X12", "STUR X13, [X10, #24]"],
    4: ["LDUR X1, [X0, #0]", "LDUR X2, [X0, #8]", "ADD X3, X1, X2",
        "STUR X3, [X0, #16]", "ADDI X0, X0, #24"],
    5: ["AND X1, X2, X3", "ORR X4, X5, X6", "ADD X7, X1, X4",
        "SUB X8, X7, X1", "STUR X8, [X9, #0]"],
}


def ps(x):
    return f"{x:,.0f}".replace(",", " ")


def parse(instr):
    """(dest, sources, xotiraga murojaat) qaytaradi."""
    if instr == NOP:
        return None, [], False
    op = instr.split()[0].upper()
    regs = re.findall(r"X\d+", instr.upper())
    if op == "STUR":
        return None, regs, True
    return regs[0], regs[1:], op == "LDUR"


def raw_dependencies(prog):
    """Har bir manba registr uchun eng yaqin ishlab chiqaruvchi: (i, j, reg, d)."""
    info = [parse(x) for x in prog]
    deps = []
    for j, (_, srcs, _) in enumerate(info):
        for s in sorted(set(srcs)):
            for i in range(j - 1, -1, -1):
                if info[i][0] == s:
                    deps.append((i, j, s, j - i))
                    break
    return deps


def simulate(prog):
    """Forwardingsiz konveyer. Har bir instruksiya uchun IF/ID/EX boshlanish takti."""
    info = [parse(x) for x in prog]
    n = len(prog)
    if_s, id_s, ex_s = [0] * n, [0] * n, [0] * n
    for k in range(n):
        if_s[k] = 1 if k == 0 else id_s[k - 1]
        id_s[k] = max(if_s[k] + 1, ex_s[k - 1] if k else 0)
        ready_wb = 0
        for s in set(info[k][1]):
            for i in range(k - 1, -1, -1):
                if info[i][0] == s:
                    ready_wb = max(ready_wb, ex_s[i] + 2)  # ishlab chiqaruvchi WB takti
                    break
        ex_s[k] = max(id_s[k] + 1, ready_wb + 1)
    total = ex_s[-1] + 2
    return if_s, id_s, ex_s, total


def diagram(prog):
    if_s, id_s, ex_s, total = simulate(prog)
    w = 5
    lines = ["Takt".ljust(24) + "".join(str(c).ljust(w) for c in range(1, total + 1))]
    for k, ins in enumerate(prog):
        cells = [""] * (total + 2)
        for c in range(if_s[k], id_s[k]):
            cells[c] = "IF"
        for c in range(id_s[k], ex_s[k]):
            cells[c] = "ID"
        cells[ex_s[k]], cells[ex_s[k] + 1], cells[ex_s[k] + 2] = "EX", "MEM", "WB"
        lines.append(ins.ljust(24) + "".join(cells[c].ljust(w) for c in range(1, total + 1)))
    return "\n".join(lines)


def insert_nops(prog):
    """Kerakli joyga NOP qo'yadi (d < 3 bo'lsa)."""
    out, out_dest = [], []
    for ins in prog:
        dest, srcs, _ = parse(ins)
        need = 0
        for s in set(srcs):
            for pos in range(len(out) - 1, -1, -1):
                if out_dest[pos] == s:
                    need = max(need, 3 - (len(out) - pos))
                    break
        for _ in range(need):
            out.append(NOP)
            out_dest.append(None)
        out.append(ins)
        out_dest.append(dest)
    return out


def must_keep_order(info, i, j):
    di, si, mi = info[i]
    dj, sj, mj = info[j]
    if di and di in sj:                      # RAW
        return True
    if dj and dj in si:                      # WAR
        return True
    if di and di == dj:                      # WAW
        return True
    if mi and mj and (di is None or dj is None):   # xotiraga yozish tartibi
        return True
    return False


def best_reorder(prog):
    """Bog'liqliklarni buzmaydigan eng kam NOP beradigan tartib (to'liq qidiruv)."""
    n = len(prog)
    info = [parse(x) for x in prog]
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if must_keep_order(info, i, j)]
    best, best_nops = list(prog), len(insert_nops(prog)) - n
    for perm in itertools.permutations(range(n)):
        pos = {orig: p for p, orig in enumerate(perm)}
        if any(pos[i] > pos[j] for i, j in pairs):
            continue
        cand = [prog[k] for k in perm]
        nops = len(insert_nops(cand)) - n
        if nops < best_nops:
            best, best_nops = cand, nops
    return best


def main():
    ap = argparse.ArgumentParser(description="Konveyerli protsessor hisob-kitobi")
    ap.add_argument("--var", type=int, choices=sorted(VARIANTS))
    ap.add_argument("--stages", type=int, nargs=5, metavar=("IF", "ID", "EX", "MEM", "WB"))
    ap.add_argument("--treg", type=int)
    ap.add_argument("--seq", type=int, choices=sorted(SEQUENCES))
    ap.add_argument("--n", type=int)
    ap.add_argument("--prog", help="o'z ketma-ketligingiz, instruksiyalar ';' bilan ajratiladi")
    a = ap.parse_args()

    var = a.var or (None if a.stages else 8)
    stages, treg, seq, n = [300, 150, 200, 400, 100], 20, 3, 250
    if var:
        stages, treg, seq, n = VARIANTS[var]
    stages = a.stages or stages
    treg = a.treg if a.treg is not None else treg
    seq = a.seq or seq
    n = a.n or n
    prog = [x.strip() for x in a.prog.split(";") if x.strip()] if a.prog else SEQUENCES[seq]

    # 1) takt davri
    t_single = sum(stages)
    t_pipe = max(stages) + treg
    print("=== 1) Takt davri ===")
    print(f"Bosqichlar (IF/ID/EX/MEM/WB): {stages} ps, t_reg = {treg} ps")
    print(f"Konveyersiz: T = {' + '.join(map(str, stages))} = {ps(t_single)} ps")
    print(f"Konveyerli : T = max({', '.join(map(str, stages))}) + {treg} = {ps(t_pipe)} ps")

    # 2) n ta instruksiya uchun vaqt va tezlanish
    time_single = n * t_single
    time_pipe = (n + DEPTH - 1) * t_pipe
    print(f"\n=== 2) n = {n} ta instruksiya ===")
    print(f"Konveyersiz: {n} * {ps(t_single)} = {ps(time_single)} ps")
    print(f"Konveyerli : ({n} + {DEPTH - 1}) * {ps(t_pipe)} = {ps(time_pipe)} ps")
    print(f"Tezlanish  : S = {time_single / time_pipe:.3f}")
    print(f"Limit n->inf: S = {t_single} / {t_pipe} = {t_single / t_pipe:.3f}")

    # 3) bog'liqliklar va forwardingsiz diagramma
    print("\n=== 3) Bog'liqliklar (RAW) ===")
    for k, ins in enumerate(prog, 1):
        print(f"I{k}: {ins}")
    for i, j, reg, d in raw_dependencies(prog):
        note = "" if d >= 3 else f"  -> {3 - d} NOP kerak"
        print(f"I{i + 1} -> I{j + 1}: {reg}, d = {d}{note}")
    print("\nForwardingsiz konveyer diagrammasi (qaytarilgan ID = stall):")
    print(diagram(prog))
    cycles0 = simulate(prog)[3]
    print(f"Jami: {cycles0} takt (ideal: {len(prog) + DEPTH - 1})")

    # 4) NOP va qayta tartiblash
    k = len(prog)
    with_nop = insert_nops(prog)
    print("\n=== 4) NOP qo'yish ===")
    print("; ".join(with_nop))
    c1 = simulate(with_nop)[3]
    print(f"NOP soni: {len(with_nop) - k}, takt: {c1}, foydali CPI = {c1}/{k} = {c1 / k:.2f}")

    reordered = best_reorder(prog)
    reordered_nop = insert_nops(reordered)
    c2 = simulate(reordered_nop)[3]
    print("\nQayta tartiblash + NOP:")
    print("; ".join(reordered_nop))
    print(f"NOP soni: {len(reordered_nop) - k}, takt: {c2}, foydali CPI = {c2}/{k} = {c2 / k:.2f}")
    if reordered == prog:
        print("(Qayta tartiblash yordam bermadi: instruksiyalar bog'liqlik zanjirida.)")

    t_seq_single = k * t_single
    t_seq_pipe = c2 * t_pipe
    print(f"\nShu ketma-ketlik vaqti: konveyersiz {ps(t_seq_single)} ps, "
          f"konveyerli {ps(t_seq_pipe)} ps, tezlanish {t_seq_single / t_seq_pipe:.2f}")


if __name__ == "__main__":
    main()