# MHS Specification Roadmap

> Status: roadmap/specification work. The Model Hardware Standard (MHS) was announced as a research preview on 2026-08-27. The final open-source MHS specification is not public yet. This document therefore defines MIND's stable internal boundaries and an MHS compatibility seam without claiming conformance to an unpublished specification. When the normative MHS specification is released, the adapter and conformance layer MUST be reconciled before any interoperability claim is made.

- **S0:** track the public MIND RFC as informative only; Core v1 remains frozen.
- **S1:** mirror accepted device capability and effect declarations, written in the existing capability and effect classes, after implementation vectors exist. *Erratum (2026-12-01): an earlier text of this line said "Device IR/effect semantics". Section 0.2 of [RFC 0027 of the compiler repository](https://github.com/star-ga/mind/blob/main/docs/rfcs/0027-governed-physical-device-plane.md) (not the mind-spec RFC of the same number) forbids a canonical device representation, a device opcode and a format bump. This roadmap line follows section 0.2 of that RFC.*
- **S2:** publish normative canonical encodings and negative vectors.
- **S3:** pin a released MHS version and publish the exact compatibility profile.
- **S4:** add the profile to the conformance suite and website only after both native-MHS and wrapped
  legacy-device fixtures pass.

No unpublished MHS research-preview field is normative in this repository.
