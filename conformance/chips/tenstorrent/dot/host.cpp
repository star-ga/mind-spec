// Dot product of two vectors of 1,024 Int32 values modulo 2^32 on one Tensix core.
// Writes the 1,024 products and then the sum to result.txt, one unsigned word per line.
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
        std::fprintf(stderr, "usage: dot KERNEL_FOLDER [control]\n");
        return 2;
    }
    const std::string kernels = argv[1];
    constexpr uint32_t count = 1024, tile_bytes = count * sizeof(uint32_t), sum_bytes = 32;
    std::vector<uint32_t> a(count), b(count);
    for (uint32_t i = 0; i < count; i++) {
        a[i] = 0x80000000u + i * 0x9E3779B1u;
        b[i] = 0xFFFFFFFFu - i * 0x85EBCA77u;
    }

    auto device = distributed::MeshDevice::create_unit_mesh(0);
    auto& queue = device->mesh_command_queue();
    Program program = CreateProgram(*device);
    constexpr CoreCoord core = {0, 0};
    auto dram = [&](uint32_t bytes) {
        distributed::DeviceLocalBufferConfig local{.page_size = bytes, .buffer_type = BufferType::DRAM};
        return distributed::MeshBuffer::create(distributed::ReplicatedBufferConfig{.size = bytes}, local, device.get());
    };
    auto buffer_a = dram(tile_bytes), buffer_b = dram(tile_bytes), buffer_p = dram(tile_bytes), buffer_s = dram(sum_bytes);
    auto circular = [&](CBIndex index, DataFormat format, uint32_t bytes) {
        CreateCircularBuffer(program, core, CircularBufferConfig(bytes, {{index, format}}).set_page_size(index, bytes));
    };
    circular(CBIndex::c_0, DataFormat::Int32, tile_bytes);
    circular(CBIndex::c_1, DataFormat::Int32, tile_bytes);
    circular(CBIndex::c_16, DataFormat::Int32, tile_bytes);
    circular(CBIndex::c_24, DataFormat::UInt32, sum_bytes);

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
    CreateKernel(program, kernels + "/multiply.cpp", core, compute);

    distributed::EnqueueWriteMeshBuffer(queue, buffer_a, a, false);
    distributed::EnqueueWriteMeshBuffer(queue, buffer_b, b, false);
    SetRuntimeArgs(program, reader, core, {(uint32_t)buffer_a->address(), (uint32_t)buffer_b->address()});
    SetRuntimeArgs(program, writer, core, {(uint32_t)buffer_p->address(), (uint32_t)buffer_s->address()});
    distributed::MeshWorkload workload;
    workload.add_program(distributed::MeshCoordinateRange(device->shape()), std::move(program));
    distributed::EnqueueMeshWorkload(queue, workload, false);
    distributed::Finish(queue);

    std::vector<uint32_t> products, sum;
    distributed::EnqueueReadMeshBuffer(queue, products, buffer_p, true);
    distributed::EnqueueReadMeshBuffer(queue, sum, buffer_s, true);
    device->close();
    if (products.size() != count || sum.empty()) {
        std::fprintf(stderr, "the device gave %zu products and %zu sum words\n", products.size(), sum.size());
        return 3;
    }
    std::FILE* out = std::fopen("result.txt", "w");
    if (out == nullptr) {
        std::perror("result.txt");
        return 4;
    }
    for (uint32_t word : products) {
        std::fprintf(out, "%u\n", word);
    }
    std::fprintf(out, "%u\n", sum[0]);
    return std::fclose(out) == 0 ? 0 : 4;
}
