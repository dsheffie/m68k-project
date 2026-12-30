# q800sim

A functional Macintosh Quadra 800 (68040) full-system simulator: a plain,
readable 68040 interpreter meant to be the golden reference for the uisa
micro-engine and its RTL, plus the Quadra 800 machine around it. The address
map and device behavior follow QEMU's `q800` machine, so runs can be diffed
against `qemu-system-m68k -M q800`. The memory map and the SCSI, serial and 6522
models are ported from QEMU's MIT-licensed sources.

## What it models

- **CPU:** the 68040 integer instruction set, the 68040 MMU (table walk,
  transparent translation, PTEST), exceptions with 68040 frames, interrupts,
  STOP, trace.
- **FPU:** the operations the core runs natively, in 80-bit
  extended precision with the 68881's NaN and underflow rules. The rest
  (transcendentals, packed decimal) trap to the system's software, as on a real
  68040, so the core and the simulator agree. This is the reference for uisa's
  FP extension.
- **Machine:** RAM, ROM, VIA1/VIA2 with ADB, the DAFB video, the ASC sound chip,
  the SCC console, the 53C96 ESP SCSI controller with disk and CD-ROM targets,
  SONIC Ethernet with a user-mode NAT backend, direct Linux boot, checkpoints.

It boots Mac OS 7.5.3 and A/UX 3.0.1 from the Quadra 800's ROM, and Linux.

![The Finder, with the Mac OS 7.5.3 CD open](img/macos-sim-finder.png){ width="640" }

![Speedometer's hardware window, reporting an MC68040 with its FPU and MMU](img/macos-sim-hardware.png){ width="640" }

## Two execution engines

`--engine interp` (the default) runs the 68040 interpreter.
`--engine uisa` runs guest instructions as uisa code instead: the PLA
micro-op flows, the MOVEM sequencer and millicode, from a uisa checkout.
uisa's loads go through the simulator's MMU and bus, and its exceptions are
taken in uisa millicode. FPU instructions still run on the interpreter in this
mode.

`--uisa-check` checks every instruction uisa runs against the interpreter
before committing it (registers, SR, PC, control registers and the bytes
stored), so a full OS boot doubles as a uisa co-simulation. About 20
billion instructions of SimCity 2000 under Mac OS, checked in eight stretches,
gave no mismatches.

Source: [github.com/dsheffie/q800sim](https://github.com/dsheffie/q800sim).
