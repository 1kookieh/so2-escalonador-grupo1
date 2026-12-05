# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import glob
import os
import statistics
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
METRICAS = ["espera_media_ms", "resposta_media_ms", "espera_max_ms", "turnaround_medio_ms",
            "suspensoes_total", "tempo_total_ms"]
CONFIGS = [("fcfs", 0), ("rr", 10), ("rr", 50), ("rr", 200), ("prioridade", 0)]
ROTULOS = {("fcfs", 0): "FCFS", ("rr", 10): "RR 10 ms", ("rr", 50): "RR 50 ms",
           ("rr", 200): "RR 200 ms", ("prioridade", 0): "Prioridade"}
CENARIOS = ["A", "B", "C", "D"]


def ler_csv(caminho):
    with open(caminho, newline="") as f:
        return list(csv.DictReader(f))


def media_desvio(valores):
    desvio = statistics.stdev(valores) if len(valores) > 1 else 0.0
    return statistics.mean(valores), desvio


def tabela_resumo(resumo, saida):
    grupos = defaultdict(list)
    for linha in resumo:
        grupos[(linha["cenario"], linha["politica"], int(float(linha["quantum_ms"])))].append(linha)
    tabela = {}
    with open(os.path.join(saida, "tabela_consolidada.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cenario", "politica", "quantum_ms", "n"] + [f"{m}_{s}" for m in METRICAS for s in ("media", "desvio")])
        for cenario in CENARIOS:
            for politica, quantum in CONFIGS:
                linhas = grupos[(cenario, politica, quantum)]
                if not linhas:
                    continue
                valores = {}
                registro = [cenario, politica, quantum, len(linhas)]
                for m in METRICAS:
                    media, desvio = media_desvio([float(l[m]) for l in linhas])
                    valores[m] = (media, desvio)
                    registro += [f"{media:.3f}", f"{desvio:.3f}"]
                tabela[(cenario, politica, quantum)] = valores
                w.writerow(registro)
    return tabela


def processos_por_execucao(raiz_execucoes):
    por_tarefa = defaultdict(lambda: defaultdict(list))
    for arq in glob.glob(os.path.join(raiz_execucoes, "*", "*", "rep*", "processos.csv")):
        partes = arq.split(os.sep)
        cenario, config = partes[-4], partes[-3]
        politica, quantum = ("rr", int(config[4:])) if config.startswith("rr_q") else (config, 0)
        for p in ler_csv(arq):
            por_tarefa[(cenario, politica, quantum)][p["id"]].append(p)
    return por_tarefa


def tabela_tarefas(por_tarefa, saida):
    campos = ["espera_ms", "resposta_ms", "turnaround_ms", "suspensoes"]
    entradas = {c: {t["id"]: t for t in ler_csv(os.path.join(RAIZ, "entradas", f"cenario_{c}.csv"))} for c in CENARIOS}
    with open(os.path.join(saida, "tabela_por_tarefa.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cenario", "politica", "quantum_ms", "id", "limite", "chegada_ms", "prioridade"]
                   + [f"{c}_{s}" for c in campos for s in ("media", "desvio")])
        for cenario in CENARIOS:
            for politica, quantum in CONFIGS:
                tarefas = por_tarefa.get((cenario, politica, quantum), {})
                for id_ in sorted(tarefas, key=lambda x: int(x[1:])):
                    ent = entradas[cenario][id_]
                    linha = [cenario, politica, quantum, id_, ent["limite"], ent["chegada_ms"], ent["prioridade"]]
                    for c in campos:
                        media, desvio = media_desvio([float(p[c]) for p in tarefas[id_]])
                        linha += [f"{media:.3f}", f"{desvio:.3f}"]
                    w.writerow(linha)


def tabela_curtas_b(por_tarefa, saida):
    curtas = [f"P{i}" for i in range(6, 11)]
    resultado = {}
    with open(os.path.join(saida, "tabela_B_curtas.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["politica", "quantum_ms", "espera_curtas_media_ms", "espera_curtas_desvio_ms",
                    "espera_longas_media_ms", "resposta_curtas_media_ms"])
        for politica, quantum in CONFIGS:
            tarefas = por_tarefa.get(("B", politica, quantum))
            if not tarefas:
                continue
            reps = len(tarefas["P1"])
            por_rep = [statistics.mean(float(tarefas[i][r]["espera_ms"]) for i in curtas) for r in range(reps)]
            longas = statistics.mean(float(p["espera_ms"]) for i in ("P1", "P2", "P3", "P4", "P5") for p in tarefas[i])
            resp = statistics.mean(float(p["resposta_ms"]) for i in curtas for p in tarefas[i])
            media, desvio = media_desvio(por_rep)
            resultado[(politica, quantum)] = (media, desvio)
            w.writerow([politica, quantum, f"{media:.3f}", f"{desvio:.3f}", f"{longas:.3f}", f"{resp:.3f}"])
    return resultado


def grafico_espera(tabela, saida):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    largura = 0.16
    for k, config in enumerate(CONFIGS):
        medias = [tabela[(c,) + config]["espera_media_ms"][0] / 1000 for c in CENARIOS]
        erros = [tabela[(c,) + config]["espera_media_ms"][1] / 1000 for c in CENARIOS]
        ax.bar([i + (k - 2) * largura for i in range(4)], medias, largura, yerr=erros, capsize=2, label=ROTULOS[config])
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"Cenário {c}" for c in CENARIOS])
    ax.set_ylabel("espera média (s)")
    ax.legend(ncol=5, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.12))
    ax.grid(axis="y", linewidth=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "grafico_espera_media.png"), dpi=130)
    plt.close(fig)


def grafico_quantum(tabela, saida):
    quantums = [10, 50, 200]
    metricas = [("resposta_media_ms", "resposta média (ms)"), ("suspensoes_total", "suspensões"),
                ("tempo_total_ms", "tempo total (s)")]
    fig, eixos = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, (metrica, rotulo) in zip(eixos, metricas):
        for c in CENARIOS:
            escala = 1000 if metrica == "tempo_total_ms" else 1
            medias = [tabela[(c, "rr", q)][metrica][0] / escala for q in quantums]
            erros = [tabela[(c, "rr", q)][metrica][1] / escala for q in quantums]
            ax.errorbar(quantums, medias, yerr=erros, marker="o", capsize=2, label=f"Cenário {c}")
        ax.set_xscale("log")
        ax.set_xticks(quantums)
        ax.set_xticklabels([str(q) for q in quantums])
        ax.set_xlabel("quantum (ms)")
        ax.set_ylabel(rotulo)
        ax.grid(linewidth=0.3)
    eixos[1].set_yscale("log")
    eixos[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "grafico_quantum.png"), dpi=130)
    plt.close(fig)


def grafico_curtas_b(curtas, saida):
    fig, ax = plt.subplots(figsize=(6.5, 4))
    rotulos = [ROTULOS[c] for c in CONFIGS if c in curtas]
    medias = [curtas[c][0] / 1000 for c in CONFIGS if c in curtas]
    erros = [curtas[c][1] / 1000 for c in CONFIGS if c in curtas]
    ax.bar(rotulos, medias, yerr=erros, capsize=3, color="#4c72b0")
    ax.set_ylabel("espera média das tarefas curtas (s)")
    ax.grid(axis="y", linewidth=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "grafico_B_curtas.png"), dpi=130)
    plt.close(fig)


def leitura_cpu_stat(caminho):
    with open(caminho) as f:
        return {k: int(v) for k, v in (l.split() for l in f)}


def consolidar_container(saida):
    base = os.path.join(saida, "container")
    if not os.path.isdir(base):
        return
    resumos = defaultdict(list)
    for arq in glob.glob(os.path.join(base, "cpus*", "rep*", "resumo.csv")):
        cpus = int(arq.split(os.sep)[-3][4:])
        resumos[cpus].append(ler_csv(arq)[0])
    stats = defaultdict(lambda: defaultdict(list))
    for l in ler_csv(os.path.join(base, "docker_stats.csv")):
        stats[int(l["cpus"])][int(l["repeticao"])].append(float(l["cpu_perc"]))
    nano = {int(l["cpus"]): l["nano_cpus"] for l in ler_csv(os.path.join(base, "nanocpus.csv"))}
    with open(os.path.join(saida, "tabela_container.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cpus", "nano_cpus", "n", "tempo_total_media_ms", "tempo_total_desvio_ms", "espera_media_media_ms",
                    "espera_media_desvio_ms", "resposta_media_media_ms", "resposta_media_desvio_ms",
                    "amostras_stats", "cpu_perc_media", "cpu_perc_max", "periodos_cfs", "periodos_limitados",
                    "tempo_limitado_ms"])
        for cpus in sorted(resumos):
            linhas = resumos[cpus]
            t = media_desvio([float(l["tempo_total_ms"]) for l in linhas])
            e = media_desvio([float(l["espera_media_ms"]) for l in linhas])
            r = media_desvio([float(l["resposta_media_ms"]) for l in linhas])
            amostras = [v for rep in stats[cpus].values() for v in rep]
            cfs = [leitura_cpu_stat(a) for a in glob.glob(os.path.join(base, f"cpus{cpus}", "rep*", "cpu_stat.txt"))]
            w.writerow([cpus, nano.get(cpus, ""), len(linhas), f"{t[0]:.3f}", f"{t[1]:.3f}", f"{e[0]:.3f}", f"{e[1]:.3f}",
                        f"{r[0]:.3f}", f"{r[1]:.3f}", len(amostras),
                        f"{statistics.mean(amostras):.2f}" if amostras else "", f"{max(amostras):.2f}" if amostras else "",
                        f"{statistics.mean(c['nr_periods'] for c in cfs):.1f}", f"{statistics.mean(c['nr_throttled'] for c in cfs):.1f}",
                        f"{statistics.mean(c['throttled_usec'] for c in cfs) / 1000:.1f}"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=os.path.join(RAIZ, "resultados"))
    args = ap.parse_args()

    resumo = ler_csv(os.path.join(args.saida, "resumo.csv"))
    tabela = tabela_resumo(resumo, args.saida)
    por_tarefa = processos_por_execucao(os.path.join(args.saida, "execucoes"))
    tabela_tarefas(por_tarefa, args.saida)
    curtas = tabela_curtas_b(por_tarefa, args.saida)
    grafico_espera(tabela, args.saida)
    grafico_quantum(tabela, args.saida)
    grafico_curtas_b(curtas, args.saida)
    consolidar_container(args.saida)


if __name__ == "__main__":
    main()
