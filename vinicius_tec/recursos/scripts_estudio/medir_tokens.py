"""Mede o consumo real de tokens das sessões do Claude Code (somente leitura).

Uso:
  python medir_tokens.py                  # resumo de todas as sessões do projeto
  python medir_tokens.py --desde 2026-12-01
  python medir_tokens.py --sessao 2c1c779c  # detalhe de uma sessão (prefixo do id)

Lê os .jsonl em ~/.claude/projects/<projeto>/ (sessões e subagentes). Cada request é contado
uma vez (o mesmo message.id aparece em várias linhas). Custo em US$ é ESTIMATIVA: preços de
orquestracao.md, com leitura de cache a 0,1x, escrita de 5 min a 1,25x e de 1 h a 2x a entrada.
"""
import argparse
import json
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PRECO = {"haiku": (0.10, 0.50), "sonnet": (2, 10), "opus": (4, 20), "fable": (8, 40)}
PASTA = Path.home() / ".claude" / "projects" / "D--claude-video-editing"


def familia(modelo):
    return next((f for f in PRECO if f in (modelo or "")), None)


def ler(arq):
    """Devolve (requests em ordem, caracteres de resultado por ferramenta, nº de imagens)."""
    reqs, nomes, chars, imagens = {}, {}, Counter(), Counter()
    with open(arq, encoding="utf-8", errors="replace") as f:
        for linha in f:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            m = d.get("message")
            if not isinstance(m, dict):
                continue
            blocos = m.get("content") if isinstance(m.get("content"), list) else []
            if d.get("type") == "assistant":
                for b in blocos:
                    if b.get("type") == "tool_use":
                        nomes[b["id"]] = b["name"]
                u = m.get("usage")
                fam = familia(m.get("model"))
                if not u or not fam:
                    continue
                cc = u.get("cache_creation") or {}
                total_w = u.get("cache_creation_input_tokens") or 0
                w1h = cc.get("ephemeral_1h_input_tokens") or 0
                w5 = max(total_w - w1h, 0)
                r = u.get("cache_read_input_tokens") or 0
                e = u.get("input_tokens") or 0
                s = u.get("output_tokens") or 0
                pe, ps = PRECO[fam]
                partes = {"leitura": r * pe * .1, "escrita": (w5 * 1.25 + w1h * 2) * pe,
                          "entrada": e * pe, "saida": s * ps}
                reqs[m["id"]] = {"t": d.get("timestamp", ""), "fam": fam, "ctx": e + r + total_w,
                                 "r": r, "w": total_w, "e": e, "s": s,
                                 "custo": {k: v / 1e6 for k, v in partes.items()}}
            elif d.get("type") == "user":
                for b in blocos:
                    if not isinstance(b, dict) or b.get("type") != "tool_result":
                        continue
                    nome, c = nomes.get(b.get("tool_use_id"), "?"), b.get("content")
                    if isinstance(c, str):
                        chars[nome] += len(c)
                    for x in c if isinstance(c, list) else []:
                        if x.get("type") == "image":
                            imagens[nome] += 1
                        else:
                            chars[nome] += len(x.get("text") or "")
    return sorted(reqs.values(), key=lambda x: x["t"]), chars, imagens


def custo(reqs):
    return sum(sum(q["custo"].values()) for q in reqs)


def reescritas(reqs):
    """Requests que regravaram a maior parte do contexto (cache expirado, troca de modelo, compactação)."""
    return [q for a, q in zip(reqs, reqs[1:]) if q["w"] > 20000 and q["w"] > .5 * q["ctx"]]


def k(n):
    return f"{n / 1000:.0f}k"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", type=Path, default=PASTA)
    ap.add_argument("--desde", default="")
    ap.add_argument("--sessao", default="")
    a = ap.parse_args()

    principais, subs, chars, imgs = {}, defaultdict(list), Counter(), Counter()
    for arq in sorted(a.pasta.rglob("*.jsonl")):
        sub = "subagents" in arq.parts
        sid = arq.relative_to(a.pasta).parts[0].removesuffix(".jsonl")
        if not sid.startswith(a.sessao):
            continue
        reqs, c, i = ler(arq)
        reqs = [q for q in reqs if q["t"] >= a.desde]
        if not reqs:
            continue
        if sub:
            subs[sid].append(reqs)
        else:
            principais[sid] = reqs
            chars += c
            imgs += i

    print("sessao    inicio      req  ctx1  mediana  max   regrav  subag  US$princ  US$sub  modelos")
    for sid, r in sorted(principais.items(), key=lambda x: -custo(x[1])):
        ctx = [q["ctx"] for q in r]
        print(f"{sid[:8]}  {r[0]['t'][:10]}  {len(r):4}  {k(ctx[0]):>4}  {k(st.median(ctx)):>6}  {k(max(ctx)):>5}"
              f"  {len(reescritas(r)):5}  {len(subs[sid]):5}  {custo(r):9.2f}  {sum(map(custo, subs[sid])):6.2f}"
              f"  {dict(Counter(q['fam'] for q in r))}")

    grupos = {"principal": [q for r in principais.values() for q in r],
              "subagentes": [q for l in subs.values() for r in l for q in r]}
    for nome, qs in grupos.items():
        if not qs:
            continue
        tot = Counter()
        for q in qs:
            tot.update(q["custo"])
        ctx = [q["ctx"] for q in qs]
        soma = sum(tot.values())
        print(f"\n{nome}: {len(qs)} requests, US$ {soma:.2f}, contexto mediano {k(st.median(ctx))}, "
              f"saida media {st.mean(q['s'] for q in qs):.0f} tokens")
        print("  custo por tipo: " + ", ".join(f"{t} {v / soma:.0%}" for t, v in tot.most_common()))
        por_fam = Counter()
        for q in qs:
            por_fam[q["fam"]] += sum(q["custo"].values())
        print("  custo por modelo: " + ", ".join(f"{f} US$ {v:.2f}" for f, v in por_fam.most_common()))
        faixas = Counter()
        for q in qs:
            f = "<100k" if q["ctx"] < 1e5 else "100-200k" if q["ctx"] < 2e5 else "200-400k" if q["ctx"] < 4e5 else ">400k"
            faixas[f] += sum(q["custo"].values())
        print("  custo por tamanho de contexto: " + ", ".join(f"{f} {v / soma:.0%}" for f, v in faixas.most_common()))

    rw = [q for r in principais.values() for q in reescritas(r)]
    print(f"\nregravacoes de cache (sessoes principais): {len(rw)}, US$ {sum(q['custo']['escrita'] for q in rw):.2f}")
    print("resultados de ferramentas (sessoes principais, mil caracteres): "
          + ", ".join(f"{n} {v // 1000}" for n, v in chars.most_common(10)))
    print("imagens lidas: " + ", ".join(f"{n} {v}" for n, v in imgs.most_common(6)))


if __name__ == "__main__":
    main()
