// Adds the products of each row modulo 2^32 on the data movement core: 512 products a row, two rows a tile. Writes the 256 sums to DRAM.
#include <cstdint>
#include "ckernel.h"

void kernel_main() {
    const uint32_t sums_address = get_arg_val<uint32_t>(0);
    const uint32_t tiles = get_arg_val<uint32_t>(1);
    constexpr uint32_t product = tt::CBIndex::c_16;
    constexpr uint32_t scratch = tt::CBIndex::c_24;
    cb_reserve_back(scratch, 1);
    volatile tt_l1_ptr uint32_t* sums = reinterpret_cast<volatile tt_l1_ptr uint32_t*>(get_write_ptr(scratch));
    for (uint32_t i = 0; i < tiles; i++) {
        cb_wait_front(product, 1);
        invalidate_l1_cache();
        volatile tt_l1_ptr uint32_t* words = reinterpret_cast<volatile tt_l1_ptr uint32_t*>(get_read_ptr(product));
        for (uint32_t half = 0; half < 2; half++) {
            uint32_t total = 0;
            for (uint32_t k = 0; k < 512; k++) {
                total += words[half * 512 + k];
            }
            sums[i * 2 + half] = total;
        }
        cb_pop_front(product, 1);
    }
    (void)ckernel::load_blocking(sums + tiles * 2 - 1);  // the last store must be in L1 before the network reads it
    const InterleavedAddrGen<true> out = {.bank_base_address = sums_address, .page_size = tiles * 8};
    noc_async_write(get_write_ptr(scratch), out.get_noc_addr(0), tiles * 8);
    noc_async_write_barrier();
}
