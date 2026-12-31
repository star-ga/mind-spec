# Evidence-chain vectors

`vectors.json` lists each artifact, its body and the expected result of a verify with no
pinned key. The rules are in [`ir-stability.md`](../../ir-stability.md) and
[`security.md`](../../security.md).

- `body.mic3`: `mindc source.mind --emit-mic3`. Releases 0.10.6, 0.10.8 and 0.10.9 write the same bytes.
- `evidence.mic3`: `mindc source.mind --emit-evidence`, unsigned.
- `changed.mic3`: the same command on `source-changed.mind`. Its body differs from
  `body.mic3` and its stored `trace_hash` fits its own body. A verify with no key passes:
  the artifact is structurally intact, and its origin is not shown.
- `hybrid.mic3`: signed with the ML-DSA-87 + SLH-DSA-SHAKE-256s hybrid, throwaway test keys.
- `leg-removed.mic3`: `hybrid.mic3` without the SLH-DSA leg and with the scheme tag
  `ml-dsa-65`. A verifier refuses it, with or without pinned keys.
