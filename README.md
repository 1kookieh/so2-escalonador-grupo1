# Escalonador de processos em espaço de usuário (FCFS, Round Robin e prioridade)

Atividade Final de Sistemas Operacionais II, Ciência da Computação, PUC Goiás, 2026/2. Professor: Roussian de Ramos Alves Gaioso. Grupo 1.

## Objetivo

O projeto compara três políticas de escalonamento (FCFS, Round Robin e prioridade não preemptiva) com um escalonador que roda como programa comum. Ele cria processos filhos, mantém só um deles liberado por vez e congela os demais com `SIGSTOP`, liberando-os com `SIGCONT`. Cada filho conta primos até um limite, o que permite criar tarefas curtas e longas. O término de cada filho é detectado com `pidfd_open()` e `ppoll()`, sem dormir pelo quantum inteiro.

## Tecnologias

C (gcc -O2 -Wall -Wextra), Python 3 e matplotlib para os scripts, Docker (imagem Debian bookworm).

## Como executar

Pré-requisitos: Linux ou WSL2 com Docker, `bash` e `python3`, kernel 5.3 ou superior (`pidfd_open`). Todos os comandos partem da raiz do projeto.

Construir a imagem:

```bash
docker build -t so2-grupo1 .
```

A imagem usada nos testes foi exportada com `docker save so2-grupo1 | gzip > so2-grupo1.tar.gz`. O arquivo tem 333 MB e passa do limite do Git, então está na página de releases do repositório (versão v1.0). Para carregá-la: `docker load -i so2-grupo1.tar.gz`.

Calibrar as cargas dentro de um container com `--cpus=1` (grava `entradas/calibracao.csv`) e gerar as entradas dos cenários A a D, uma única vez:

```bash
docker run --rm --cpus=1 -v "$PWD/entradas:/app/entradas" so2-grupo1 python3 scripts/calibrar.py
bash scripts/gerar_entradas.sh
```

Para gerar um cenário isolado: `python3 geradores/gerar_entrada.py --cenario B --saida entradas/cenario_B.csv`.

Compilar e executar manualmente, dentro do container:

```bash
docker run --rm -it --cpus=1 -v "$PWD/entradas:/app/entradas" -v "$PWD/resultados:/app/resultados" so2-grupo1 bash
make
bin/trabalhador 1000000
bin/escalonador entradas/cenario_B.csv --politica fcfs --saida resultados/teste
bin/escalonador entradas/cenario_B.csv --politica rr --quantum 50 --saida resultados/teste
bin/escalonador entradas/cenario_B.csv --politica prioridade --saida resultados/teste
```

Opções do escalonador: `--saida <dir>` (pasta de `eventos.csv` e `processos.csv`), `--resumo <arquivo>` (acrescenta uma linha ao resumo), `--cenario`, `--repeticao` e `--trabalhador <caminho>`. O código de saída é 0 quando `waitpid(-1, NULL, WNOHANG)` devolve -1 com `errno == ECHILD`, e 3 caso contrário. Nas linhas do `resumo.csv`, `quantum_ms` vale 0 para FCFS e prioridade, e as colunas depois de `espera_max_ms` (`turnaround_medio_ms`, `suspensoes_total` e `tempo_total_ms`) foram acrescentadas pelo grupo.

Testes de validação (resultado em `resultados/validacao_testes.csv`):

```bash
docker run --rm --cpus=1 -v "$PWD/entradas:/app/entradas" -v "$PWD/resultados:/app/resultados" so2-grupo1 python3 tests/executar_testes.py
```

Matriz principal de experimentos (4 cenários, 5 configurações, 5 repetições, `--cpus=1`):

```bash
docker run --rm --cpus=1 -v "$PWD/entradas:/app/entradas" -v "$PWD/resultados:/app/resultados" so2-grupo1 python3 scripts/rodar_experimentos.py
```

Experimento de containerização (cenário C com Round Robin de 50 ms, `--cpus=1` e `--cpus=2`, `docker stats` a cada segundo e `NanoCpus` por `docker inspect`):

```bash
python3 scripts/experimento_container.py
```

Experimento da cota de CPU (cenário D com Round Robin de 10 ms, cinco rodadas com `--cpus=1` e cinco com `--cpus=2`, lendo o `cpu.stat` de cada rodada):

```bash
python3 scripts/experimento_cota.py
```

Exemplo de inanição da prioridade (a tarefa menos prioritária chega primeiro e termina por último):

```bash
docker run --rm --cpus=1 -v "$PWD/tests:/app/tests:ro" -v "$PWD/resultados:/app/resultados" so2-grupo1 bin/escalonador tests/exemplo_inanicao.csv --politica prioridade --saida resultados/exemplo_inanicao/prioridade
```

Verificação de todas as execuções (sobreposição, suspensões, ordem de início, excesso do Round Robin e igualdade dos resultados entre as políticas), Gantt e tabelas consolidadas:

```bash
docker run --rm --cpus=1 -v "$PWD/entradas:/app/entradas" -v "$PWD/resultados:/app/resultados" so2-grupo1 python3 tests/verificar.py --tudo resultados/execucoes --saida resultados/validacao_execucoes.csv
docker run --rm --cpus=1 -v "$PWD/entradas:/app/entradas" -v "$PWD/resultados:/app/resultados" so2-grupo1 python3 scripts/gerar_gantt.py
docker run --rm --cpus=1 -v "$PWD/entradas:/app/entradas" -v "$PWD/resultados:/app/resultados" so2-grupo1 python3 scripts/consolidar.py
```

Execuções que falham são descartadas e registradas em `resultados/falhas_execucao.csv`. Para rodar tudo em sequência (cerca de meia hora): `bash scripts/executar_tudo.sh`.

## Estrutura

- `src/`: `trabalhador.c` (conta primos com as funções do enunciado) e `escalonador.c`.
- `geradores/`: `gerar_entrada.py`.
- `entradas/`: `cenario_A.csv` a `cenario_D.csv` e `calibracao.csv`.
- `tests/`: `executar_testes.py`, `verificar.py`, `gerar_esperado.py`, entradas de exemplo e `esperado_primos.csv`.
- `scripts/`: calibração, experimentos, containerização, Gantt, consolidação, ambiente e `gerar_diagrama.py` (diagrama do relatório).
- `resultados/`: CSVs, eventos de cada execução, `gantt/` e gráficos.
- `Dockerfile`, `Makefile`, `compose.yaml`, `relatorio.pdf`.

## Autores

- Brunno Alexcson de Carvalho
- Caio Almeida Oliveira
- Daniel Junio Barbosa Souza Filho
- Igor Nascimento Balduíno
- Igor Santos Chediack Pimenta Bueno
