#!/bin/bash
# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso
set -e
cd "$(dirname "$0")/.."
RAIZ="$(pwd)"
mkdir -p resultados

no_container() {
    docker run --rm --cpus=1 -v "$RAIZ/entradas:/app/entradas" -v "$RAIZ/resultados:/app/resultados" so2-grupo1 "$@"
}

docker build -t so2-grupo1 .
bash scripts/coletar_ambiente.sh
no_container python3 tests/executar_testes.py
no_container python3 scripts/rodar_experimentos.py
python3 scripts/experimento_container.py
no_container python3 tests/verificar.py --tudo resultados/execucoes --saida resultados/validacao_execucoes.csv
no_container python3 scripts/gerar_gantt.py
no_container python3 scripts/consolidar.py
