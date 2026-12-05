# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "tests"))
from verificar import intervalos_de_execucao, ler_csv  # noqa: E402

TITULOS = {"fcfs": "FCFS", "prioridade": "Prioridade não preemptiva"}


def titulo_config(config):
    return f"Round Robin (quantum {config[4:]} ms)" if config.startswith("rr_q") else TITULOS[config]


def desenhar(pasta_execucao, entrada, titulo, destino):
    eventos = ler_csv(os.path.join(pasta_execucao, "eventos.csv"))
    tarefas = ler_csv(entrada)
    ids = [t["id"] for t in tarefas]
    linha = {id_: len(ids) - 1 - i for i, id_ in enumerate(ids)}
    cores = plt.get_cmap("tab10")

    fig, ax = plt.subplots(figsize=(10, 4.2))
    for inicio, fim, id_, _ in intervalos_de_execucao(eventos):
        ax.broken_barh([(inicio, fim - inicio)], (linha[id_] - 0.35, 0.7),
                       facecolors=cores(ids.index(id_) % 10), edgecolor="black", linewidth=0.3)
    for t in tarefas:
        ax.plot(float(t["chegada_ms"]), linha[t["id"]], marker="v", color="black", markersize=5)
    ax.set_yticks([linha[i] for i in ids])
    ax.set_yticklabels(ids)
    ax.set_xlabel("tempo (ms)")
    ax.set_title(titulo)
    ax.grid(axis="x", linewidth=0.3)
    fig.tight_layout()
    fig.savefig(destino, dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execucoes", default=os.path.join(RAIZ, "resultados", "execucoes"))
    ap.add_argument("--saida", default=os.path.join(RAIZ, "resultados", "gantt"))
    ap.add_argument("--repeticao", default="rep1")
    args = ap.parse_args()

    os.makedirs(args.saida, exist_ok=True)
    for cenario in sorted(os.listdir(args.execucoes)):
        entrada = os.path.join(RAIZ, "entradas", f"cenario_{cenario}.csv")
        for config in sorted(os.listdir(os.path.join(args.execucoes, cenario))):
            pasta = os.path.join(args.execucoes, cenario, config, args.repeticao)
            destino = os.path.join(args.saida, f"gantt_{cenario}_{config}.png")
            desenhar(pasta, entrada, f"Cenário {cenario} - {titulo_config(config)}", destino)
            print(destino)


if __name__ == "__main__":
    main()
