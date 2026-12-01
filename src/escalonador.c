// Grupo 1 - Escalonamento de Processos
// Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
//         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
// Professor: Roussian de Ramos Alves Gaioso

#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define MAX_TAREFAS 256

enum politica { FCFS, RR, PRIORIDADE };

typedef struct {
    char id[32];
    double chegada_ms;
    uint64_t limite;
    int prioridade;
    int ordem;
    pid_t pid;
    int pidfd;
    int pipe_leitura;
    int iniciada;
    double criado_ms;
    double inicio_ms;
    double fim_ms;
    double ultimo_sigcont_ms;
    double autorizado_ms;
    int suspensoes;
    uint64_t resultado;
} tarefa_t;

static tarefa_t tarefas[MAX_TAREFAS];
static int total_tarefas;
static int fila[MAX_TAREFAS];
static int tamanho_fila;
static int proxima_chegada;
static int ordem_chegada[MAX_TAREFAS];
static int concluidas;
static enum politica politica_atual;
static double quantum_ms;
static struct timespec t0;
static FILE *arq_eventos;
static char caminho_trabalhador[PATH_MAX];

static double agora_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (t.tv_sec - t0.tv_sec) * 1000.0 + (t.tv_nsec - t0.tv_nsec) / 1e6;
}

static void registrar(double instante, const tarefa_t *t, const char *evento) {
    fprintf(arq_eventos, "%.3f,%s,%d,%s\n", instante, t->id, (int)t->pid, evento);
}

static void falha(const char *msg) {
    perror(msg);
    exit(1);
}

static int comparar_chegada(const void *a, const void *b) {
    const tarefa_t *x = &tarefas[*(const int *)a], *y = &tarefas[*(const int *)b];
    if (x->chegada_ms != y->chegada_ms) return x->chegada_ms < y->chegada_ms ? -1 : 1;
    return x->ordem - y->ordem;
}

static void ler_entrada(const char *caminho) {
    FILE *f = fopen(caminho, "r");
    if (!f) falha("entrada");
    char linha[256];
    if (!fgets(linha, sizeof linha, f)) falha("entrada vazia");
    while (fgets(linha, sizeof linha, f)) {
        if (linha[0] == '\n' || linha[0] == '\r') continue;
        if (total_tarefas == MAX_TAREFAS) {
            fprintf(stderr, "tarefas demais\n");
            exit(1);
        }
        tarefa_t *t = &tarefas[total_tarefas];
        double chegada;
        unsigned long long limite;
        if (sscanf(linha, "%31[^,],%lf,%llu,%d", t->id, &chegada, &limite, &t->prioridade) != 4) {
            fprintf(stderr, "linha invalida: %s", linha);
            exit(1);
        }
        t->chegada_ms = chegada;
        t->limite = limite;
        t->ordem = total_tarefas;
        ordem_chegada[total_tarefas] = total_tarefas;
        total_tarefas++;
    }
    fclose(f);
    qsort(ordem_chegada, total_tarefas, sizeof(int), comparar_chegada);
}

static void admitir(int idx) {
    tarefa_t *t = &tarefas[idx];
    int fd[2];
    if (pipe2(fd, O_CLOEXEC) < 0) falha("pipe2");
    fflush(NULL);
    pid_t pid = fork();
    if (pid < 0) falha("fork");
    if (pid == 0) {
        dup2(fd[1], STDOUT_FILENO);
        close(fd[0]);
        close(fd[1]);
        raise(SIGSTOP);
        char limite[32];
        snprintf(limite, sizeof limite, "%" PRIu64, t->limite);
        execl(caminho_trabalhador, "trabalhador", limite, (char *)NULL);
        _exit(127);
    }
    close(fd[1]);
    t->pid = pid;
    t->pipe_leitura = fd[0];
    t->pidfd = (int)syscall(SYS_pidfd_open, pid, 0);
    if (t->pidfd < 0) falha("pidfd_open");
    int status;
    if (waitpid(pid, &status, WUNTRACED) < 0 || !WIFSTOPPED(status)) {
        fprintf(stderr, "filho %s nao parou no inicio\n", t->id);
        exit(1);
    }
    t->criado_ms = agora_ms();
    registrar(t->criado_ms, t, "criado");
    fila[tamanho_fila++] = idx;
}

static void admitir_chegadas(void) {
    double t = agora_ms();
    while (proxima_chegada < total_tarefas && tarefas[ordem_chegada[proxima_chegada]].chegada_ms <= t)
        admitir(ordem_chegada[proxima_chegada++]);
}

static int antes(const tarefa_t *a, const tarefa_t *b, int usa_prioridade) {
    if (usa_prioridade && a->prioridade != b->prioridade) return a->prioridade < b->prioridade;
    if (a->chegada_ms != b->chegada_ms) return a->chegada_ms < b->chegada_ms;
    return a->ordem < b->ordem;
}

static int retirar_da_fila(void) {
    int melhor = 0;
    if (politica_atual != RR)
        for (int i = 1; i < tamanho_fila; i++)
            if (antes(&tarefas[fila[i]], &tarefas[fila[melhor]], politica_atual == PRIORIDADE)) melhor = i;
    int idx = fila[melhor];
    memmove(&fila[melhor], &fila[melhor + 1], (tamanho_fila - melhor - 1) * sizeof(int));
    tamanho_fila--;
    return idx;
}

static void liberar(tarefa_t *t) {
    t->ultimo_sigcont_ms = agora_ms();
    if (kill(t->pid, SIGCONT) < 0) falha("SIGCONT");
    if (!t->iniciada) {
        t->iniciada = 1;
        t->inicio_ms = t->ultimo_sigcont_ms;
        registrar(t->ultimo_sigcont_ms, t, "iniciou");
    } else {
        registrar(t->ultimo_sigcont_ms, t, "retomado");
    }
}

static void ler_resultado(tarefa_t *t) {
    char buf[64];
    size_t n = 0;
    ssize_t r;
    while ((r = read(t->pipe_leitura, buf + n, sizeof buf - 1 - n)) > 0) n += r;
    buf[n] = '\0';
    t->resultado = strtoull(buf, NULL, 10);
    close(t->pipe_leitura);
}

static void recolher(tarefa_t *t, double instante) {
    int status;
    if (waitpid(t->pid, &status, 0) < 0) falha("waitpid");
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        fprintf(stderr, "trabalhador %s terminou com erro\n", t->id);
        exit(1);
    }
    t->fim_ms = instante;
    t->autorizado_ms += instante - t->ultimo_sigcont_ms;
    ler_resultado(t);
    close(t->pidfd);
    registrar(instante, t, "finalizado");
    concluidas++;
}

/* Devolve 1 se o filho terminou antes de o SIGSTOP fazer efeito. */
static int suspender(tarefa_t *t) {
    if (kill(t->pid, SIGSTOP) < 0) falha("SIGSTOP");
    int status;
    if (waitpid(t->pid, &status, WUNTRACED) < 0) falha("waitpid");
    double instante = agora_ms();
    if (WIFSTOPPED(status)) {
        t->autorizado_ms += instante - t->ultimo_sigcont_ms;
        t->suspensoes++;
        registrar(instante, t, "suspenso");
        return 0;
    }
    t->fim_ms = instante;
    t->autorizado_ms += instante - t->ultimo_sigcont_ms;
    ler_resultado(t);
    close(t->pidfd);
    registrar(instante, t, "finalizado");
    concluidas++;
    return 1;
}

static struct timespec em_timespec(double ms) {
    if (ms < 0) ms = 0;
    struct timespec ts;
    ts.tv_sec = (time_t)(ms / 1000.0);
    ts.tv_nsec = (long)((ms - ts.tv_sec * 1000.0) * 1e6);
    return ts;
}

static void esperar_ate(double instante_ms) {
    double falta = instante_ms - agora_ms();
    if (falta <= 0) return;
    struct timespec ts = em_timespec(falta);
    nanosleep(&ts, NULL);
}

static void executar(void) {
    int atual = -1;
    double limite_quantum = 0;
    while (concluidas < total_tarefas) {
        admitir_chegadas();
        if (atual < 0) {
            if (tamanho_fila == 0) {
                esperar_ate(tarefas[ordem_chegada[proxima_chegada]].chegada_ms);
                continue;
            }
            atual = retirar_da_fila();
            liberar(&tarefas[atual]);
            limite_quantum = tarefas[atual].ultimo_sigcont_ms + quantum_ms;
        }
        tarefa_t *t = &tarefas[atual];
        double espera = -1;
        if (proxima_chegada < total_tarefas)
            espera = tarefas[ordem_chegada[proxima_chegada]].chegada_ms - agora_ms();
        if (politica_atual == RR) {
            double ate_quantum = limite_quantum - agora_ms();
            if (espera < 0 || ate_quantum < espera) espera = ate_quantum;
        }
        struct pollfd pfd = {.fd = t->pidfd, .events = POLLIN};
        struct timespec ts;
        int r;
        if (espera < 0 && !(proxima_chegada < total_tarefas) && politica_atual != RR) {
            r = ppoll(&pfd, 1, NULL, NULL);
        } else {
            ts = em_timespec(espera);
            r = ppoll(&pfd, 1, &ts, NULL);
        }
        if (r > 0) {
            recolher(t, agora_ms());
            atual = -1;
            continue;
        }
        if (r < 0 && errno != EINTR) falha("ppoll");
        admitir_chegadas();
        if (politica_atual == RR && agora_ms() >= limite_quantum) {
            if (tamanho_fila == 0) {
                while (limite_quantum <= agora_ms()) limite_quantum += quantum_ms;
            } else {
                int terminou = suspender(t);
                if (!terminou) fila[tamanho_fila++] = atual;
                atual = -1;
            }
        }
    }
}

static void criar_diretorio(const char *dir) {
    char tmp[PATH_MAX];
    snprintf(tmp, sizeof tmp, "%s", dir);
    for (char *p = tmp + 1; *p; p++) {
        if (*p == '/') {
            *p = '\0';
            mkdir(tmp, 0755);
            *p = '/';
        }
    }
    mkdir(tmp, 0755);
}

static int comparar_ordem(const void *a, const void *b) {
    return ((const tarefa_t *)a)->ordem - ((const tarefa_t *)b)->ordem;
}

static void gravar_processos(const char *dir) {
    char caminho[PATH_MAX];
    snprintf(caminho, sizeof caminho, "%s/processos.csv", dir);
    FILE *f = fopen(caminho, "w");
    if (!f) falha("processos.csv");
    fprintf(f, "id,pid,chegada_ms,inicio_ms,fim_ms,espera_ms,resposta_ms,turnaround_ms,suspensoes,resultado\n");
    for (int i = 0; i < total_tarefas; i++) {
        tarefa_t *t = &tarefas[i];
        double turnaround = t->fim_ms - t->chegada_ms;
        fprintf(f, "%s,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%" PRIu64 "\n", t->id, (int)t->pid,
                t->chegada_ms, t->inicio_ms, t->fim_ms, turnaround - t->autorizado_ms,
                t->inicio_ms - t->chegada_ms, turnaround, t->suspensoes, t->resultado);
    }
    fclose(f);
}

static void gravar_resumo(const char *arquivo, const char *cenario, const char *nome_politica, int repeticao) {
    double soma_espera = 0, soma_resposta = 0, soma_turnaround = 0, max_espera = 0, fim_total = 0;
    int suspensoes = 0;
    for (int i = 0; i < total_tarefas; i++) {
        tarefa_t *t = &tarefas[i];
        double turnaround = t->fim_ms - t->chegada_ms;
        double espera = turnaround - t->autorizado_ms;
        soma_espera += espera;
        soma_resposta += t->inicio_ms - t->chegada_ms;
        soma_turnaround += turnaround;
        if (espera > max_espera) max_espera = espera;
        if (t->fim_ms > fim_total) fim_total = t->fim_ms;
        suspensoes += t->suspensoes;
    }
    int novo = access(arquivo, F_OK) != 0;
    FILE *f = fopen(arquivo, "a");
    if (!f) falha("resumo.csv");
    if (novo)
        fprintf(f, "cenario,politica,quantum_ms,repeticao,espera_media_ms,resposta_media_ms,espera_max_ms,"
                   "turnaround_medio_ms,suspensoes_total,tempo_total_ms\n");
    fprintf(f, "%s,%s,%.0f,%d,%.3f,%.3f,%.3f,%.3f,%d,%.3f\n", cenario, nome_politica,
            politica_atual == RR ? quantum_ms : 0.0, repeticao, soma_espera / total_tarefas,
            soma_resposta / total_tarefas, max_espera, soma_turnaround / total_tarefas, suspensoes, fim_total);
    fclose(f);
}

static void definir_caminho_trabalhador(const char *informado) {
    if (informado) {
        snprintf(caminho_trabalhador, sizeof caminho_trabalhador, "%s", informado);
        return;
    }
    ssize_t n = readlink("/proc/self/exe", caminho_trabalhador, sizeof caminho_trabalhador - 20);
    if (n < 0) falha("readlink");
    caminho_trabalhador[n] = '\0';
    char *barra = strrchr(caminho_trabalhador, '/');
    strcpy(barra ? barra + 1 : caminho_trabalhador, "trabalhador");
}

static void uso(void) {
    fprintf(stderr,
            "uso: escalonador <entrada.csv> --politica fcfs|rr|prioridade [--quantum <ms>]\n"
            "       [--saida <dir>] [--resumo <arquivo>] [--cenario <nome>] [--repeticao <n>]\n"
            "       [--trabalhador <caminho>]\n");
    exit(2);
}

int main(int argc, char **argv) {
    if (argc < 2) uso();
    const char *entrada = argv[1], *nome_politica = NULL, *saida = "resultados", *resumo = NULL;
    const char *cenario = "-", *trabalhador = NULL;
    int repeticao = 1;
    quantum_ms = 0;
    for (int i = 2; i < argc; i += 2) {
        if (i + 1 >= argc) uso();
        if (!strcmp(argv[i], "--politica")) nome_politica = argv[i + 1];
        else if (!strcmp(argv[i], "--quantum")) quantum_ms = atof(argv[i + 1]);
        else if (!strcmp(argv[i], "--saida")) saida = argv[i + 1];
        else if (!strcmp(argv[i], "--resumo")) resumo = argv[i + 1];
        else if (!strcmp(argv[i], "--cenario")) cenario = argv[i + 1];
        else if (!strcmp(argv[i], "--repeticao")) repeticao = atoi(argv[i + 1]);
        else if (!strcmp(argv[i], "--trabalhador")) trabalhador = argv[i + 1];
        else uso();
    }
    if (!nome_politica) uso();
    if (!strcmp(nome_politica, "fcfs")) politica_atual = FCFS;
    else if (!strcmp(nome_politica, "rr")) politica_atual = RR;
    else if (!strcmp(nome_politica, "prioridade")) politica_atual = PRIORIDADE;
    else uso();
    if (politica_atual == RR && quantum_ms <= 0) {
        fprintf(stderr, "rr exige --quantum maior que zero\n");
        return 2;
    }

    definir_caminho_trabalhador(trabalhador);
    ler_entrada(entrada);
    criar_diretorio(saida);
    char caminho[PATH_MAX];
    snprintf(caminho, sizeof caminho, "%s/eventos.csv", saida);
    arq_eventos = fopen(caminho, "w");
    if (!arq_eventos) falha("eventos.csv");
    fprintf(arq_eventos, "instante_ms,id,pid,evento\n");

    clock_gettime(CLOCK_MONOTONIC, &t0);
    executar();
    fclose(arq_eventos);

    errno = 0;
    int limpo = waitpid(-1, NULL, WNOHANG) == -1 && errno == ECHILD;
    qsort(tarefas, total_tarefas, sizeof(tarefa_t), comparar_ordem);
    gravar_processos(saida);
    if (resumo) gravar_resumo(resumo, cenario, nome_politica, repeticao);
    fprintf(stderr, "escalonador: %d tarefas, waitpid(-1) -> ECHILD %s\n", total_tarefas, limpo ? "ok" : "FALHOU");
    return limpo ? 0 : 3;
}
