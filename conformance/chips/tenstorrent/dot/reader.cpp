// Reads one Int32 tile of each input from DRAM into the two input circular buffers.
#include <cstdint>

static void read_tile(uint32_t cb, uint32_t address) {
    const InterleavedAddrGenFast<true> source = {
        .bank_base_address = address, .page_size = static_cast<uint32_t>(get_tile_size(cb)), .data_format = DataFormat::Int32};
    cb_reserve_back(cb, 1);
    noc_async_read_page(0, source, get_write_ptr(cb));
    noc_async_read_barrier();
    cb_push_back(cb, 1);
}

void kernel_main() {
    read_tile(tt::CBIndex::c_0, get_arg_val<uint32_t>(0));
    read_tile(tt::CBIndex::c_1, get_arg_val<uint32_t>(1));
}
