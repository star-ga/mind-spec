/* The two print functions that the program needs, in plain C: one signed number for each line. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
int64_t printI64(int64_t value) { printf("%" PRId64, value); return 0; }
int64_t printNewline(void) { putchar('\n'); return 0; }
