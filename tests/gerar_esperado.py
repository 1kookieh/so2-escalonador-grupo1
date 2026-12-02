# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import csv
import glob
import os

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def limites_das_entradas():
    limites = set()
    for caminho in glob.glob(os.path.join(RAIZ, "entradas", "cenario_*.csv")) + glob.glob(
        os.path.join(RAIZ, "tests", "exemplo_*.csv")
    ):
        with open(caminho, newline="") as f:
            for linha in csv.DictReader(f):
                limites.add(int(linha["limite"]))
    limites.update({1_000_000, 2_000_000})
    return sorted(limites)


def contar_com_crivo(limite):
    crivo = bytearray([1]) * (limite + 1)
    crivo[0:2] = b"\x00\x00"
    for i in range(2, int(limite**0.5) + 1):
        if crivo[i]:
            crivo[i * i :: i] = bytes(len(range(i * i, limite + 1, i)))
    return sum(crivo)


def main():
    # O crivo serve só para conferir o resultado do trabalhador; o trabalhador usa a divisão por tentativa.
    destino = os.path.join(RAIZ, "tests", "esperado_primos.csv")
    with open(destino, "w", newline="") as f:
        escritor = csv.writer(f, lineterminator="\n")
        escritor.writerow(["limite", "primos"])
        for limite in limites_das_entradas():
            escritor.writerow([limite, contar_com_crivo(limite)])
    assert contar_com_crivo(1_000_000) == 78498
    assert contar_com_crivo(2_000_000) == 148933


if __name__ == "__main__":
    main()
