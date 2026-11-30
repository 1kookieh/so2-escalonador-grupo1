#!/bin/bash
# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso
set -e
cd "$(dirname "$0")/.."

for c in A B C D; do
    python3 geradores/gerar_entrada.py --cenario "$c" --saida "entradas/cenario_$c.csv"
done
python3 tests/gerar_esperado.py
