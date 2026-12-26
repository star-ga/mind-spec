// Reads the 128 tiles of the matrix and the 128 tiles of the repeated vector, one pair at a time.
#include <cstdint>

void kernel_main() {
    const uint32_t matrix_address = get_arg_val<uint32_t>(0);
    const uint32_t vector_address = get_arg_val<uint32_t>(1);
    const uint32_t tiles = get_arg_val<uint32_t>(2);
    constexpr uint32_t a = tt::CBIndex::c_0;
    constexpr uint32_t b = tt::CBIndex::c_1;
    const uint32_t bytes = static_cast<uint32_t>(get_tile_size(a));
    const InterleavedAddrGenFast<true> matrix = {
        .bank_base_address = matrix_address, .page_size = bytes, .data_format = DataFormat::Int32};
    const InterleavedAddrGenFast<true> vector = {
        .bank_base_address = vector_address, .page_size = bytes, .data_format = DataFormat::Int32};
    for (uint32_t i = 0; i < tiles; i++) {
        cb_reserve_back(a, 1);
        cb_reserve_back(b, 1);
        noc_async_read_page(i, matrix, get_write_ptr(a));
        noc_async_read_page(i, vector, get_write_ptr(b));
        noc_async_read_barrier();
        cb_push_back(a, 1);
        cb_push_back(b, 1);
    }
}
