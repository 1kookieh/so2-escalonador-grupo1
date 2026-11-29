// Grupo 1 - Escalonamento de Processos
// Alunos: Brunno Alexcson de Carvalho, Caio Almeida Oliveira, Daniel Junio Barbosa Souza Filho,
//         Igor Nascimento Balduíno e Igor Santos Chediack Pimenta Bueno
// Professor: Roussian de Ramos Alves Gaioso

#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int eh_primo(uint64_t n) {
    if (n < 2) return 0;
    if (n % 2 == 0) return n == 2;
    for (uint64_t d = 3; d * d <= n; d += 2)
        if (n % d == 0) return 0;
    return 1;
}

/* Quantidade de primos entre 2 e limite */
uint64_t contar_primos(uint64_t limite) {
    uint64_t total = 0;
    for (uint64_t n = 2; n <= limite; n++)
        total += eh_primo(n);
    return total;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "uso: %s <limite>\n", argv[0]);
        return 2;
    }
    char *fim;
    uint64_t limite = strtoull(argv[1], &fim, 10);
    if (*fim != '\0') {
        fprintf(stderr, "limite invalido: %s\n", argv[1]);
        return 2;
    }
    printf("%" PRIu64 "\n", contar_primos(limite));
    return 0;
}
