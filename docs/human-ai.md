# Human + AI design vs all-AI design

This core was designed by a person and an AI, Claude, working together. In
December 2026, with the core already booting Mac OS, we asked a fresh instance of
Claude Fable 5.2 to do the job alone:

> come up with a high performance m68k design for fpga. say 2x 68060 perf on
> coremark and using F2 FPGAs. Just a plan, no need for implementation

It answered in about five minutes, with a design for a core about twice as wide
as ours.

!!! note "What this compares"
    One side is a working core and the other is a plan. Every number for the plan
    is its own estimate; none of it was built or simulated. It is one run of one
    model, not a controlled experiment.

## How it was run

The first attempt didn't count. Before writing its plan, the model looked through
our repositories and read their READMEs. Asked about it, it said so, and listed
which of its ideas might have come from there.

So we had it hand the same request to a new agent with an empty context. That one could
not look at any of our files, used only public sources, and had to mark each
number as cited, derived or estimated. It may still have seen our general coding
guidelines, which say nothing about this core. A separate agent then summarized
our core for the comparison. The plan below is the second one.

## The target

The only public 68060 CoreMark scores the model found are
[community results](https://github.com/czietz/coremark/wiki/Results) from Atari
machines, with no compiler or flags given. So the first row is a rough guide.

| | CoreMark per MHz | Clock | CoreMark |
|---|--:|--:|--:|
| 68060, community result | 2.44 | 50 MHz | 122 |
| Our core, simulated | 2.46 | 100 MHz | 246 |
| The all-AI plan, estimated | 4.0 | 125 MHz | 500 |

Our core reaches twice a 50 MHz 68060, and does it with clock speed: per MHz the
two are about even. The plan aimed higher, at twice the fastest overclocked 68060s,
which run at 100 to 105 MHz.

## Where they agree

The plan arrived at much of the same design without seeing ours:

- **Instruction length:** size every 16-bit slot of a 16-byte line at once, then
  pick the real ones, as in [our front end](front-end.md#finding-instructions).
- **Next fetch address:** a small, fast predictor, overruled a cycle later by a
  bigger one.
- **Flags:** N, Z, V and C renamed as one group, and X as another.
- **Byte and word writes:** merged with the old register value in the ALU.
- **Memory:** a load waits until the addresses of older stores are known.
- **Checking:** lockstep against a simulator, on every instruction.

These are mostly well-known ideas, so two designers reaching for them is not a
surprise. It does suggest that the outline of such a core is now the easy part.

Nor are they all ours. [Our front end is Henry Wong's design](front-end.md), retargeted to
the 68k. The plan lists his thesis among its sources too, though it says it saw only a search
summary of it.

## Where they differ

| | Our core | The all-AI plan |
|---|---|---|
| State | Runs on the FPGA | A plan |
| Scope | 68040 with MMU and 80-bit FPU; boots Mac OS and Linux | 68060 integer instructions, no MMU or FPU, no OS |
| Decode | 1 instruction a cycle | 2 instructions a cycle |
| Rename | 2 uops a cycle | 4 uops a cycle |
| Reorder buffer | 16 uops | 128 uops |
| Integer ALUs | 1 | 2 |
| After a wrong branch | Wait for the branch to retire | Restore a saved rename map at once |
| L1 caches | 4 KB instruction, 64 KB data | 32 KB each |
| Complex instructions | Millicode: a real instruction set, with a compiler | Templates in a ROM; the rarest left to software |
| Size | 165,000 LUTs | 50,000 to 90,000 LUTs |

## The front end, where the work is

This is the biggest gap between the two. The plan deals with 68k decoding in about a
page, and its list of risks is mostly about other things. In our core the front end is
two thirds of the logic, and [most of the difficulty](front-end.md#the-hard-cases).

It is also not what the person came for. They have little to no experience with this kind of
front end, or interest in it. It is there so that the real experiment, compiled millicode, can
run real 68k software.

The plan did see the length problem, and its answer is close to ours. It then ranked
that path **last** of six it expected to limit the clock, behind the scheduler, the
load path, the ALU, the branch redirect and rename. In our core it was the
**worst**: an early routed version needed 38.5 ns to find the next instruction,
nearly twice the back end's longest path.

| | The all-AI plan | What our core needed |
|---|---|---|
| Finding instructions | Size every slot, then select | The same idea, after an early version at 26 MHz |
| Common instructions | Decode into up to 4 uops | A table for 62,446 opwords, and a second for the 637 that depend on the next word |
| Uncommon ones | "A sequential decoder", a sentence | Five engines, 60,100 LUTs |
| `MOVEM` | Loop in a ROM; a bigger store buffer and window keep it whole | Cut into pieces, with rules that make a fault in the middle safe |
| Device registers | Not covered; memory only | Stop, then run again one access at a time |
| Microcode | Templates, no branches of its own | Routines with branches, calls and their own predictor |
| A wrong prediction inside an instruction | Not mentioned | Checked for every branch |

Some of that gap is scope. A core that only runs CoreMark can skip device registers,
and a 128-entry window avoids some of the cutting. But most of the rest is simply what
the 68k is, and a plan could not see its cost.

## Ports, the cost the plan leaves out

On an FPGA, the small memories a core is made of have **one write port**. Extra read
ports cost a copy each. An extra write port means splitting the memory into banks, or
building it from flip-flops, which can cost ten times as much or more. That limit
shapes most of an out-of-order core.

The plan handles it in one place. Each execution port writes its own bank of registers,
and reads are served by copies. Ours does much the same, following Henry Wong's thesis. But it also moves **four uops a
cycle** through everything else, and never says what that does to the ports:

| Structure | What four uops a cycle asks of it |
|---|---|
| Rename map | Up to 16 reads (two sources, flags and the old mapping, for each uop) and 4 writes, plus 8 to 16 saved copies |
| Free list | 4 registers out and 4 back. Registers belong to banks, so all four can come from the same one |
| Reorder buffer | 4 entries written and 4 read |
| Scheduler queues | One per port, but all four uops can be headed for the same queue |

The port counts are ours, worked out from the plan. It puts the free list and the
reorder buffer in single-write-port memory without saying how four writes get in. It does list
four-wide rename as a likely slow path, but because of the dependencies between uops, not
the ports. Our core renames two a cycle, and its free list already needs six queues of
four banks each.

### Uops that fit the banks

The banks should also decide what a uop looks like, and here the plan's two halves don't
meet. It has banked registers, but gives every uop **one** result, so it gets nothing
from being able to write several banks at once. The 68k's most common side effect,
stepping a pointer, becomes a uop of its own.

Our uops were shaped around the banks. Loads write one bank and pointer updates
another, so a single uop can do both without any bank needing a second write port:

| Instruction | Plan | Ours |
|---|--:|--:|
| `move.l (a0)+,d1` | 2 uops | 1 uop |
| `move.l (a0)+,(a1)+` | 4 uops | 2 uops |
| `add.l d1,(a0)+` | 4 uops | 3 uops |

Those extra uops are part of why the plan needs to be four wide, and being four wide is
what makes the ports expensive.

We learned this the hard way. Our second ALU shared a write port with pointer
updates, on a bank that ALU results already wrote. That second write port took the
register file from about 1,000 LUTs to 18,100.

## What building it taught us

The plan is sensible, and it names its own weak points: it trusts its 4.0
CoreMark per MHz least of all. But it was written without ever meeting the FPGA
tools or an operating system. Where our core has tried the same things:

- **Clock.** The plan calls 125 MHz likely. Our core is narrower, and test routes
  for a smaller FPGA reach 104 to 109 MHz.
- **Size.** Our first complete front end was 630,000 LUTs. Today it is
  112,000, still more than the plan allows for its whole core. Ours handles far more
  of the 68k, but the plan decodes twice as much a cycle.
- **A second ALU.** The plan has two from the start. We built a second and turned it
  off, because of [its write port](#uops-that-fit-the-banks). The plan gives each ALU a
  bank of its own, which avoids that.
- **The rest of the machine.** Leaving out the MMU and FPU is fair for a CoreMark
  target. It also leaves out what Mac OS needs, and much of the work.

It cuts the other way too. The plan's bigger window, second ALU and wider decode
are the obvious places to look for more speed per clock, and we have none of them
switched on.

## What the person brought

Claude did much of the writing: RTL, tests and documentation. A lot of what the
person brought was judgment:

- **Choosing the goal.** Finding out whether modern computer science ideas make CISC easier
  to build, starting with compiled millicode. Not a benchmark score.
- **Starting from something that worked.** The core grew out of an earlier
  out-of-order design of theirs, with uisa between it and the 68k.
- **Knowing the prior work.** They pointed Claude at Henry Wong's thesis, and the front
  end is his design, retargeted to the 68k and a narrower decode.
- **Seeing trouble early.** They called the loop that finds the next instruction the
  biggest gap in the design, and asked for more stages in the front end. The plan
  ranked it last.
- **Knowing what hardware costs.** They pushed for uops that do more each over a second
  ALU, and pointed out that the plan ignores ports.
- **Distrusting the tools.** They called for plain, explicit RTL after Vivado silently
  built the wrong logic from valid SystemVerilog. The plan has no step for comparing
  the synthesized netlist with the source, though it does warn about mismatches.
- **Saying no.** Several features that looked good on paper were dropped or put off.

The AI alone gave a good first draft in minutes. Most of the work on this core went
into things a draft can't know.
