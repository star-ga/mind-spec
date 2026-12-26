// Multiplies the tiles pair by pair on the vector unit: products modulo 2^32. CONTROL: add in place of multiply.
#include <cstdint>
#include "api/compute/add_int_sfpu.h"
#include "api/compute/common.h"
#include "api/compute/eltwise_binary.h"
#include "api/compute/mul_int_sfpu.h"
#include "api/compute/tile_move_copy.h"

void kernel_main() {
    const uint32_t tiles = get_arg_val<uint32_t>(0);
    constexpr auto a = tt::CBIndex::c_0;
    constexpr auto b = tt::CBIndex::c_1;
    constexpr auto product = tt::CBIndex::c_16;
    compute_kernel_hw_startup(a, b, product);
    for (uint32_t i = 0; i < tiles; i++) {
        cb_wait_front(a, 1);
        cb_wait_front(b, 1);
        cb_reserve_back(product, 1);
        tile_regs_acquire();
        copy_init(a);
        copy_tile(a, 0, 0);
        copy_init(b);
        copy_tile(b, 0, 1);
#ifdef CONTROL
        add_int_tile_init();
        add_int_tile<DataFormat::Int32>(0, 1, 0);
#else
        mul_int_tile_init<DataFormat::Int32>();
        mul_int_tile<DataFormat::Int32>(0, 1, 0);
#endif
        tile_regs_commit();
        tile_regs_wait();
        pack_tile(0, product);
        tile_regs_release();
        cb_push_back(product, 1);
        cb_pop_front(a, 1);
        cb_pop_front(b, 1);
    }
}
