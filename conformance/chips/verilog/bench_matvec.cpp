// Runs the matrix module in Verilator and writes the 256 row sums, one unsigned word for each line.
#include <cstdio>
#include "Vmatvec.h"
#include "verilated.h"

int main(int argc, char** argv) {
    VerilatedContext context;
    context.commandArgs(argc, argv);
    Vmatvec unit{&context};
    auto tick = [&] { unit.clock = 0; unit.eval(); unit.clock = 1; unit.eval(); };
    unit.reset = 1;
    tick();
    unit.reset = 0;
    unsigned count = 0;
    for (int clock = 0; clock < 200000 && !unit.done; clock++) {
        tick();
        if (unit.valid) {
            if (unit.row != count) return 3;
            std::printf("%u\n", unit.sum);
            count++;
        }
    }
    return unit.done && count == 256 ? 0 : 4;
}
