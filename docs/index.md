# Project m68k

**Can modern computer science ideas make CISC easier to build?** The big ideas:

- **Write the microcode in C.** All of the core's [millicode](uisa/ucc.md) is compiled, and the compiler
  can tell whether a routine fits in the registers before it ever runs.
- **Write the mapping down as data.** One [specification](uisa/flows.md) says which internal operations (uops)
  each 68k instruction becomes. The decode tables and a software model are generated from it.
- **Prove the mapping.** The common instructions are [checked by a solver](formal-spec/pla.md) against Boyer and Yu's
  formal model of the 68020.
- **Let a solver look for better hardware.** [Sketching](finding-uops.md) helps work out which uops the core
  should have, and which instructions can't be made any shorter.

It began with the first of these: if the compiler allocates registers in SSA, so that
["fits without spilling" is a static check](uisa/ucc.md#the-idea-allocate-in-ssa-so-fits-without-spilling-is-a-static-check), can a high-level language be
used to write the millicode for a machine with a complex ISA?

Millicode has no stack, so it has nowhere to spill a register. A routine either fits in the
registers or it can't be used, and the compiler has to be able to tell which. The 68k is the
complex ISA we are trying it on, and the rest of the project is there to test it on real
software.

## Extending an idea from Berkeley

Berkeley's [agile approach to building RISC-V processors](https://people.eecs.berkeley.edu/~krste/papers/agile-ieeemicro2016.pdf)
(Lee et al., IEEE Micro, 2016) showed that a small team can build real processors by
borrowing from modern software: working prototypes from the start, and better tools and
generators over polishing one design by hand. It did that with a simple ISA, RISC-V.

This project takes the same idea a step further, to a complex ISA. There, much of the work is
in the instructions themselves, so that is where the tools go:

| | Berkeley's agile approach | What this project adds |
|---|---|---|
| ISA | RISC-V, whose base has fewer than 50 user-level instructions | The 68k, with the software that already exists for it |
| Tools and generators | For the hardware: cores, caches, interconnect | For the instructions: all of the millicode, from C, and the decode tables, from a specification |
| Checking | Running real software on FPGA prototypes | Also a static check that millicode fits in the registers, and proofs of the common instructions |

An instruction that becomes millicode is a program, so it can be [compiled](uisa/ucc.md), run
in a simulator and tested like one. The common instructions are short uop sequences from the
specification, which can be [proved correct](formal-spec/pla.md) one at a time.

The best example is how we look for better uops. We draw what one uop can do as a circuit, leave
its control bits blank, and let a solver fill them in until the circuit does exactly what a 68k
instruction does. That is [sketching](finding-uops.md), which also started at Berkeley, as Armando
Solar-Lezama's work on [program synthesis](https://doi.org/10.1145/1168857.1168907). So one Berkeley idea is doing the work inside another. It
proved 237 of 246 common instruction forms to be as short as our model of the hardware allows, and
found a uop we had missed. (The closest work on hardware is SKETCHILOG, from EPFL.)

What makes this possible is the mapping from 68k instructions to uops. It's written down as
data, both sides have a precise meaning, and each entry can be proved,
[searched for](finding-uops.md) or compiled on its own. The design space is huge, and it can be
explored at least as freely as a RISC design's, because no operating system, compiler or program
ever sees the uops. They can change from one build to the next, and existing 68k programs get
the benefit unmodified.

## The machine

The result is a 68040-compatible out-of-order core, derived from superdupersparc, for running
68040 operating systems. The core executes only a micro-op ISA, **uisa**; 68k
instructions reach it two ways:

- **PLA path.** Common 68k instructions are length-decoded in hardware and
  translated by PLAs directly into internal uops.
- **Millicode path.** Everything else (bitfields, exceptions, MMU and cache
  control, the rarer floating point) jumps to millicode: ordinary uisa code in
  an on-chip ROM, written in a C subset compiled by our own
  compiler, `ucc`.

The millicode path is the experiment. The [front end](front-end.md) is infrastructure for
testing it, in an area where the author has little to no experience or interest.

On a NeXTSTEP 2.2 boot to the desktop, about 95% of executed 68k instructions
take the PLA path (see [PLA flow coverage](uisa/flows.md)).

The core runs on an FPGA at 100 MHz as a Quadra 800, [wombat33](wombat33.md),
which boots Mac OS 7.5.3 and Linux:

[![Speedometer running under Mac OS 7.5.3 on the FPGA](img/macos-card-speedometer.png){ width="480" }](wombat33.md)

## Status

| State | What |
|---|---|
| Runs on the FPGA | Mac OS 7.5.3 and Linux 6.6 |
| Runs in simulation only | A/UX 3.0.1, in [q800sim](q800sim.md) |
| Not running yet | NeXTSTEP, which needs a NeXT machine built around the core; Ethernet on the FPGA |
| Missing from the core | FPU exception traps (vectors 48 to 54) |

## Performance

[Speedometer](wombat33.md) 4.02 on AWS F2 FPGA cards, both designs at 100 MHz.
Ratings are relative to a Quadra 605, which is 1.0:

| Rating | m68k core, Mac OS 7.5.3 | PowerPC core |
|---|--:|--:|
| CPU | 4.83 | 5.46 |
| Math | 51.94 | not recorded |
| Graphics | 1.03 | not comparable |
| Disk | 2.01 | 2.89 |
| Overall (PR) | 2.10 | not recorded |

- The PowerPC core is our other Macintosh design, a Power Mac 8600-class
  machine. Its CPU test is native PowerPC code; the same test here is 68k code.
- A Quadra 605 has no FPU, which helps explain the high Math rating.
- The disks are image files on the host computer, so Disk depends on it too.

Bare-metal benchmarks, in cycle-accurate simulation of the RTL (gcc 16.2, no FPU
code):

| Benchmark | Per MHz | At 100 MHz |
|---|--:|--:|
| CoreMark, `-O3` | 2.55 | 255 |
| CoreMark, `-O2` | 2.51 | 251 |
| Dhrystone 2.1, `-O2` | 0.91 DMIPS | 91 DMIPS |

The simulated CoreMark runs are a few iterations long, not the ten seconds its
rules ask for. They include the [newest uops](finding-uops.md), which the FPGA card
has not run yet.

## The design in numbers

| Feature | This core |
|---|---|
| Clock | 100 MHz on the F2 card; test routes for a smaller FPGA reach 104 to 115 MHz |
| Pipeline | 18 stages from fetch to store; one 68k instruction decoded and two uops renamed a cycle |
| Reorder buffer | 16 uops, retiring two a cycle |
| Registers | 256 integer, 64 floating-point (80-bit) |
| L1 caches | 64 KB data, non-blocking; 4 KB instruction, 4-way |
| L2 cache | 512 KB, inclusive |
| Address translation | 16-entry instruction and data ATCs, 256-entry second level, hardware table walker |
| Decode | 62,446 of 65,536 opwords translated by the PLA; 8,192 words of millicode for the rest |
| Core size | 141,000 LUTs, 50,000 flip-flops, 264 36 Kb block RAMs, 4 UltraRAMs, 26 DSPs |
| of which [the front end](front-end.md) | 91,000 LUTs |

Sizes are for the core and its caches with a 256 KB L2, placed and routed for a
Zynq UltraScale+ ZU7EV. [The core](core.md) has the block diagram.

## The pieces

| Component | What it is | Docs |
|---|---|---|
| [uisa](uisa/index.md) | The micro-op ISA, defined in one YAML file; generators for the decoder, ISS, assembler and manual; the 68040 translation (PLA flows); millicode; the ucc compiler | [Manual (PDF)](uisa/uisa.pdf){ .md-button .md-button--primary } [Reference (web)](uisa/reference.md){ .md-button } |
| [The core](core.md) | The out-of-order RTL core that executes uisa | [Overview](core.md) |
| [The front end](front-end.md) | The part of the core that finds 68k instructions and turns them into uops; two thirds of its area | [Overview](front-end.md) |
| [wombat33](wombat33.md) | A Quadra 800 around the core, on an AWS F2 FPGA; runs Mac OS and Linux | [Overview](wombat33.md) |
| [q800sim](q800sim.md) | A functional Quadra 800 (68040) full-system simulator; the golden reference for uisa and the RTL, and a host for running uisa on real software | [Overview](q800sim.md) |
| [Formal spec](formal-spec/index.md) | Boyer and Yu's MC68020 specification in Nqthm, lifted to SMT-LIB, and used to prove one instruction at a time that its uops do what the spec says; found two bugs so far | [Overview](formal-spec/index.md) |
| [Finding better uops](finding-uops.md) | Using the formal spec to work out which micro-ops the core should have: covering, matching and a solver, with measured results | [Overview](finding-uops.md) |
| [Lowering m68k and RV32 to uisa](static-translation.md) | Translating whole programs to native uisa ahead of time with `rvopt`: how it works, what it gains, and how dense uisa is next to other ISAs | [Overview](static-translation.md) |

## Acknowledgments

The core's [front end](front-end.md) is Henry Wong's design, from his thesis on an x86
soft processor, retargeted to the 68k and a narrower decode. The core's
[banked register file](core.md#the-register-file) is an idea from the same thesis.

The project stands on other people's work too: QEMU's Quadra 800, Previous, WinUAE,
MAME, Boyer and Yu's MC68020 specification, Berkeley SoftFloat and more. Each
repository's README names the people.

## Source

- uisa: [github.com/dsheffie/uisa](https://github.com/dsheffie/uisa)
- Formal spec: [github.com/dsheffie/m68k-formal-spec](https://github.com/dsheffie/m68k-formal-spec)
- q800sim: [github.com/dsheffie/q800sim](https://github.com/dsheffie/q800sim)
- The core: [github.com/dsheffie/m68k](https://github.com/dsheffie/m68k)
- wombat33: [github.com/dsheffie/wombat33](https://github.com/dsheffie/wombat33)
