CC = gcc
CFLAGS = -O2 -Wall -Wextra

all: bin/trabalhador bin/escalonador

bin/%: src/%.c
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ $<

.PHONY: all
