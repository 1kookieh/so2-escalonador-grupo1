# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import os
import statistics
import subprocess
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "tests"))
import verificar  # noqa: E402

IMAGEM = "so2-grupo1"
QUANTUM_MS = 10
LIMITES_CPU = (1, 2)


def excessos_da_rodada(pasta):
    eventos = verificar.ler_csv(os.path.join(pasta, "eventos.csv"))
    processos = {p["id"]: p for p in verificar.ler_csv(os.path.join(pasta, "processos.csv"))}
    chegadas = {i: float(p["chegada_ms"]) for i, p in processos.items()}
    finais = {e["id"]: float(e["instante_ms"]) for e in eventos if e["evento"] == "finalizado"}
    return [fim - inicio - verificar.fatias_autorizadas(inicio, id_, chegadas, finais, QUANTUM_MS) * QUANTUM_MS
            for inicio, fim, id_, nome in verificar.intervalos_de_execucao(eventos) if nome == "suspenso"]


def leitura_cpu_stat(caminho):
    with open(caminho) as f:
        return {k: int(v) for k, v in (l.split() for l in f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeticoes", type=int, default=5)
    ap.add_argument("--cenario", default="D")
    args = ap.parse_args()

    base = os.path.join(RAIZ, "resultados", "cota")
    os.makedirs(base, exist_ok=True)
    linhas = []
    for repeticao in range(1, args.repeticoes + 1):
        for cpus in LIMITES_CPU:
            destino = f"resultados/cota/cpus{cpus}/rep{repeticao}"
            os.makedirs(os.path.join(RAIZ, destino), exist_ok=True)
            comando = (f"bin/escalonador entradas/cenario_{args.cenario}.csv --politica rr --quantum {QUANTUM_MS} "
                       f"--saida {destino} --resumo {destino}/resumo.csv --cenario {args.cenario} "
                       f"--repeticao {repeticao}; codigo=$?; cp /sys/fs/cgroup/cpu.stat {destino}/cpu_stat.txt; exit $codigo")
            nome = f"g1_cota_cpus{cpus}_rep{repeticao}"
            subprocess.run(["docker", "rm", "-f", nome], capture_output=True)
            r = subprocess.run(["docker", "run", "--rm", "--name", nome, f"--cpus={cpus}",
                                "-v", f"{RAIZ}/entradas:/app/entradas:ro", "-v", f"{RAIZ}/resultados:/app/resultados",
                                IMAGEM, "bash", "-c", comando], capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit(f"cpus={cpus} rep{repeticao} falhou: {r.stderr.strip()}")
            exc = excessos_da_rodada(os.path.join(RAIZ, destino))
            cfs = leitura_cpu_stat(os.path.join(RAIZ, destino, "cpu_stat.txt"))
            linhas.append([cpus, repeticao, len(exc), f"{statistics.median(exc):.3f}", f"{max(exc):.3f}",
                           sum(e > 5 for e in exc), cfs["nr_periods"], cfs["nr_throttled"],
                           f"{cfs['throttled_usec'] / 1000:.1f}"])
            print(linhas[-1], flush=True)
    with open(os.path.join(base, "resumo_cota.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cpus", "repeticao", "suspensoes", "excesso_mediano_ms", "excesso_max_ms", "suspensoes_acima_5ms",
                    "periodos_cfs", "periodos_limitados", "tempo_limitado_ms"])
        w.writerows(linhas)


if __name__ == "__main__":
    main()
