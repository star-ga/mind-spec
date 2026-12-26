// Matrix of 256 by 512 weights of 16 bits times a vector of 512 Int32 values on one Tensix core, sums modulo 2^32.
// The weights go to the chip as Int32. Writes the 256 row sums to result.txt, one unsigned word per line.
// usage: matvec KERNEL_FOLDER [control]
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <tt-metalium/data_formats/tile_constants.hpp>
#include <tt-metalium/execution/distributed.hpp>
#include <tt-metalium/mesh/legacy/device.hpp>
#include <tt-metalium/workload/legacy/host_api.hpp>

using namespace tt;
using namespace tt::tt_metal;

int main(int argc, char** argv) {
    if (argc < 2) {
        std::fprintf(stderr, "usage: matvec KERNEL_FOLDER [control]\n");
        return 2;
    }
    const std::string kernels = argv[1];
    constexpr uint32_t rows = 256, columns = 512, count = rows * columns, tile_bytes = 4096, tiles = count / 1024, sum_bytes = rows * 4;
    std::vector<uint32_t> a(count), b(count);
    for (uint32_t r = 0; r < rows; r++) {
        for (uint32_t c = 0; c < columns; c++) {
            a[r * columns + c] = static_cast<uint32_t>(static_cast<int32_t>(static_cast<int16_t>(12345u + r * 40503u + c * 30011u)));
            b[r * columns + c] = 0x80000000u + c * 0x9E3779B1u;
        }
    }

    auto device = distributed::MeshDevice::create_unit_mesh(0);
    auto& queue = device->mesh_command_queue();
    Program program = CreateProgram(*device);
    constexpr CoreCoord core = {0, 0};
    auto dram = [&](uint32_t bytes, uint32_t page) {
        distributed::DeviceLocalBufferConfig local{.page_size = page, .buffer_type = BufferType::DRAM};
        return distributed::MeshBuffer::create(distributed::ReplicatedBufferConfig{.size = bytes}, local, device.get());
    };
    auto buffer_a = dram(tiles * tile_bytes, tile_bytes), buffer_b = dram(tiles * tile_bytes, tile_bytes), buffer_s = dram(sum_bytes, sum_bytes);
    auto circular = [&](CBIndex index, DataFormat format, uint32_t bytes, uint32_t pages) {
        CreateCircularBuffer(program, core, CircularBufferConfig(bytes * pages, {{index, format}}).set_page_size(index, bytes));
    };
    circular(CBIndex::c_0, DataFormat::Int32, tile_bytes, 2);
    circular(CBIndex::c_1, DataFormat::Int32, tile_bytes, 2);
    circular(CBIndex::c_16, DataFormat::Int32, tile_bytes, 2);
    circular(CBIndex::c_24, DataFormat::UInt32, sum_bytes, 1);

    auto reader = CreateKernel(program, kernels + "/reader.cpp", core,
        DataMovementConfig{.processor = DataMovementProcessor::RISCV_1, .noc = NOC::RISCV_1_default});
    auto writer = CreateKernel(program, kernels + "/writer.cpp", core,
        DataMovementConfig{.processor = DataMovementProcessor::RISCV_0, .noc = NOC::RISCV_0_default});
    ComputeConfig compute{.math_fidelity = MathFidelity::HiFi4, .fp32_dest_acc_en = true, .math_approx_mode = false};
    compute.unpack_to_dest_mode = std::vector<UnpackToDestMode>(NUM_CIRCULAR_BUFFERS, UnpackToDestMode::Default);
    compute.unpack_to_dest_mode[static_cast<size_t>(CBIndex::c_0)] = UnpackToDestMode::UnpackToDestFp32;
    compute.unpack_to_dest_mode[static_cast<size_t>(CBIndex::c_1)] = UnpackToDestMode::UnpackToDestFp32;
    if (argc > 2) {
        compute.defines["CONTROL"] = "1";
    }
    auto math = CreateKernel(program, kernels + "/multiply.cpp", core, compute);

    distributed::EnqueueWriteMeshBuffer(queue, buffer_a, a, false);
    distributed::EnqueueWriteMeshBuffer(queue, buffer_b, b, false);
    SetRuntimeArgs(program, reader, core, {(uint32_t)buffer_a->address(), (uint32_t)buffer_b->address(), tiles});
    SetRuntimeArgs(program, math, core, {tiles});
    SetRuntimeArgs(program, writer, core, {(uint32_t)buffer_s->address(), tiles});
    distributed::MeshWorkload workload;
    workload.add_program(distributed::MeshCoordinateRange(device->shape()), std::move(program));
    distributed::EnqueueMeshWorkload(queue, workload, false);
    distributed::Finish(queue);

    std::vector<uint32_t> sums;
    distributed::EnqueueReadMeshBuffer(queue, sums, buffer_s, true);
    device->close();
    if (sums.size() != rows) {
        std::fprintf(stderr, "the device gave %zu sums\n", sums.size());
        return 3;
    }
    std::FILE* out = std::fopen("result.txt", "w");
    if (out == nullptr) {
        std::perror("result.txt");
        return 4;
    }
    for (uint32_t word : sums) {
        std::fprintf(out, "%u\n", word);
    }
    return std::fclose(out) == 0 ? 0 : 4;
}
