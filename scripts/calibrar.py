# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import statistics
import subprocess
import time

ALVOS_MS = {"curta": 200, "media": 1000, "longa": 2000}
FAIXAS_MS = {"curta": (100, 300), "media": (900, 1100), "longa": (1500, 3000)}
REPETICOES = 7


def medir(trabalhador, limite):
    tempos = []
    for _ in range(REPETICOES):
        inicio = time.monotonic()
        saida = subprocess.run([trabalhador, str(limite)], capture_output=True, text=True, check=True)
        tempos.append((time.monotonic() - inicio) * 1000)
    return statistics.median(tempos), min(tempos), max(tempos), int(saida.stdout)


def calibrar(trabalhador, alvo):
    limite = 3_000_000
    for _ in range(12):
        mediana, minimo, maximo, primos = medir(trabalhador, limite)
        if abs(mediana - alvo) / alvo < 0.03:
            break
        limite = int(round(limite * (alvo / mediana) ** (1 / 1.4), -3))
    return limite, mediana, minimo, maximo, primos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trabalhador", default="bin/trabalhador")
    ap.add_argument("--saida", default="entradas/calibracao.csv")
    args = ap.parse_args()

    with open(args.saida, "w", newline="") as f:
        escritor = csv.writer(f, lineterminator="\n")
        escritor.writerow(["tipo", "limite", "alvo_ms", "tempo_mediano_ms", "tempo_min_ms", "tempo_max_ms", "primos"])
        for tipo, alvo in ALVOS_MS.items():
            limite, mediana, minimo, maximo, primos = calibrar(args.trabalhador, alvo)
            baixo, alto = FAIXAS_MS[tipo]
            assert baixo <= mediana <= alto, f"{tipo} fora da faixa: {mediana:.1f} ms"
            escritor.writerow([tipo, int(limite), alvo, f"{mediana:.1f}", f"{minimo:.1f}", f"{maximo:.1f}", primos])
            print(f"{tipo}: limite={int(limite)} mediana={mediana:.1f} ms")


if __name__ == "__main__":
    main()
