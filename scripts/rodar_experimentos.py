# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import argparse
import csv
import os
import subprocess
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "tests"))
import verificar  # noqa: E402

CONFIGURACOES = [("fcfs", 0), ("rr", 10), ("rr", 50), ("rr", 200), ("prioridade", 0)]
TENTATIVAS_MAXIMAS = 3


def nome_config(politica, quantum):
    return f"rr_q{quantum}" if politica == "rr" else politica


def executar(cenario, politica, quantum, repeticao, saida, esperado):
    entrada = os.path.join(RAIZ, "entradas", f"cenario_{cenario}.csv")
    pasta = os.path.join(saida, "execucoes", cenario, nome_config(politica, quantum), f"rep{repeticao}")
    os.makedirs(pasta, exist_ok=True)
    resumo_parcial = os.path.join(pasta, "resumo.csv")
    if os.path.exists(resumo_parcial):
        os.remove(resumo_parcial)
    comando = [os.path.join(RAIZ, "bin", "escalonador"), entrada, "--politica", politica,
               "--saida", pasta, "--resumo", resumo_parcial, "--cenario", cenario, "--repeticao", str(repeticao)]
    if politica == "rr":
        comando += ["--quantum", str(quantum)]
    proc = subprocess.run(comando, capture_output=True, text=True)
    with open(os.path.join(pasta, "escalonador.log"), "w") as f:
        f.write(proc.stderr)
    if proc.returncode != 0:
        return None, f"escalonador terminou com codigo {proc.returncode}: {proc.stderr.strip()}"
    problemas = [f"{n} {d}" for n, ok, d in verificar.verificar_execucao(pasta, entrada, politica, quantum, esperado) if not ok]
    if problemas:
        return None, "; ".join(problemas)
    with open(resumo_parcial) as f:
        return f.read().splitlines(), ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cenarios", nargs="+", default=["A", "B", "C", "D"])
    ap.add_argument("--repeticoes", type=int, default=5)
    ap.add_argument("--saida", default=os.path.join(RAIZ, "resultados"))
    args = ap.parse_args()

    os.makedirs(args.saida, exist_ok=True)
    esperado = verificar.ler_esperado()
    arq_resumo = os.path.join(args.saida, "resumo.csv")
    arq_falhas = os.path.join(args.saida, "falhas_execucao.csv")
    if not os.path.exists(arq_falhas):
        with open(arq_falhas, "w") as f:
            f.write("cenario,politica,quantum_ms,repeticao,tentativa,motivo\n")

    for repeticao in range(1, args.repeticoes + 1):
        for cenario in args.cenarios:
            for politica, quantum in CONFIGURACOES:
                for tentativa in range(1, TENTATIVAS_MAXIMAS + 1):
                    linhas, motivo = executar(cenario, politica, quantum, repeticao, args.saida, esperado)
                    if linhas:
                        novo = not os.path.exists(arq_resumo)
                        with open(arq_resumo, "a") as f:
                            f.write("\n".join(linhas if novo else linhas[1:]) + "\n")
                        print(f"{cenario} {nome_config(politica, quantum)} rep{repeticao}: {linhas[1]}", flush=True)
                        break
                    with open(arq_falhas, "a", newline="") as f:
                        csv.writer(f, lineterminator="\n").writerow(
                            [cenario, politica, quantum, repeticao, tentativa, motivo])
                    print(f"falha em {cenario} {politica} rep{repeticao}: {motivo}", file=sys.stderr, flush=True)
                else:
                    sys.exit(f"{cenario} {politica} rep{repeticao} falhou {TENTATIVAS_MAXIMAS} vezes")


if __name__ == "__main__":
    main()
