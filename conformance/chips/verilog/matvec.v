// A matrix of 256 by 512 weights of 16 bits times a vector of 512 values of 32 bits: one product for each clock,
// one row sum modulo 2^32 for each 512 clocks. The inputs come from a formula, so no memory is needed.
module matvec (
    input  wire        clock,
    input  wire        reset,
    output reg         valid,     // 1: `sum` holds the sum of the row `row`
    output reg  [31:0] row,
    output reg  [31:0] sum,
    output reg         done
);
    reg  [31:0] value;            // 0x80000000 + c * 0x9E3779B1
    reg  [15:0] weight;           // the low 16 bits of 12345 + r * 40503 + c * 30011
    reg  [15:0] first;            // the weight of the first column of the row
    reg  [31:0] column, line, total;
    wire [31:0] wide = {{16{weight[15]}}, weight};
    wire [31:0] next = total + wide * value;

    always @(posedge clock) begin
        if (reset) begin
            value <= 32'h80000000;
            weight <= 16'd12345;
            first <= 16'd12345;
            column <= 0;
            line <= 0;
            total <= 0;
            valid <= 0;
            row <= 0;
            sum <= 0;
            done <= 0;
        end else if (line < 256) begin
            if (column == 511) begin
                valid <= 1;
                row <= line;
                sum <= next;
                total <= 0;
                column <= 0;
                line <= line + 1;
                value <= 32'h80000000;
                first <= first + 16'd40503;
                weight <= first + 16'd40503;
            end else begin
                valid <= 0;
                total <= next;
                column <= column + 1;
                value <= value + 32'h9E3779B1;
                weight <= weight + 16'd30011;
            end
        end else begin
            valid <= 0;
            done <= 1;
        end
    end
endmodule
