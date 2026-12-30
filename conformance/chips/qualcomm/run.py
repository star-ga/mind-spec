"""The two integer tests on the NPU of a Qualcomm device in the device cloud of the vendor.
MEASURED 26 December 2026 on a Snapdragon X2 Elite: a 32-bit product that does not fit is cut to the largest or smallest number (saturation), it does not wrap.
Also measured there: a ReduceSum of int32 above 2^24 is not exact (errors of 10, 14 and 36), below it each value is exact.
So each factor is split into four bytes, and the NPU sums groups of GROUP = 64: 64 * 4 * 255 * 255 = 16,646,400 is below 2^24 = 16,777,216.
The NPU makes all products and all sums of the groups. The CPU adds the sums of the groups (16 for dot, 8 for each row of matvec) and joins the four parts of a word, modulo 2^32.
usage: run.py DEVICE OS OUTDIR    Two runs of each test, one red control (an add in place of the multiply), and a profile that names the compute unit of each layer.
A result counts only when every layer ran on the NPU; else the verdict is NOT PROVEN.
Needs an account at the device cloud of the vendor and the Python packages qai-hub, onnx and numpy."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import onnx
import qai_hub as hub
from onnx import TensorProto, helper

ROWS, COLUMNS, MASK = 256, 512, 0xFFFFFFFF


def words(values) -> np.ndarray:
    return np.array([v & MASK for v in values], dtype=np.uint32).view(np.int32)


GROUP = 64


def model(op: str, shape_a: list[int], shape_b: list[int], words_out: bool, path: Path) -> Path:
    """w[k] = sum of a[i] OP b[k - i] for bytes i of a word; s[k] = the sums of w[k] in groups. Outputs in order: s0, (w0,) s1, ..."""
    rows, groups = shape_a[0], shape_a[1] // GROUP
    i32, nodes, out = TensorProto.INT32, [], []
    for k in range(4):
        parts = []
        for i in range(k + 1):
            nodes.append(helper.make_node(op, [f"a{i}", f"b{k - i}"], [f"m{k}{i}"])); parts.append(f"m{k}{i}")
        last = parts[0]
        for n, q in enumerate(parts[1:]):
            nodes.append(helper.make_node("Add", [last, q], [f"t{k}{n}"])); last = f"t{k}{n}"
        nodes.append(helper.make_node("Reshape", [last, "grouped"], [f"g{k}"]))
        nodes.append(helper.make_node("ReduceSum", [f"g{k}", "axes"], [f"s{k}"], keepdims=0))
        out.append(helper.make_tensor_value_info(f"s{k}", i32, [rows, groups]))
        if words_out: out.append(helper.make_tensor_value_info(last, i32, shape_a))
    inputs = [helper.make_tensor_value_info(f"{x}{i}", i32, shape) for x, shape in (("a", shape_a), ("b", shape_b)) for i in range(4)]
    g = helper.make_graph(nodes, "integers", inputs, out, [helper.make_tensor("axes", TensorProto.INT64, [1], [2]), helper.make_tensor("grouped", TensorProto.INT64, [3], [rows, groups, GROUP])])
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(m)
    onnx.save(m, path)
    return path


def split(name: str, values: np.ndarray) -> dict[str, list[np.ndarray]]:
    u = values.view(np.uint32)
    return {f"{name}{i}": [((u >> (8 * i)) & 255).astype(np.int32)] for i in range(4)}


def join(parts: list[np.ndarray]) -> list[int]:
    return [sum(int(v) << (8 * k) for k, v in enumerate(q)) & MASK for q in zip(*(p.ravel() for p in parts))]


def result(test: str, r: dict) -> list[int]:
    """The device names the outputs output_0, output_1, ... in the order of the model."""
    o = [np.asarray(r[f"output_{i}"][0]).astype(np.int64) for i in range(8 if test == "dot" else 4)]
    sums = [t.sum(axis=1) for t in (o[0::2] if test == "dot" else o)]
    return (join(o[1::2]) if test == "dot" else []) + join(sums)


def main() -> int:
    hub.set_verbose(False)
    device, out = hub.Device(sys.argv[1], sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    n = range(1024)
    a, b = words(0x80000000 + i * 0x9E3779B1 for i in n).reshape(1, 1024), words(0xFFFFFFFF - i * 0x85EBCA77 for i in n).reshape(1, 1024)
    w = np.array([12345 + r * 40503 + c * 30011 for r in range(ROWS) for c in range(COLUMNS)], dtype=np.int64).astype(np.uint16).view(np.int16).astype(np.int32).reshape(ROWS, COLUMNS)
    x = words(0x80000000 + c * 0x9E3779B1 for c in range(COLUMNS)).reshape(1, COLUMNS)
    data = {"dot": ({**split("a", a), **split("b", b)}, [1, 1024], [1, 1024]), "matvec": ({**split("a", w), **split("b", x)}, [ROWS, COLUMNS], [1, COLUMNS])}
    plan, jobs, bad, red, npu = [("run", "Mul"), ("control", "Add")], [], 0, 0, True
    for test, (inputs, sa, sb) in data.items():
        for kind, op in plan:
            f = model(op, sa, sb, test == "dot", out / f"{test}_{kind}.onnx")
            jobs.append((test, kind, inputs, hub.submit_compile_job(str(f), device, name=f"{test}-{kind}", options="--target_runtime precompiled_qnn_onnx")))
    started = []
    for test, kind, inputs, job in jobs:
        target = job.get_target_model()
        if target is None:
            print(f"{test} {kind}: COMPILE FAILED: {job.get_status().message}"); bad += 1; continue
        for name in (["run1", "run2"] if kind == "run" else ["control"]):
            started.append((test, name, hub.submit_inference_job(target, device, inputs, name=f"{test}-{name}")))
        if kind == "run":
            started.append((test, "profile", hub.submit_profile_job(target, device, name=f"{test}-profile")))
    for test, name, job in started:
        if name == "profile":
            d = job.download_profile()
            layers = d["execution_detail"] if d else []
            units = sorted({l.get("compute_unit", "?") for l in layers})
            print(f"{test} profile: {len(layers)} layers on {units}")
            npu &= units == ["NPU"]; continue
        r = job.download_output_data()
        if not r:
            print(f"{test} {name}: RUN FAILED: {job.get_status().message}"); bad += 1; continue
        v = result(test, r)
        path = out / f"{test}_{name}.txt"; path.write_text("\n".join(map(str, v)) + "\n")
        s = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent.parent / "reference.py"), "check", name, test, str(path)], capture_output=True, text=True)
        print(s.stdout.strip() or s.stderr.strip())
        if name == "control": red += s.returncode == 1 and "DIFFERENT" in s.stdout
        else: bad += s.returncode != 0
    verdict = "INVALID, the control is not red" if red != 2 else "DIFFERENT OR FAILED" if bad else "NOT PROVEN, not every layer ran on the NPU" if not npu else "EQUAL in two runs, control red, every layer on the NPU"
    print(f"VERDICT: {verdict}, on {device.name}")
    return 0 if verdict.startswith("EQUAL") else 1


if __name__ == "__main__":
    sys.exit(main())
