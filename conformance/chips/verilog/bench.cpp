// Runs the module in Verilator and writes the 1,024 products and the sum, one unsigned word for each line.
#include <cstdio>
#include "Vdot.h"
#include "verilated.h"

int main(int argc, char** argv) {
    VerilatedContext context;
    context.commandArgs(argc, argv);
    Vdot dot{&context};
    auto tick = [&] { dot.clock = 0; dot.eval(); dot.clock = 1; dot.eval(); };
    dot.reset = 1;
    tick();
    dot.reset = 0;
    unsigned count = 0;
    for (int clock = 0; clock < 5000 && !dot.done; clock++) {
        tick();
        if (dot.valid) {
            if (dot.index != count) return 3;
            std::printf("%u\n", dot.product);
            count++;
        }
    }
    if (!dot.done || count != 1024) return 4;
    std::printf("%u\n", dot.sum);
    return 0;
}
