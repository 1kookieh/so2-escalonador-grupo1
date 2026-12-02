#!/bin/bash
# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso
cd "$(dirname "$0")/.."
mkdir -p resultados
{
    echo "== processador =="
    lscpu | grep -E "Model name|^CPU\(s\)|Thread|Core|Socket|MHz"
    echo "== memoria =="
    free -m | head -2
    echo "== sistema =="
    uname -srm
    grep PRETTY_NAME /etc/os-release
    echo "== docker =="
    docker --version
    docker version --format 'servidor {{.Server.Version}}' 2>/dev/null
    docker info --format 'cgroup {{.CgroupVersion}} driver {{.CgroupDriver}} runtime {{.DefaultRuntime}}' 2>/dev/null
    echo "== gcc na imagem =="
    docker run --rm so2-grupo1 gcc --version 2>/dev/null | head -1
    docker run --rm so2-grupo1 cat /etc/os-release 2>/dev/null | grep PRETTY_NAME
} > resultados/ambiente.txt 2>&1
cat resultados/ambiente.txt
