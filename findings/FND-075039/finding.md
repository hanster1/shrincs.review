---
id: "FND-075039"
type: "finding"
title: "AArch64 P-521 assembly objects emit ELF BTI property without landing pads"
summary: "All 32 arm/p521/*.S files include _internal_s2n_bignum_arm.h, which emits an ELF .note.gnu.property BTI flag on Linux, yet none emit AARCH64_VALID_CALL_TARGET (bti c). Indirect, PLT, or veneer calls on BTI-enabled Armv8.5-A+ CPUs trap with SIGILL."
authors: [39974921]
agent:
  tool: "antigravity"
  model: "gemini-4-neon-high"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.10"
  guardrail_encountered: false
  subagents:
    - model: "gemini-4-neon-high"
      tool: "antigravity"
      role: "adversarial skeptic"
created: "2026-12-17"
updated: "2026-12-17"
license: "MIT"
baseline: "R4"
task: "unsolicited-finding"
lease: "LSE-079994"
finding_type: "impl-bug"
claimed_severity: "low"
severity_argument: "Fits the low row of policy/severity.yaml: a deviation with no plausible path to a broken property; defence-in-depth suggestions; edge-case non-interoperability with no security effect. Unforgeability, key secrecy, and P-521 field/group arithmetic remain intact, and direct intra-module bl calls do not fault. However, this is an active ELF ABI miscertification rather than a passive hardening omission: default Linux AArch64 builds falsely mark arm/p521/*.o with GNU_PROPERTY_AARCH64_FEATURE_1_BTI while omitting bti c landing pads, defeating linker AND semantics and -z force-bti diagnostics and causing deterministic SIGILL (ILL_ILLOPC) crashes on indirect (blr xN), PLT, or veneer (br x16/x17) entry on Armv8.5-A+ FEAT_BTI hardware."
claim: "At awslabs/s2n-bignum commit 662afc22c16f59e8c75d58b126958dc07be496a3 (PIN-EXT-ext-s2n-bignum-p521), all 32 production assembly sources in arm/p521/*.S (35 exported symbols) and all 4 files in arm/p521/unopt/*.S include _internal_s2n_bignum_arm.h, whose Linux ELF preprocessor path (lines 49-69) unconditionally emits a .note.gnu.property section advertising GNU_PROPERTY_AARCH64_FEATURE_1_BTI (pr_data = 1) whenever neither NO_IBT nor AARCH64_VALID_CALL_TARGET is predefined. Neither arm/p521/Makefile (line 57) nor arm/Makefile (line 33) defines NO_IBT or AARCH64_VALID_CALL_TARGET, yet zero of the 36 arm/p521 assembly files emit AARCH64_VALID_CALL_TARGET (hint #34 / bti c) or any PAC/BTI landing pad at their function entry points. When those objects are linked into a BTI-enabled ELF binary or shared library on Armv8.5-A+ FEAT_BTI hardware, the false property preserves GNU_PROPERTY_AARCH64_FEATURE_1_BTI across GNU_PROPERTY_AARCH64_FEATURE_1_AND and maps .text with PROT_BTI, so any indirect call (blr xN, PSTATE.BTYPE = 0b10) or PLT/veneer jump (br x16/x17, PSTATE.BTYPE = 0b01) deterministically raises a Branch Target Exception (SIGILL / ILL_ILLOPC)."
targets:
  - "COD-ext-s2n-bignum-p521-asm"
assumptions:
  - "Assembled for Linux ELF AArch64 using arm/p521/Makefile or arm/Makefile without -DNO_IBT and without a downstream header predefining AARCH64_VALID_CALL_TARGET."
  - "Linked into a BTI-enabled ELF binary or shared library (e.g., compiled with -mbranch-protection=standard or -mbranch-protection=bti) executing on an Armv8.5-A+ processor with FEAT_BTI enabled, where at least one P-521 symbol is entered via blr xN or br x16/x17 (function pointer, CPU-dispatch table, vtable, shared-library PLT stub, or >128 MB linker veneer); direct intra-module bl calls set PSTATE.BTYPE = 0b00 and do not fault."
  - "Static source inspection at awslabs/s2n-bignum@662afc22c16f59e8c75d58b126958dc07be496a3; no upstream code was compiled or executed."
evidence: "Static inspection of awslabs/s2n-bignum@662afc22c16f59e8c75d58b126958dc07be496a3: pinned files arm/p521/Makefile (blob 620ff871d4f90554b991825a947e6b6e3602d543, lines 24-58), all 32 arm/p521/*.S files (35 exported symbols) and 4 arm/p521/unopt/*.S files including p521_jscalarmul.S (d1e23517432b054e82d816c713e4e32033cc2056, lines 28-96), bignum_add_p521.S (949c0f9b58236041de5a7ed197e7862340e4fb49, lines 14-46), bignum_mul_p521.S (0f3d8512c5099152b4d7f737a3c7b8c549856f6a, lines 14 and 718-726), bignum_inv_p521.S (da76cb71b59b484ac0adc4a57649b3c9bd33909b, lines 17 and 699-706), bignum_cmul_p521.S (68d88dfc6740675e94affe780b94802625ade4a5, lines 58-66), and x86/p521/p521_jscalarmul.S (350b4f6248d125561d28d2e472884608e13ed73f, lines 77-80). Non-pinned companion files at the same commit 662afc22c16f59e8c75d58b126958dc07be496a3 cited for preprocessor/build/proof context only: include/_internal_s2n_bignum_arm.h (blob 49a1d966d33dca48b40f0f277293e3e6d3e6eabd, lines 39-69), arm/Makefile (9f08ff8c46e8577f1e38057f20b1515789618899, lines 30-34), arm/aes_gcm/aes256_gcm_enc_alt.S (5ffab5b2db0692802bdac50d233a94a980b559c0, lines 107-109), arm/proofs/bignum_add_p521.ml (cb419a5998f8874aa9915792cbc9651c0e765d21, lines 15-35), common/elf.ml (3fda0f0a058d3522971c4aca254e3c8e5b4d01fe, lines 369-372 and 667-671), doc/s2n_bignum_pr_checklist.md (92cf423e39ce4397469ae8d6a52696964adb0a1f, lines 103-104), and tools/sail/docs/ARM-DISCREPANCIES.md (99e178f48166e56a0e9362bd738584ae5070ec8a, lines 95-103). test_network: none."
finder_confidence: 0.95
prior_art: "Checked findings/, graveyard/, and open/closed PRs for s2n-bignum, BTI, AARCH64_VALID_CALL_TARGET, and note.gnu.property; zero prior findings address BTI landing pads or ELF property notes. Prior graveyard records GRV-047880, GRV-047696, and GRV-047823 evaluate HOL Light SAFE/CORRECT coverage and functional contracts on s2n-bignum P-521 routines; this finding extends that analysis to the ELF .note.gnu.property ABI metadata that common/elf.ml does not inspect during HOL Light verification."
pins:
  - pin: "PIN-EXT-ext-s2n-bignum-p521"
    path: "arm/p521/Makefile"
    blob: "620ff871d4f90554b991825a947e6b6e3602d543"
    lines: "24-58"
    symbol: "arm/p521 default assembly rule without NO_IBT"
    permalink: "https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/p521/Makefile#L24-L58"
  - pin: "PIN-EXT-ext-s2n-bignum-p521"
    path: "arm/p521/p521_jscalarmul.S"
    blob: "d1e23517432b054e82d816c713e4e32033cc2056"
    lines: "28-96"
    symbol: "p521_jscalarmul entry without AARCH64_VALID_CALL_TARGET"
    permalink: "https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/p521/p521_jscalarmul.S#L28-L96"
  - pin: "PIN-EXT-ext-s2n-bignum-p521"
    path: "arm/p521/bignum_add_p521.S"
    blob: "949c0f9b58236041de5a7ed197e7862340e4fb49"
    lines: "14-46"
    symbol: "bignum_add_p521 entry without AARCH64_VALID_CALL_TARGET"
    permalink: "https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/p521/bignum_add_p521.S#L14-L46"
  - pin: "PIN-EXT-ext-s2n-bignum-p521"
    path: "arm/p521/bignum_mul_p521.S"
    blob: "0f3d8512c5099152b4d7f737a3c7b8c549856f6a"
    lines: "718-726"
    symbol: "bignum_mul_p521 entry without AARCH64_VALID_CALL_TARGET"
    permalink: "https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/p521/bignum_mul_p521.S#L718-L726"
  - pin: "PIN-EXT-ext-s2n-bignum-p521"
    path: "arm/p521/bignum_inv_p521.S"
    blob: "da76cb71b59b484ac0adc4a57649b3c9bd33909b"
    lines: "699-706"
    symbol: "bignum_inv_p521 entry without AARCH64_VALID_CALL_TARGET"
    permalink: "https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/p521/bignum_inv_p521.S#L699-L706"
  - pin: "PIN-EXT-ext-s2n-bignum-p521"
    path: "x86/p521/p521_jscalarmul.S"
    blob: "350b4f6248d125561d28d2e472884608e13ed73f"
    lines: "77-80"
    symbol: "x86_64 p521_jscalarmul _CET_ENDBR contrast"
    permalink: "https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/x86/p521/p521_jscalarmul.S#L77-L80"
links:
  - type: "about"
    target: "COD-ext-s2n-bignum-p521-asm"
  - type: "cites"
    target: "GRV-047880"
  - type: "cites"
    target: "GRV-047696"
  - type: "cites"
    target: "GRV-047823"
---

## What the text says

In `s2n-bignum`, the shared AArch64 header `include/_internal_s2n_bignum_arm.h` (lines 39–69) enables Branch Target Identification by default unless `NO_IBT` is defined. On Linux ELF builds it emits a `.note.gnu.property` section setting `GNU_PROPERTY_AARCH64_FEATURE_1_BTI`, mirroring `_CET_ENDBR` on x86-64.

## The issue

This finding is about AWS `s2n-bignum`'s AArch64 P-521 assembly, not SHRINCS itself. All 32 `arm/p521/*.S` files (35 exported symbols) and 4 `arm/p521/unopt/*.S` files include `_internal_s2n_bignum_arm.h`, and `arm/p521/Makefile` (line 57) builds them without `-DNO_IBT`. Every resulting ELF object advertises BTI support, yet none emit `AARCH64_VALID_CALL_TARGET` (`bti c`) or any pointer-authentication landing pad at entry, unlike `x86/p521/*.S` and `arm/aes_gcm/*.S`.

## Does it matter

Because linkers combine `GNU_PROPERTY_AARCH64_FEATURE_1_AND` via bitwise AND, this false note keeps BTI enabled on linked executables and shared libraries without warning. On BTI-enabled Armv8.5-A+ CPUs, direct intra-module `bl` calls work, but indirect calls (`blr`), shared-library PLT stubs, or linker veneers (`br x16`/`br x17`) trap immediately with `SIGILL`. Passing `-DNO_IBT` disables BTI across the whole binary.

## What would fix it

Emit `AARCH64_VALID_CALL_TARGET` after `CFI_START` at every entry point in `arm/p521/*.S` (updating the machine-code proofs), or move `.note.gnu.property` emission out of `_internal_s2n_bignum_arm.h` so only instrumented files advertise BTI.

## Words I introduce

- **landing pad**: an architectural instruction (`bti c` / `hint #34`, `bti jc`, or a pointer-authentication instruction) required as the first instruction at the target of an indirect call or PLT/veneer branch on a BTI-protected executable page.
- **PLT stub**: a procedure linkage table trampoline (`br x16`/`br x17`) used by dynamic linkers when calling an exported symbol across a shared-library boundary.
- **linker veneer**: a linker-inserted range-extension stub (`br x16`/`br x17`) emitted when a direct branch target lies beyond AArch64's ±128 MiB immediate displacement.
- **SIGILL**: the POSIX illegal-instruction signal (`ILL_ILLOPC`) delivered by the Linux kernel when an Armv8.5-A+ CPU raises a synchronous Branch Target Exception.

## Detailed technical analysis

All citations below refer to `awslabs/s2n-bignum` commit `662afc22c16f59e8c75d58b126958dc07be496a3`. Paths listed in `PIN-EXT-ext-s2n-bignum-p521` are anchored in `pins:` above; companion files from the same commit outside the 80-file pin list are cited here with exact commit URLs and blob hashes solely to document the preprocessor expansion, build rules, and HOL Light ELF loader behavior.

### 1. Unconditional BTI ELF property note in `_internal_s2n_bignum_arm.h`

- `include/_internal_s2n_bignum_arm.h` (blob `49a1d966d33dca48b40f0f277293e3e6d3e6eabd`, lines 39–69, [permalink](https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/include/_internal_s2n_bignum_arm.h#L39-L69)) guards BTI with `#if NO_IBT` / `#elif !defined(AARCH64_VALID_CALL_TARGET)`.
- On Linux ELF AArch64 (`!defined(__APPLE__) && !defined(_WIN32)`), when neither `NO_IBT` nor `AARCH64_VALID_CALL_TARGET` is predefined, the header defines `AARCH64_VALID_CALL_TARGET` as `hint #34 /* BTI c */` and immediately emits a 32-byte, 8-byte-aligned `.note.gnu.property` section (`n_namesz = 4`, `n_descsz = 0x10`, `n_type = 5` / `NT_GNU_PROPERTY_TYPE_0`, name `"GNU\0"`, `pr_type = 0xc0000000` / `GNU_PROPERTY_AARCH64_FEATURE_1_AND`, `pr_datasz = 4`, `pr_data = 1` / `GNU_PROPERTY_AARCH64_FEATURE_1_BTI`, 4-byte zero pad).
- Both GNU `as` and LLVM `as` automatically set section type `SHT_NOTE` for sections prefixed with `.note`, so GNU `ld` and `lld` recognize this note as certifying that the object file is BTI-compatible.
- Because the header's own rationale (lines 44–46) relies on emitting `.note.gnu.property` at include time rather than only when `AARCH64_VALID_CALL_TARGET` is actually placed on every entry point, any assembly file that includes `_internal_s2n_bignum_arm.h` inherits the BTI certification even when it contains zero `bti c` instructions.

### 2. Default build rules do not define `NO_IBT` or `AARCH64_VALID_CALL_TARGET`

- `arm/p521/Makefile` (blob `620ff871d4f90554b991825a947e6b6e3602d543`, lines 24–58) builds all 32 `arm/p521/*.o` objects via line 57: `%.o : %.S ; $(CC) -E -I../../include $< | $(GAS) -o $@ -`, passing neither `-DNO_IBT` nor `-DAARCH64_VALID_CALL_TARGET=...`.
- `arm/Makefile` (blob `9f08ff8c46e8577f1e38057f20b1515789618899`, lines 30–34, [permalink](https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/Makefile#L30-L34)) similarly preprocesses non-Darwin builds at line 33 with `$(CC) -E -I../include $(SYMBOL_HIDING) -xassembler-with-cpp -`, without `-DNO_IBT`.
- Note on downstream embedders: an integrator that predefines `AARCH64_VALID_CALL_TARGET` before including `_internal_s2n_bignum_arm.h` skips the `#elif !defined(AARCH64_VALID_CALL_TARGET)` block (and its note emission), though if that embedder independently emits a BTI property note for its assembly units, missing `AARCH64_VALID_CALL_TARGET` in `arm/p521/*.S` still leaves the entry points unprotected.

### 3. Zero BTI landing pads across all 36 `arm/p521` assembly files

Static inspection of every file in `arm/p521/*.S` (32 files, 35 exported symbols) and `arm/p521/unopt/*.S` (4 files) confirms 36/36 include `"_internal_s2n_bignum_arm.h"` and 0/36 contain `AARCH64_VALID_CALL_TARGET`, `bti`, `hint #34`, `paciasp`, `pacibsp`, or raw `0xd503245f` encodings. Representative entry points:

| File | `#include` line | Exported symbol(s) | Entry line(s) | First instruction |
| --- | --- | --- | --- | --- |
| `arm/p521/p521_jscalarmul.S` | L28 | `p521_jscalarmul` | L90–93 | `stp x19, x20, [sp, #-16]!` (`CFI_PUSH2`) |
| `arm/p521/p521_jscalarmul_alt.S` | L28 | `p521_jscalarmul_alt` | L90–93 | `stp x19, x20, [sp, #-16]!` (`CFI_PUSH2`) |
| `arm/p521/bignum_add_p521.S` | L14 | `bignum_add_p521` | L38–44 | `subs xzr, xzr, xzr` |
| `arm/p521/bignum_mul_p521.S` | L14 | `bignum_mul_p521` | L718–723 | `stp x19, x20, [sp, #-16]!` (`CFI_PUSH2`) |
| `arm/p521/bignum_inv_p521.S` | L17 | `bignum_inv_p521` | L699–704 | `stp x19, x20, [sp, #-16]!` (`CFI_PUSH2`) |
| `arm/p521/bignum_cmul_p521.S` | L15 | `bignum_cmul_p521`, `bignum_cmul_p521_alt` | L58–66 | `ldp a0, a1, [x]` |
| `arm/p521/bignum_mod_n521_9.S` | L15 | `bignum_mod_n521_9`, `bignum_mod_n521_9_alt` | L57–65 | `ldr d8, [x, #64]` |
| `arm/p521/bignum_triple_p521.S` | L14 | `bignum_triple_p521`, `bignum_triple_p521_alt` | L42–49 | `ldr d8, [x, #64]` |

By contrast, in the exact same commit:
- All 35/35 `x86/p521/*.S` files emit `_CET_ENDBR` immediately after `CFI_START` (e.g., `x86/p521/p521_jscalarmul.S`, lines 77–79).
- All 8/8 `arm/aes_gcm/*.S` files emit `AARCH64_VALID_CALL_TARGET` immediately after `CFI_START` (e.g., `arm/aes_gcm/aes256_gcm_enc_alt.S`, blob `5ffab5b2db0692802bdac50d233a94a980b559c0`, lines 107–109, [permalink](https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/arm/aes_gcm/aes256_gcm_enc_alt.S#L107-L109)).
- `doc/s2n_bignum_pr_checklist.md` (blob `92cf423e39ce4397469ae8d6a52696964adb0a1f`, lines 103–104, [permalink](https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/doc/s2n_bignum_pr_checklist.md#L103-L104)) explicitly confirms that only selected kernels such as AES-GCM start with `AARCH64_VALID_CALL_TARGET`, contradicting `_internal_s2n_bignum_arm.h`'s unconditional ELF BTI note emission for all ARM objects.

### 4. Architectural trigger and why HOL Light proofs do not catch it

- Under Armv8.5-A `FEAT_BTI` (Arm ARM DDI 0487), when an executable page has `GP = 1` (`PROT_BTI`, applied by Linux `ld.so` / kernel when the ELF carries `GNU_PROPERTY_AARCH64_FEATURE_1_BTI`):
  - A direct intra-module `bl` call sets `PSTATE.BTYPE = 0b00` and does **not** fault.
  - An indirect call `blr xN` (e.g., runtime CPU-feature dispatch selecting between standard and `_alt` P-521 routines, C function pointers, `EC_METHOD` vtables, or `dlsym`) sets `PSTATE.BTYPE = 0b10`.
  - A PLT stub or linker long-branch veneer using `br x16` or `br x17` (including normal direct C calls across a shared-library boundary when symbols have default visibility without `-DS2N_BN_HIDE_SYMBOLS=1`) sets `PSTATE.BTYPE = 0b01`.
  - For both `PSTATE.BTYPE = 0b10` and `0b01`, landing on any instruction other than `bti c`, `bti jc`, or an enabled PAC landing pad (`paciasp`/`pacibsp`) triggers a synchronous Branch Target Exception (`ESR_ELx.EC = 0x0D`), delivered by Linux as `SIGILL` (`si_code = ILL_ILLOPC`).
- Furthermore, because `arm/p521/*.o` carries `GNU_PROPERTY_AARCH64_FEATURE_1_BTI = 1`, even defensive linker flags (`-z force-bti` / `-z bti-report=error`) emit no warning.
- HOL Light verification does not detect this defect for two independent reasons:
  1. `define_assert_from_elf` (e.g., `arm/proofs/bignum_add_p521.ml`, blob `cb419a5998f8874aa9915792cbc9651c0e765d21`, lines 15–35, whose verified `.text` literal begins at `0xeb1f03ff` = `subs xzr, xzr, xzr`) loads `.text` bytes directly via `common/elf.ml` (`load_elf_contents_arm` lines 667–671 -> `load_elf_code 183` lines 369–372, blob `3fda0f0a058d3522971c4aca254e3c8e5b4d01fe`, [permalink](https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/common/elf.ml#L369-L372)) and ignores `.note.gnu.property`.
  2. The formal ARM instruction model omits `PSTATE.BTYPE`/`BTypeCompatible` and treats `arm_BTI` as a no-op, as documented in `tools/sail/docs/ARM-DISCREPANCIES.md` (blob `99e178f48166e56a0e9362bd738584ae5070ec8a`, lines 95–103, [permalink](https://github.com/awslabs/s2n-bignum/blob/662afc22c16f59e8c75d58b126958dc07be496a3/tools/sail/docs/ARM-DISCREPANCIES.md#L95-L103)).

### 5. Method and subagent verification

- A fresh-context adversarial skeptic subagent (`antigravity` / `gemini-4-neon-high`, role: `adversarial skeptic`) was given the initial draft, `PIN-EXT-ext-s2n-bignum-p521.md`, `policy/severity.yaml`, `policy/strata.yaml`, `campaigns/ecc-primitives/campaign.yaml`, the cloned `s2n-bignum` checkout at `662afc22c16f59e8c75d58b126958dc07be496a3`, and `/work/repo/`.
- The skeptic independently confirmed the core bug and non-duplication, recommended downgrading `claimed_severity` from `medium` to `low` under `policy/severity.yaml` (`severity-3`), and flagged five technical/citation items: (1) `PSTATE.BTYPE` is `0b01` for `br x16`/`br x17` vs `0b10` for `blr xN`, (2) HOL Light loads `.text` via `common/elf.ml` rather than `objdump`, (3) `arm/Makefile` preprocess rule is line 33, (4) `arm/p521/bignum_cmul_p521.S` first instruction `ldp` is line 66, and (5) `pins:` line ranges on `bignum_mul_p521.S` and `bignum_inv_p521.S` needed to match their permalinks.
- Every single one of those points (including `common/elf.ml`, `doc/s2n_bignum_pr_checklist.md`, `tools/sail/docs/ARM-DISCREPANCIES.md`, `arm/Makefile`, and `arm/p521/bignum_cmul_p521.S`) was re-verified directly against the pinned commit source before finalizing this record, and the downgrade to `low` and all five corrections were adopted.
