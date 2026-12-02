# Grupo 1 - Escalonamento de Processos
# Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
#         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
# Professor: Roussian de Ramos Alves Gaioso

import csv
import os
import subprocess
import sys
import tempfile

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "tests"))
import verificar  # noqa: E402

TRABALHADOR = os.path.join(RAIZ, "bin", "trabalhador")
ESCALONADOR = os.path.join(RAIZ, "bin", "escalonador")
EXEMPLO = os.path.join(RAIZ, "tests", "exemplo_enunciado.csv")
INANICAO = os.path.join(RAIZ, "tests", "exemplo_inanicao.csv")
esperado = verificar.ler_esperado()
tabela = []


def anotar(nome, esperado_txt, obtido_txt, ok):
    tabela.append([nome, esperado_txt, obtido_txt, "passou" if ok else "FALHOU"])


def rodar(*comando):
    return subprocess.run(comando, capture_output=True, text=True)


def escalonar(entrada, politica, quantum=None):
    pasta = tempfile.mkdtemp(prefix="g1_")
    comando = [ESCALONADOR, entrada, "--politica", politica, "--saida", pasta]
    if quantum:
        comando += ["--quantum", str(quantum)]
    return rodar(*comando), pasta


def testar_trabalhador():
    for limite, primos in ((1_000_000, 78498), (2_000_000, 148933)):
        p = rodar(TRABALHADOR, str(limite))
        anotar(f"trabalhador {limite}", str(primos), p.stdout.strip(), p.stdout.strip() == str(primos))
    p = rodar(TRABALHADOR)
    anotar("trabalhador sem argumento", "codigo 2", f"codigo {p.returncode}", p.returncode == 2)
    p = rodar(TRABALHADOR, "abc")
    anotar("trabalhador com limite invalido", "codigo 2", f"codigo {p.returncode}", p.returncode == 2)


def testar_argumentos():
    p = rodar(ESCALONADOR)
    anotar("escalonador sem argumentos", "codigo 2", f"codigo {p.returncode}", p.returncode == 2)
    p = rodar(ESCALONADOR, EXEMPLO, "--politica", "rr")
    anotar("rr sem quantum", "codigo 2", f"codigo {p.returncode}", p.returncode == 2)
    p = rodar(ESCALONADOR, EXEMPLO, "--politica", "sjf")
    anotar("politica desconhecida", "codigo 2", f"codigo {p.returncode}", p.returncode == 2)


def testar_politicas():
    for politica, quantum in (("fcfs", None), ("prioridade", None), ("rr", 50), ("rr", 10)):
        proc, pasta = escalonar(EXEMPLO, politica, quantum)
        nome = f"exemplo do enunciado, {politica}" + (f" q={quantum}" if quantum else "")
        anotar(nome + ": codigo de saida e ECHILD", "codigo 0, ECHILD ok",
               f"codigo {proc.returncode}", proc.returncode == 0 and "ECHILD ok" in proc.stderr)
        for teste, ok, detalhe in verificar.verificar_execucao(pasta, EXEMPLO, politica, quantum or 0, esperado):
            anotar(f"{nome}: {teste}", "ok", detalhe or "ok", ok)


def testar_rr_quantum_grande():
    proc, pasta = escalonar(EXEMPLO, "rr", 100000)
    suspensoes = sum(e["evento"] == "suspenso" for e in verificar.ler_csv(os.path.join(pasta, "eventos.csv")))
    anotar("rr com quantum maior que qualquer tarefa", "0 suspensoes", f"{suspensoes} suspensoes",
           proc.returncode == 0 and suspensoes == 0)


def testar_ordem_fcfs():
    proc, pasta = escalonar(EXEMPLO, "fcfs")
    ordem = [e["id"] for e in verificar.ler_csv(os.path.join(pasta, "eventos.csv")) if e["evento"] == "iniciou"]
    anotar("fcfs inicia por ordem de chegada", "P1,P2,P3,P4,P5", ",".join(ordem), ordem == ["P1", "P2", "P3", "P4", "P5"])
    proc, pasta = escalonar(EXEMPLO, "prioridade")
    ordem = [e["id"] for e in verificar.ler_csv(os.path.join(pasta, "eventos.csv")) if e["evento"] == "iniciou"]
    anotar("prioridade no exemplo do enunciado", "P2,P1,P4,P5,P3", ",".join(ordem), ordem == ["P2", "P1", "P4", "P5", "P3"])


def testar_inanicao():
    proc, pasta = escalonar(INANICAO, "prioridade")
    finais = [e["id"] for e in verificar.ler_csv(os.path.join(pasta, "eventos.csv")) if e["evento"] == "finalizado"]
    anotar("prioridade: P1 (menos prioritaria, chegou primeiro) termina por ultimo", "P1 ultimo",
           f"ultimo = {finais[-1]}", proc.returncode == 0 and finais[-1] == "P1")


def main():
    testar_trabalhador()
    testar_argumentos()
    testar_politicas()
    testar_rr_quantum_grande()
    testar_ordem_fcfs()
    testar_inanicao()

    destino = os.path.join(RAIZ, "resultados", "validacao_testes.csv")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["teste", "esperado", "obtido", "resultado"])
        w.writerows(tabela)
    falhas = [t for t in tabela if t[3] != "passou"]
    for t in tabela:
        print(f"[{t[3]}] {t[0]} (esperado: {t[1]}; obtido: {t[2]})")
    print(f"{len(tabela)} testes, {len(falhas)} falhas")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
