// Adds the 1,024 products modulo 2^32 on the data movement core, then writes the products and the sum to DRAM.
#include <cstdint>
#include "ckernel.h"

void kernel_main() {
    const uint32_t products_address = get_arg_val<uint32_t>(0);
    const uint32_t sum_address = get_arg_val<uint32_t>(1);
    constexpr uint32_t product = tt::CBIndex::c_16;
    constexpr uint32_t scratch = tt::CBIndex::c_24;
    cb_wait_front(product, 1);
    cb_reserve_back(scratch, 1);
    invalidate_l1_cache();
    volatile tt_l1_ptr uint32_t* words = reinterpret_cast<volatile tt_l1_ptr uint32_t*>(get_read_ptr(product));
    volatile tt_l1_ptr uint32_t* sum = reinterpret_cast<volatile tt_l1_ptr uint32_t*>(get_write_ptr(scratch));
    uint32_t total = 0;
    for (uint32_t i = 0; i < 1024; i++) {
        total += words[i];
    }
    sum[0] = total;
    (void)ckernel::load_blocking(sum);  // the store must be in L1 before the network reads it
    const InterleavedAddrGenFast<true> products = {
        .bank_base_address = products_address, .page_size = static_cast<uint32_t>(get_tile_size(product)), .data_format = DataFormat::Int32};
    noc_async_write_page(0, products, get_read_ptr(product));
    const InterleavedAddrGen<true> sums = {.bank_base_address = sum_address, .page_size = 32};
    noc_async_write(get_write_ptr(scratch), sums.get_noc_addr(0), 32);
    noc_async_write_barrier();
    cb_pop_front(product, 1);
}
