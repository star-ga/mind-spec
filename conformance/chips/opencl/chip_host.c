/* Runs the two integer tests of chip.cl on the first OpenCL GPU of the machine. It calls the OpenCL loader only, nothing of a vendor.
   usage: chip_host chip.cl test|control     Writes dot.txt and matvec.txt, one unsigned word for each line. The name of the device goes to stdout.
   It accepts a GPU only. With no GPU it ends with 4 and writes no result. */
#define CL_TARGET_OPENCL_VERSION 120
#include <CL/cl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { COUNT = 1024, ROWS = 256, COLUMNS = 512 };

static void check(cl_int status, const char *step) {
    if (status != CL_SUCCESS) { fprintf(stderr, "%s failed: %d\n", step, status); exit(3); }
}

static cl_device_id first_gpu(void) {
    cl_platform_id platforms[16];
    cl_uint count = 0;
    if (clGetPlatformIDs(16, platforms, &count) != CL_SUCCESS) return NULL;
    for (cl_uint i = 0; i < count && i < 16; i++) {
        cl_device_id device = NULL;
        if (clGetDeviceIDs(platforms[i], CL_DEVICE_TYPE_GPU, 1, &device, NULL) == CL_SUCCESS && device != NULL) return device;
    }
    return NULL;
}

static void print_info(cl_device_id device, cl_device_info what, const char *label) {
    char text[512] = "";
    if (clGetDeviceInfo(device, what, sizeof text - 1, text, NULL) == CL_SUCCESS) printf("%s: %s\n", label, text);
}

static char *read_file(const char *path) {
    FILE *file = fopen(path, "rb");
    if (file == NULL) { perror(path); exit(2); }
    char *text = calloc(1, 65536);
    if (text == NULL || fread(text, 1, 65535, file) == 0) { fprintf(stderr, "%s: cannot read\n", path); exit(2); }
    fclose(file);
    return text;
}

static cl_mem buffer(cl_context context, cl_mem_flags flags, size_t size, void *data) {
    cl_int status;
    cl_mem memory = clCreateBuffer(context, flags | CL_MEM_COPY_HOST_PTR, size, data, &status);
    check(status, "clCreateBuffer");
    return memory;
}

static void run(cl_command_queue queue, cl_program program, const char *name, cl_uint count, const cl_mem *arguments, size_t size) {
    cl_int status;
    cl_kernel kernel = clCreateKernel(program, name, &status);
    check(status, name);
    for (cl_uint i = 0; i < count; i++) check(clSetKernelArg(kernel, i, sizeof arguments[i], &arguments[i]), "clSetKernelArg");
    check(clEnqueueNDRangeKernel(queue, kernel, 1, NULL, &size, NULL, 0, NULL, NULL), name);
    check(clFinish(queue), "clFinish");
    clReleaseKernel(kernel);
}

static void write_words(const char *path, const uint32_t *words, int count, const uint32_t *last) {
    FILE *file = fopen(path, "w");
    if (file == NULL) { perror(path); exit(5); }
    for (int i = 0; i < count; i++) fprintf(file, "%u\n", words[i]);
    if (last != NULL) fprintf(file, "%u\n", *last);
    if (fclose(file) != 0) { perror(path); exit(5); }
}

int main(int argc, char **argv) {
    if (argc != 3 || (strcmp(argv[2], "test") != 0 && strcmp(argv[2], "control") != 0)) {
        fprintf(stderr, "usage: chip_host chip.cl test|control\n");
        return 2;
    }
    static uint32_t a[COUNT], b[COUNT], products[COUNT], values[COLUMNS], sums[ROWS];
    static int16_t weights[ROWS * COLUMNS];
    uint32_t sum = 0;
    for (uint32_t i = 0; i < COUNT; i++) {
        a[i] = 0x80000000u + i * 0x9E3779B1u;
        b[i] = 0xFFFFFFFFu - i * 0x85EBCA77u;
    }
    for (uint32_t c = 0; c < COLUMNS; c++) values[c] = 0x80000000u + c * 0x9E3779B1u;
    for (uint32_t r = 0; r < ROWS; r++) {
        for (uint32_t c = 0; c < COLUMNS; c++) weights[r * COLUMNS + c] = (int16_t)(uint16_t)(12345u + r * 40503u + c * 30011u);
    }

    cl_device_id device = first_gpu();
    if (device == NULL) { fprintf(stderr, "no OpenCL GPU on this machine\n"); return 4; }
    print_info(device, CL_DEVICE_NAME, "device");
    print_info(device, CL_DEVICE_VENDOR, "vendor");
    print_info(device, CL_DRIVER_VERSION, "driver");
    print_info(device, CL_DEVICE_VERSION, "version");
    cl_int status;
    cl_context context = clCreateContext(NULL, 1, &device, NULL, NULL, &status);
    check(status, "clCreateContext");
    cl_command_queue queue = clCreateCommandQueue(context, device, 0, &status);
    check(status, "clCreateCommandQueue");
    char *source = read_file(argv[1]);
    const char *sources[1] = {source};
    cl_program program = clCreateProgramWithSource(context, 1, sources, NULL, &status);
    check(status, "clCreateProgramWithSource");
    status = clBuildProgram(program, 1, &device, strcmp(argv[2], "control") == 0 ? "-cl-std=CL1.2 -DOP=+" : "-cl-std=CL1.2 -DOP=*", NULL, NULL);
    if (status != CL_SUCCESS) {
        static char log[16384];
        clGetProgramBuildInfo(program, device, CL_PROGRAM_BUILD_LOG, sizeof log - 1, log, NULL);
        fprintf(stderr, "clBuildProgram failed: %d\n%s\n", status, log);
        return 3;
    }

    cl_mem p = buffer(context, CL_MEM_READ_WRITE, sizeof products, products), s = buffer(context, CL_MEM_READ_WRITE, sizeof sum, &sum);
    cl_mem dot[3] = {buffer(context, CL_MEM_READ_ONLY, sizeof a, a), buffer(context, CL_MEM_READ_ONLY, sizeof b, b), p}, total[2] = {p, s};
    run(queue, program, "multiply", 3, dot, COUNT);
    run(queue, program, "add_up", 2, total, COUNT);
    cl_mem out = buffer(context, CL_MEM_READ_WRITE, sizeof sums, sums);
    cl_mem matrix[3] = {buffer(context, CL_MEM_READ_ONLY, sizeof weights, weights), buffer(context, CL_MEM_READ_ONLY, sizeof values, values), out};
    run(queue, program, "matvec", 3, matrix, ROWS);
    check(clEnqueueReadBuffer(queue, p, CL_TRUE, 0, sizeof products, products, 0, NULL, NULL), "read products");
    check(clEnqueueReadBuffer(queue, s, CL_TRUE, 0, sizeof sum, &sum, 0, NULL, NULL), "read sum");
    check(clEnqueueReadBuffer(queue, out, CL_TRUE, 0, sizeof sums, sums, 0, NULL, NULL), "read sums");
    write_words("dot.txt", products, COUNT, &sum);
    write_words("matvec.txt", sums, ROWS, NULL);
    free(source);
    return 0;
}
