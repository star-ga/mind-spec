// Dot product of two vectors of 1,024 signed 32-bit integers modulo 2^32, one element for each clock.
// The inputs come from a formula, so no memory is needed. 32-bit registers wrap, so no overflow logic is needed.
module dot (
    input  wire        clock,
    input  wire        reset,
    output reg         valid,     // 1: `product` holds the product of the element `index`
    output reg  [31:0] index,
    output reg  [31:0] product,
    output reg         done,      // 1: `sum` holds the dot product
    output reg  [31:0] sum
);
    reg  [31:0] a, b;
    reg  [31:0] next;
    wire [31:0] low = a * b;      // the low 32 bits: the same for signed and unsigned operands

    always @(posedge clock) begin
        if (reset) begin
            a <= 32'h80000000;
            b <= 32'hFFFFFFFF;
            next <= 0;
            sum <= 0;
            valid <= 0;
            done <= 0;
            index <= 0;
            product <= 0;
        end else if (next < 1024) begin
            valid <= 1;
            index <= next;
            product <= low;
            sum <= sum + low;
            a <= a + 32'h9E3779B1;
            b <= b - 32'h85EBCA77;
            next <= next + 1;
        end else begin
            valid <= 0;
            done <= 1;
        end
    end
endmodule
