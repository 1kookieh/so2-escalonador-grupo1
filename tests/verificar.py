# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import math
import os
import sys
from collections import defaultdict

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
INICIOS = ("iniciou", "retomado")
FIMS = ("suspenso", "finalizado")


def ler_csv(caminho):
    with open(caminho, newline="") as f:
        return list(csv.DictReader(f))


def ler_esperado(caminho=None):
    caminho = caminho or os.path.join(RAIZ, "tests", "esperado_primos.csv")
    return {int(l["limite"]): int(l["primos"]) for l in ler_csv(caminho)}


def intervalos_de_execucao(eventos):
    abertos, intervalos = {}, []
    for e in eventos:
        instante, id_, nome = float(e["instante_ms"]), e["id"], e["evento"]
        if nome in INICIOS:
            abertos[id_] = instante
        elif nome in FIMS and id_ in abertos:
            intervalos.append((abertos.pop(id_), instante, id_, nome))
    return sorted(intervalos)


def fatias_autorizadas(inicio, id_, chegadas, finais, quantum_ms, tolerancia_ms=1.0):
    """Quantos quanta a tarefa podia rodar: a fila vazia no fim de um quantum estende a execucao.

    A tolerancia cobre o escalonador acordando alguns microssegundos depois do fim do quantum
    e admitindo, nesse mesmo instante, uma chegada que ja estava vencida.
    """
    primeiro = inicio + quantum_ms + tolerancia_ms
    na_fila = [o for o in chegadas if o != id_ and chegadas[o] <= primeiro and finais.get(o, math.inf) > primeiro]
    if na_fila:
        return 1
    depois = [chegadas[o] for o in chegadas if o != id_ and chegadas[o] > primeiro]
    if not depois:
        return 1
    return max(1, math.ceil((min(depois) - tolerancia_ms - inicio) / quantum_ms))


def chave_ordem(t, usa_prioridade):
    prioridade = int(t["prioridade"]) if usa_prioridade else 0
    return (prioridade, float(t["chegada_ms"]), int(t["ordem"]))


def verificar_execucao(pasta, entrada, politica, quantum_ms, esperado):
    resultados = []

    def registrar(nome, ok, detalhe=""):
        resultados.append((nome, bool(ok), detalhe))

    eventos = ler_csv(os.path.join(pasta, "eventos.csv"))
    processos = {p["id"]: p for p in ler_csv(os.path.join(pasta, "processos.csv"))}
    tarefas = ler_csv(entrada)
    for ordem, t in enumerate(tarefas):
        t["ordem"] = ordem
    por_id = {t["id"]: t for t in tarefas}

    registrar("todas as tarefas finalizadas", sorted(processos) == sorted(por_id)
              and sum(e["evento"] == "finalizado" for e in eventos) == len(tarefas))

    erros = [i for i, p in processos.items() if int(p["resultado"]) != esperado[int(por_id[i]["limite"])]]
    registrar("resultado igual a contar_primos(limite)", not erros, ",".join(erros))

    intervalos = intervalos_de_execucao(eventos)
    sobreposicoes = [(a[2], b[2]) for a, b in zip(intervalos, intervalos[1:]) if b[0] < a[1]]
    registrar("nunca duas tarefas rodando ao mesmo tempo", not sobreposicoes, str(sobreposicoes[:3]))

    suspensoes = sum(e["evento"] == "suspenso" for e in eventos)
    registrar("suspensoes de processos.csv batem com eventos.csv",
              suspensoes == sum(int(p["suspensoes"]) for p in processos.values()))

    criados = {e["id"]: float(e["instante_ms"]) for e in eventos if e["evento"] == "criado"}
    inicios = {}
    for e in eventos:
        if e["evento"] == "iniciou":
            inicios[e["id"]] = float(e["instante_ms"])
    ordem_inicio = sorted(inicios, key=inicios.get)

    if politica in ("fcfs", "prioridade"):
        registrar("zero suspensoes", suspensoes == 0, f"{suspensoes} suspensoes")
        usa_prioridade = politica == "prioridade"
        escolhas_erradas = []
        for k, id_ in enumerate(ordem_inicio):
            ainda_nao_rodaram = ordem_inicio[k:]
            candidatas = [i for i in ainda_nao_rodaram if criados[i] < inicios[id_]]
            melhor = min(candidatas, key=lambda i: chave_ordem(por_id[i], usa_prioridade))
            if melhor != id_:
                escolhas_erradas.append(f"{id_} (devia ser {melhor})")
        registrar("ordem de inicio conforme a politica", not escolhas_erradas, "; ".join(escolhas_erradas))
    else:
        excessos = []
        finais = {e["id"]: float(e["instante_ms"]) for e in eventos if e["evento"] == "finalizado"}
        chegadas = {i: float(p["chegada_ms"]) for i, p in processos.items()}
        for inicio, fim, id_, nome in intervalos:
            if nome == "suspenso":
                excessos.append((fim - inicio - fatias_autorizadas(inicio, id_, chegadas, finais, quantum_ms) * quantum_ms, id_))
        maior = max(excessos) if excessos else (0.0, "-")
        registrar("RR: maior excesso sobre o quantum (ms)", True, f"{maior[0]:.3f} em {maior[1]}")
        registrar("RR: nenhuma fatia menor que o quantum",
                  all(e[0] >= -0.001 for e in excessos),
                  f"menor excesso {min(excessos)[0]:.3f}" if excessos else "")
    return resultados


def verificar_consistencia_entre_politicas(raiz_execucoes, esperado):
    resultados = []
    for cenario in sorted(os.listdir(raiz_execucoes)):
        vistos = defaultdict(set)
        for config in sorted(os.listdir(os.path.join(raiz_execucoes, cenario))):
            for rep in sorted(os.listdir(os.path.join(raiz_execucoes, cenario, config))):
                arq = os.path.join(raiz_execucoes, cenario, config, rep, "processos.csv")
                if os.path.exists(arq):
                    for p in ler_csv(arq):
                        vistos[p["id"]].add(int(p["resultado"]))
        divergentes = [i for i, v in vistos.items() if len(v) != 1]
        resultados.append((f"cenario {cenario}: resultado igual nas cinco configuracoes", not divergentes,
                           ",".join(divergentes)))
    return resultados


def interpretar_config(nome):
    if nome.startswith("rr_q"):
        return "rr", float(nome[4:])
    return nome, 0.0


def verificar_tudo(raiz_execucoes, esperado, saida_csv=None):
    linhas, falhas = [], 0
    for cenario in sorted(os.listdir(raiz_execucoes)):
        entrada = os.path.join(RAIZ, "entradas", f"cenario_{cenario}.csv")
        for config in sorted(os.listdir(os.path.join(raiz_execucoes, cenario))):
            politica, quantum = interpretar_config(config)
            for rep in sorted(os.listdir(os.path.join(raiz_execucoes, cenario, config))):
                pasta = os.path.join(raiz_execucoes, cenario, config, rep)
                log = os.path.join(pasta, "escalonador.log")
                checks = verificar_execucao(pasta, entrada, politica, quantum, esperado)
                if os.path.exists(log):
                    ok = "ECHILD ok" in open(log).read()
                    checks.append(("waitpid(-1) retornou ECHILD", ok, ""))
                for nome, ok, detalhe in checks:
                    linhas.append([cenario, config, rep, nome, "ok" if ok else "FALHOU", detalhe])
                    falhas += not ok
    for nome, ok, detalhe in verificar_consistencia_entre_politicas(raiz_execucoes, esperado):
        linhas.append(["-", "-", "-", nome, "ok" if ok else "FALHOU", detalhe])
        falhas += not ok
    if saida_csv:
        with open(saida_csv, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["cenario", "config", "repeticao", "teste", "resultado", "detalhe"])
            w.writerows(linhas)
    return linhas, falhas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execucao", help="pasta com eventos.csv e processos.csv de uma execucao")
    ap.add_argument("--entrada")
    ap.add_argument("--politica")
    ap.add_argument("--quantum", type=float, default=0)
    ap.add_argument("--tudo", help="pasta resultados/execucoes")
    ap.add_argument("--saida", help="csv com o relatorio da verificacao")
    args = ap.parse_args()

    esperado = ler_esperado()
    if args.tudo:
        linhas, falhas = verificar_tudo(args.tudo, esperado, args.saida)
        excessos = [float(l[5].split()[0]) for l in linhas if l[3].startswith("RR: maior excesso")]
        print(f"{len(linhas)} verificacoes, {falhas} falhas")
        if excessos:
            print(f"maior excesso do RR em todas as execucoes: {max(excessos):.3f} ms")
        return 1 if falhas else 0

    checks = verificar_execucao(args.execucao, args.entrada, args.politica, args.quantum, esperado)
    for nome, ok, detalhe in checks:
        print(f"[{'ok' if ok else 'FALHOU'}] {nome} {detalhe}")
    return 0 if all(c[1] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
