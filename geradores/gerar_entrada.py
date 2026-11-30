# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import random
import sys

SEMENTES = {"A": 1101, "B": 1102, "C": 1103, "D": 1104}


def ler_calibracao(caminho):
    limites = {}
    with open(caminho, newline="") as f:
        for linha in csv.DictReader(f):
            limites[linha["tipo"]] = int(linha["limite"])
    return limites


def gerar(cenario, limites, semente):
    rng = random.Random(semente)
    curta, longa, media = limites["curta"], limites["longa"], limites["media"]
    tarefas = []
    for i in range(10):
        if cenario == "A":
            tarefas.append((longa, 0, 1))
        elif cenario == "B":
            tarefas.append((longa if i < 5 else curta, 0, 1))
        elif cenario == "C":
            tarefas.append((rng.randint(curta, longa), rng.randint(0, 2000), rng.randint(1, 5)))
        else:
            tarefas.append((media, 0, rng.randint(1, 5)))
    return tarefas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cenario", required=True, choices=list(SEMENTES))
    ap.add_argument("--calibracao", default="entradas/calibracao.csv")
    ap.add_argument("--semente", type=int)
    ap.add_argument("--saida")
    args = ap.parse_args()

    semente = args.semente if args.semente is not None else SEMENTES[args.cenario]
    tarefas = gerar(args.cenario, ler_calibracao(args.calibracao), semente)
    destino = open(args.saida, "w", newline="") if args.saida else sys.stdout
    escritor = csv.writer(destino, lineterminator="\n")
    escritor.writerow(["id", "chegada_ms", "limite", "prioridade"])
    for i, (limite, chegada, prioridade) in enumerate(tarefas, 1):
        escritor.writerow([f"P{i}", chegada, limite, prioridade])
    if args.saida:
        destino.close()


if __name__ == "__main__":
    main()
