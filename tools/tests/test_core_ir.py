import unittest

from tools.core_ir.core_ir import CoreIR
from tools.core_ir.language import BinaryOperation, LanguageConstruct, Literal, Variable
from tools.core_ir.type_system import TensorType, TypeSystem


class TestCoreIRPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.type_system = TypeSystem()
        self.type_system.add_symbol("x", TensorType("f32", (2, 2)))
        self.type_system.add_symbol("y", TensorType("f32", (2, 2)))

    def test_language_construct_to_ir(self) -> None:
        expression = BinaryOperation("Add", Variable("x"), Variable("y"))
        construct = LanguageConstruct(expression, type_system=self.type_system)

        ir = construct.to_ir()
        compiled = ir.compile()

        self.assertIn("%0 = Input", compiled)
        self.assertIn("%1 = Input", compiled)
        self.assertIn("%2 = Add (%0, %1)", compiled)
        self.assertTrue(compiled.strip().endswith("outputs: %2"))

    def test_scalar_broadcasting(self) -> None:
        self.type_system.add_symbol("bias", TensorType("f32"))
        expression = BinaryOperation("Add", Variable("x"), Variable("bias"))
        construct = LanguageConstruct(expression, type_system=self.type_system)

        ir = construct.to_ir()
        compiled = ir.compile()

        # bias should be materialised once and the result shape should follow x
        self.assertIn("bias", compiled)
        self.assertTrue(compiled.strip().endswith("outputs: %2"))

    def test_matmul_validation(self) -> None:
        self.type_system.add_symbol("a", TensorType("f32", (2, 3)))
        self.type_system.add_symbol("b", TensorType("f32", (3, 4)))

        expression = BinaryOperation("MatMul", Variable("a"), Variable("b"))
        ir = LanguageConstruct(expression, type_system=self.type_system).to_ir()

        compiled = ir.compile()
        self.assertIn("%2 = MatMul (%0, %1)", compiled)
        self.assertIn("tensor<f32[2, 4]>", compiled)

    def test_matmul_dimension_mismatch_rejected(self) -> None:
        self.type_system.add_symbol("a", TensorType("f32", (2, 3)))
        self.type_system.add_symbol("b", TensorType("f32", (2, 4)))

        expression = BinaryOperation("MatMul", Variable("a"), Variable("b"))

        with self.assertRaises(ValueError):
            LanguageConstruct(expression, type_system=self.type_system).to_ir()

    def test_matmul_dtype_mismatch_rejected(self) -> None:
        self.type_system.add_symbol("a", TensorType("f32", (2, 3)))
        self.type_system.add_symbol("b", TensorType("i32", (3, 4)))
        expression = BinaryOperation("MatMul", Variable("a"), Variable("b"))

        with self.assertRaises(TypeError):
            LanguageConstruct(expression, type_system=self.type_system).to_ir()

    def test_batched_matmul_broadcasts_batch_dimensions(self) -> None:
        self.type_system.add_symbol("a", TensorType("f32", (2, 3, 4)))
        self.type_system.add_symbol("b", TensorType("f32", (1, 4, 5)))
        expression = BinaryOperation("MatMul", Variable("a"), Variable("b"))

        compiled = LanguageConstruct(expression, type_system=self.type_system).to_ir().compile()

        self.assertIn("tensor<f32[2, 3, 5]>", compiled)

    def test_literal_emits_const_tensor(self) -> None:
        compiled = LanguageConstruct(Literal(1.0, "f32"), type_system=self.type_system).to_ir().compile()

        self.assertIn("%0 = ConstTensor", compiled)
        self.assertTrue(compiled.strip().endswith("outputs: %0"))

    def test_shape_mismatch_unknown_dtype_and_undeclared_symbol_rejected(self) -> None:
        self.type_system.add_symbol("w", TensorType("f32", (2, 3)))
        with self.assertRaises(ValueError):
            LanguageConstruct(BinaryOperation("Add", Variable("x"), Variable("w")), self.type_system).to_ir()
        with self.assertRaises(TypeError):
            self.type_system.add_symbol("u", TensorType("u9", (2,)))
        with self.assertRaises(TypeError):
            LanguageConstruct(Variable("missing"), self.type_system).to_ir()

    def test_undefined_value_ids_rejected(self) -> None:
        ir = CoreIR()
        with self.assertRaises(ValueError):
            ir.add_operation("Neg", operands=[0])
        with self.assertRaises(ValueError):
            ir.mark_output(0)

    def test_type_mismatch_rejected(self) -> None:
        self.type_system.add_symbol("z", TensorType("i32", (2, 2)))
        expression = BinaryOperation("Add", Variable("x"), Variable("z"))

        with self.assertRaises(TypeError):
            LanguageConstruct(expression, type_system=self.type_system).to_ir()

    def test_rejects_negative_dimensions(self) -> None:
        with self.assertRaises(ValueError):
            self.type_system.add_symbol("bad", TensorType("f32", (2, -1)))

    def test_accepts_zero_dimension(self) -> None:
        self.type_system.add_symbol("empty", TensorType("f32", (2, 0)))


if __name__ == "__main__":
    unittest.main()
