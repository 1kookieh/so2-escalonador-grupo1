# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def caixa(ax, x, y, w, h, texto, cor="#ffffff", borda="black", estilo="-", tamanho=9, peso="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=cor, ec=borda,
                                ls=estilo, lw=1.1))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=tamanho, fontweight=peso)


def seta(ax, origem, destino, texto="", deslocamento=(0, 0.17)):
    ax.add_patch(FancyArrowPatch(origem, destino, arrowstyle="-|>", mutation_scale=11, lw=1.0, color="black"))
    if texto:
        meio = ((origem[0] + destino[0]) / 2 + deslocamento[0], (origem[1] + destino[1]) / 2 + deslocamento[1])
        ax.text(*meio, texto, fontsize=7.5, ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default=os.path.join(RAIZ, "resultados", "diagrama_arquitetura.png"))
    args = ap.parse_args()

    fig, ax = plt.subplots(figsize=(10, 6.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    caixa(ax, 0.1, 1.15, 9.8, 5.35, "", cor="#f4f4f4", borda="#444444", estilo="--")
    ax.text(0.25, 6.3, "container so2-grupo1 (docker run --cpus=1 ou --cpus=2), namespace de PIDs próprio",
            fontsize=8.5, fontweight="bold", va="center")

    caixa(ax, 0.35, 3.1, 3.4, 2.95, "")
    ax.text(2.05, 5.85, "escalonador (processo único)", fontsize=9, ha="center", fontweight="bold")
    caixa(ax, 0.5, 4.75, 1.5, 0.75, "fila de aptos\n(vetor fila[])", cor="#e8eef8", tamanho=8)
    caixa(ax, 2.1, 4.75, 1.5, 0.75, "tabela de tarefas\ntarefa_t[] (PCB)", cor="#e8eef8", tamanho=8)
    caixa(ax, 0.5, 3.3, 1.5, 1.2, "executar()\nlaço de eventos\nppoll + relógio\nCLOCK_MONOTONIC", cor="#e8eef8", tamanho=7.5)
    caixa(ax, 2.1, 3.3, 1.5, 1.2, "política\nFCFS | RR |\nprioridade", cor="#e8eef8", tamanho=8)

    caixa(ax, 6.1, 3.1, 3.65, 2.95, "")
    ax.text(7.92, 5.85, "trabalhadores (fork + exec)", fontsize=9, ha="center", fontweight="bold")
    ax.text(7.92, 5.55, "só um fica liberado por vez", fontsize=8, ha="center")
    caixa(ax, 6.25, 3.3, 1.0, 0.9, "P1\nSTOPPED", cor="#dddddd", tamanho=8)
    caixa(ax, 7.4, 3.3, 1.0, 0.9, "P2\nRUNNING", cor="#bfe3b4", tamanho=8, peso="bold")
    caixa(ax, 8.55, 3.3, 1.0, 0.9, "P3\nSTOPPED", cor="#dddddd", tamanho=8)

    seta(ax, (3.75, 5.3), (6.1, 5.3), "fork() + raise(SIGSTOP) + execl()")
    seta(ax, (3.75, 4.75), (6.1, 4.75), "SIGCONT / SIGSTOP, waitpid(WUNTRACED)")
    seta(ax, (6.1, 4.2), (3.75, 4.2), "resultado: stdout -> pipe (dup2)")
    seta(ax, (6.1, 3.65), (3.75, 3.65), "término: pidfd legível (pidfd_open + ppoll)")

    caixa(ax, 0.35, 1.45, 3.4, 1.0, "entradas/cenario_X.csv\n(id, chegada_ms, limite, prioridade)", cor="#fff4d6", tamanho=8.5)
    caixa(ax, 4.5, 1.45, 5.25, 1.0, "resultados/execucoes/<cenario>/<config>/rep<n>/\neventos.csv  processos.csv  escalonador.log\nresultados/resumo.csv", cor="#fff4d6", tamanho=8.5)
    seta(ax, (2.05, 2.45), (2.05, 3.1), "ler_entrada()", (0.7, 0))
    seta(ax, (3.2, 3.1), (5.6, 2.45), "registrar(), gravar_*()", (0.5, 0.1))

    caixa(ax, 0.1, 0.1, 9.8, 0.7,
          "kernel do host (compartilhado com o container): cgroup v2 cpu.max limita a CPU (cota CFS); namespace de PIDs isola a árvore de processos",
          cor="#e6e6e6", tamanho=8)

    fig.tight_layout()
    fig.savefig(args.saida, dpi=150)


if __name__ == "__main__":
    main()
