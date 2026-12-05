# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import os
import subprocess
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "tests"))
import verificar  # noqa: E402

IMAGEM = "so2-grupo1"
LIMITES_CPU = (1, 2)
TENTATIVAS_MAXIMAS = 3


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True)


def rodar_rodada(cpus, repeticao, escritor_stats, escritor_nano):
    nome = f"g1_cpus{cpus}_rep{repeticao}"
    destino = f"resultados/container/cpus{cpus}/rep{repeticao}"
    os.makedirs(os.path.join(RAIZ, destino), exist_ok=True)
    docker("rm", "-f", nome)
    iniciar = docker(
        "run", "-d", "--name", nome, f"--cpus={cpus}",
        "-v", f"{RAIZ}/entradas:/app/entradas:ro", "-v", f"{RAIZ}/resultados:/app/resultados", IMAGEM,
        "bash", "-c",
        f"bin/escalonador entradas/cenario_C.csv --politica rr --quantum 50 --saida {destino} "
        f"--resumo {destino}/resumo.csv --cenario C --repeticao {repeticao}; "
        f"codigo=$?; cp /sys/fs/cgroup/cpu.stat {destino}/cpu_stat.txt; exit $codigo",
    )
    if iniciar.returncode != 0:
        return False, iniciar.stderr.strip()

    nano = docker("inspect", "-f", "{{.HostConfig.NanoCpus}}", nome).stdout.strip()
    escritor_nano.writerow([cpus, repeticao, nano])

    inicio = time.monotonic()
    coletas = []
    proxima = inicio
    while docker("inspect", "-f", "{{.State.Running}}", nome).stdout.strip() == "true":
        processo = subprocess.Popen(["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}};{{.MemUsage}};{{.PIDs}}", nome],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        coletas.append((time.monotonic() - inicio, processo))
        proxima += 1
        time.sleep(max(0, proxima - time.monotonic()))

    amostra = 0
    for instante, processo in coletas:
        saida = processo.communicate()[0].strip()
        if processo.returncode == 0 and saida:
            cpu, memoria, pids = saida.split(";")
            amostra += 1
            escritor_stats.writerow([cpus, repeticao, amostra, f"{instante:.2f}", cpu.rstrip("%"), memoria.split("/")[0].strip(), pids])

    codigo = docker("inspect", "-f", "{{.State.ExitCode}}", nome).stdout.strip()
    registro = docker("logs", nome)
    docker("rm", "-f", nome)
    if codigo != "0":
        return False, f"codigo de saida {codigo}: {(registro.stderr or registro.stdout).strip()}"
    entrada = os.path.join(RAIZ, "entradas", "cenario_C.csv")
    problemas = [f"{n} {d}" for n, ok, d in verificar.verificar_execucao(
        os.path.join(RAIZ, destino), entrada, "rr", 50, verificar.ler_esperado()) if not ok]
    return not problemas, "; ".join(problemas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeticoes", type=int, default=5)
    args = ap.parse_args()

    base = os.path.join(RAIZ, "resultados", "container")
    os.makedirs(base, exist_ok=True)
    arq_falhas = os.path.join(RAIZ, "resultados", "falhas_execucao.csv")
    if not os.path.exists(arq_falhas):
        with open(arq_falhas, "w") as f:
            f.write("cenario,politica,quantum_ms,repeticao,tentativa,motivo\n")

    with open(os.path.join(base, "docker_stats.csv"), "w", newline="") as fs, \
            open(os.path.join(base, "nanocpus.csv"), "w", newline="") as fn:
        stats = csv.writer(fs, lineterminator="\n")
        stats.writerow(["cpus", "repeticao", "amostra", "instante_s", "cpu_perc", "memoria", "pids"])
        nano = csv.writer(fn, lineterminator="\n")
        nano.writerow(["cpus", "repeticao", "nano_cpus"])
        for repeticao in range(1, args.repeticoes + 1):
            for cpus in LIMITES_CPU:
                for tentativa in range(1, TENTATIVAS_MAXIMAS + 1):
                    ok, motivo = rodar_rodada(cpus, repeticao, stats, nano)
                    fs.flush()
                    fn.flush()
                    if ok:
                        print(f"cpus={cpus} rep{repeticao} concluida", flush=True)
                        break
                    with open(arq_falhas, "a", newline="") as f:
                        csv.writer(f, lineterminator="\n").writerow(["C", "rr", 50, repeticao, tentativa, f"cpus={cpus}: {motivo}"])
                else:
                    sys.exit(f"cpus={cpus} rep{repeticao} falhou {TENTATIVAS_MAXIMAS} vezes")


if __name__ == "__main__":
    main()
