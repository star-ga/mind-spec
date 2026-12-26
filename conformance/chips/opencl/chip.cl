/* The two integer tests in OpenCL C 1.2, with int, uint and short only. OP is * for the test and + for the red control. */
#ifndef OP
#define OP *
#endif
#define COLUMNS 512

__kernel void multiply(__global const uint *a, __global const uint *b, __global uint *p) {
    size_t i = get_global_id(0);
    p[i] = a[i] OP b[i];
}

__kernel void add_up(__global const uint *p, __global uint *sum) {
    atomic_add(sum, p[get_global_id(0)]);
}

/* One row of the matrix for each work item: weights of 16 bits, values of 32 bits, the sum modulo 2^32. */
__kernel void matvec(__global const short *weights, __global const int *values, __global uint *sums) {
    size_t row = get_global_id(0);
    uint sum = 0;
    for (uint c = 0; c < COLUMNS; c++) {
        sum += (uint)(int)weights[row * COLUMNS + c] OP (uint)values[c];
    }
    sums[row] = sum;
}
