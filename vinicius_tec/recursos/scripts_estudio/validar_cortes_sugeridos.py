# Uso: python validar_cortes_sugeridos.py <pasta_do_projeto> <cortes_sugeridos.json> [--transcricao legenda/transcricao.json]
# Confere se cada corte sugerido cai em fronteira natural de fala (fim de frase ou pausa) e mostra a junção lida.
# cortes_sugeridos.json: [{"inicio": s, "fim": s, "motivo": "...", "prioridade": "alta|media|baixa"}] na linha do tempo do vídeo (já sem silêncios).
# Regras: início = fim de uma palavra; fim = início de uma palavra; em cada ponta, fim de frase (. ? ! ...) ou pausa >= 0,25 s;
# nenhuma palavra cruzada por dentro; corte >= 3 s; sem sobreposição; total <= 15% da duração (aviso).
import json, os, sys

TOL, PAUSA, MIN_CORTE, MAX_TOTAL = 0.15, 0.25, 3.0, 0.15

def carregar(proj, caminho):
    t = json.load(open(os.path.join(proj, caminho), encoding="utf-8"))
    return [{"w": w["word"].strip(), "s": w["start"], "e": w["end"]} for s in t["segments"] for w in s.get("words", [])]

def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    proj, cj = a[0], a[1]
    tr = a[a.index("--transcricao") + 1] if "--transcricao" in a else "legenda/transcricao.json"
    P = carregar(proj, tr)
    cortes = json.load(open(cj, encoding="utf-8"))
    dur = P[-1]["e"]
    erros, total, prev_fim = [], 0.0, -1
    for i, c in enumerate(sorted(cortes, key=lambda x: x["inicio"]), 1):
        ini, fim = c["inicio"], c["fim"]
        pre = [k for k, w in enumerate(P) if w["e"] <= ini + TOL]
        pos = [k for k, w in enumerate(P) if w["s"] >= fim - TOL]
        if not pre or not pos:
            erros.append(f"corte {i}: fora da transcrição"); continue
        kp, kn = pre[-1], pos[0]
        wa, wn = P[kp], P[kn]
        if abs(wa["e"] - ini) > TOL: erros.append(f"corte {i}: início {ini:.2f} não coincide com o fim de palavra (mais próximo {wa['e']:.2f} '{wa['w']}')")
        if abs(wn["s"] - fim) > TOL: erros.append(f"corte {i}: fim {fim:.2f} não coincide com o início de palavra (mais próximo {wn['s']:.2f} '{wn['w']}')")
        if any(w["s"] < ini - TOL and w["e"] > ini + TOL for w in P) or any(w["s"] < fim - TOL and w["e"] > fim + TOL for w in P):
            erros.append(f"corte {i}: atravessa uma palavra")
        gap_ini = (P[kp + 1]["s"] - wa["e"]) if kp + 1 < len(P) else 9
        gap_fim = (wn["s"] - P[kn - 1]["e"]) if kn > 0 else 9
        if not (wa["w"][-1:] in ".?!…" or gap_ini >= PAUSA): erros.append(f"corte {i}: o início corta no meio de uma frase ('{wa['w']}', pausa {gap_ini:.2f} s)")
        if not (P[kn - 1]["w"][-1:] in ".?!…" or gap_fim >= PAUSA): erros.append(f"corte {i}: o fim cai no meio de uma frase ('{P[kn-1]['w']}' / '{wn['w']}', pausa {gap_fim:.2f} s)")
        if fim - ini < MIN_CORTE: erros.append(f"corte {i}: curto demais ({fim-ini:.1f} s)")
        if ini < prev_fim: erros.append(f"corte {i}: sobrepõe o anterior")
        prev_fim = fim; total += fim - ini
        antes = " ".join(w["w"] for w in P[max(0, kp - 5):kp + 1]); depois = " ".join(w["w"] for w in P[kn:kn + 6])
        print(f"corte {i} [{c.get('prioridade','')}] {ini:.2f}-{fim:.2f} ({fim-ini:.1f} s): ...{antes} || {depois}...")
    pct = total / dur
    print(f"total cortado: {total:.1f} s ({pct:.0%} de {dur:.0f} s)")
    if pct > MAX_TOTAL: erros.append(f"total acima de {MAX_TOTAL:.0%}")
    print("OK" if not erros else "\n".join("ERRO " + e for e in erros))
    sys.exit(1 if erros else 0)

main()
