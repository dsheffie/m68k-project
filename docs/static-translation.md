# Lowering m68k and RV32 to uisa

The core normally turns 68k instructions into uops as it fetches them. It can also run
[uisa](uisa/index.md), its internal instruction set, straight from memory. So the translation can be
done ahead of time, by a program that sees all of the code and has as long as it likes.

[`rvopt`](https://github.com/dsheffie/uisa/tree/main/rvopt) does that. It takes a linked RV32 or 68k program
and writes a native uisa one. We wanted to know two things:

- How good a target is uisa for a compiler?
- How much does the 68k's instruction set cost, once the same optimizer has worked on both?

On CoreMark, a 68k program translated this way takes **40% fewer cycles** than the same program running
as 68k code on the same core. Starting from RV32 instead of 68k is another 11% better.

!!! note
    These are experiments on small bare-metal programs, in simulation. A program has to run from
    start to finish on its own, without an operating system or floating point.

## How it works

<figure class="rv-fig" markdown="0">
<style>
.md-typeset .rv-fig { margin: 1.5em 0; width: 100%; display: block; overflow-x: auto; }
.rv-fig svg { width: 100%; min-width: 720px; height: auto; display: block;
  font-family: var(--md-text-font-family, sans-serif); }
.rv-fig text { fill: var(--md-default-fg-color); font-size: 12.5px; }
.rv-fig .t { font-weight: 700; font-size: 13.5px; }
.rv-fig .s { fill: var(--md-default-fg-color--light); font-size: 12px; }
.rv-fig .e { text-anchor: end; }
.rv-fig .m { text-anchor: middle; }
.rv-fig .box { fill: var(--md-code-bg-color); stroke: var(--md-default-fg-color--light); stroke-width: 1.2; }
.rv-fig .hot { stroke: var(--md-primary-fg-color); stroke-width: 2; }
.rv-fig .no2 { stroke-dasharray: 5 4; }
.rv-fig .g { fill: var(--md-primary-fg-color); }
.rv-fig .no { fill: none; stroke: var(--md-default-fg-color--lighter); }
.rv-fig .wire { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4; marker-end: url(#rv-arr); }
.rv-fig .head { fill: var(--md-default-fg-color--light); }
.md-typeset .rv-fig figcaption { max-width: none; font-style: normal; font-size: .7rem;
  color: var(--md-default-fg-color--light); text-align: left; margin-top: .6em; }
</style>
<svg viewBox="0 0 1000 964" role="img" aria-labelledby="rv-t rv-d" xmlns="http://www.w3.org/2000/svg">
<title id="rv-t">How rvopt works</title>
<desc id="rv-d">An RV32 or 68k ELF is lifted to one SSA form, run to give each function a gear, optimized with a check after every pass, and turned into uisa.</desc>
<defs><marker id="rv-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path class="head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<rect class="box" x="12" y="8" width="320" height="46" rx="6"/>
<text class="t" x="24" y="28">RV32 ELF</text>
<text class="s" x="24" y="46">big-endian RV32IM, Zba, Zbb, Zicond</text>
<rect class="box" x="352" y="8" width="320" height="46" rx="6"/>
<text class="t" x="364" y="28">68k ELF</text>
<text class="s" x="364" y="46">-m68040, integer code</text>
<path class="wire" d="M172 54V74"/>
<path class="wire" d="M512 54V74"/>
<rect class="box" x="12" y="76" width="660" height="46" rx="6"/>
<text class="t" x="24" y="96">elf.cc</text>
<text class="s" x="24" y="114">functions from the symbol table, code pointers from the relocations</text>
<path class="wire" d="M172 122V142"/>
<path class="wire" d="M512 122V142"/>
<rect class="box" x="12" y="144" width="320" height="62" rx="6"/>
<text class="t" x="24" y="164">rv64analyzer</text>
<text class="s" x="24" y="182">decodes each function; builds its control flow</text>
<text class="s" x="24" y="198">graph and SSA form</text>
<path class="wire" d="M172 206V226"/>
<path class="wire" d="M512 206V226"/>
<rect class="box" x="352" y="144" width="320" height="62" rx="6"/>
<text class="t" x="364" y="164">lift68k.cc</text>
<text class="s" x="364" y="182">its own decoder and SSA; condition codes only</text>
<text class="s" x="364" y="198">where something reads them</text>
<rect class="box hot" x="12" y="228" width="660" height="46" rx="6"/>
<text class="t" x="24" y="248">lift.cc</text>
<text class="s" x="24" y="266">one SSA form for the whole program, with calls joined to their functions; it can be run</text>
<path class="wire" d="M342 274V294"/>
<rect class="box" x="12" y="296" width="660" height="76" rx="6"/>
<text class="t" x="24" y="316">Run it, and give each function a gear</text>
<rect class="g" x="24" y="330" width="14" height="14" rx="3" fill-opacity="0.22"/>
<text class="t" x="44" y="342">Gear 0</text>
<text class="s" x="24" y="361">never ran</text>
<rect class="g" x="184" y="330" width="14" height="14" rx="3" fill-opacity="0.45"/>
<text class="t" x="204" y="342">Gear 1</text>
<text class="s" x="184" y="361">last 0.1% of work</text>
<rect class="g" x="344" y="330" width="14" height="14" rx="3" fill-opacity="0.7"/>
<text class="t" x="364" y="342">Gear 2</text>
<text class="s" x="344" y="361">next 0.9%</text>
<rect class="g" x="504" y="330" width="14" height="14" rx="3" fill-opacity="1"/>
<text class="t" x="524" y="342">Gear 3</text>
<text class="s" x="504" y="361">99% of the work</text>
<path class="wire" d="M342 372V392"/>
<rect class="box" x="12" y="394" width="660" height="318" rx="6"/>
<text class="t" x="24" y="414">Optimize: opt.cc, gf2.cc</text>
<text class="s" x="24" y="432">Folding, value numbering and known bits run after each pass.</text>
<text class="t m" x="513" y="432">0</text>
<text class="t m" x="555" y="432">1</text>
<text class="t m" x="597" y="432">2</text>
<text class="t m" x="639" y="432">3</text>
<text class="s e" x="482" y="432">gear</text>
<text x="24" y="455">Move stack slots into registers</text>
<rect class="g" x="496" y="444" width="34" height="13" rx="3" fill-opacity="0.22"/>
<rect class="g" x="538" y="444" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="444" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="444" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="477">Drop arguments and results nobody reads</text>
<rect class="g" x="496" y="466" width="34" height="13" rx="3" fill-opacity="0.22"/>
<rect class="g" x="538" y="466" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="466" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="466" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="499">Pass 68k stack arguments in registers</text>
<text class="s e" x="482" y="499">68k only</text>
<rect class="no" x="496" y="488" width="34" height="13" rx="3"/>
<rect class="g" x="538" y="488" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="488" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="488" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="521">Drop work on bits nobody reads</text>
<text class="s e" x="482" y="521">not with -g 0</text>
<rect class="g" x="496" y="510" width="34" height="13" rx="3" fill-opacity="0.22"/>
<rect class="g" x="538" y="510" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="510" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="510" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="543">Turn CRC-like bit logic into table lookups</text>
<rect class="no" x="496" y="532" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="532" width="34" height="13" rx="3"/>
<rect class="no" x="580" y="532" width="34" height="13" rx="3"/>
<rect class="g" x="622" y="532" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="565">Remove redundant loads</text>
<rect class="no" x="496" y="554" width="34" height="13" rx="3"/>
<rect class="g" x="538" y="554" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="554" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="554" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="587">Inline hot calls, then repeat most of the above</text>
<rect class="no" x="496" y="576" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="576" width="34" height="13" rx="3"/>
<rect class="no" x="580" y="576" width="34" height="13" rx="3"/>
<rect class="g" x="622" y="576" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="609">Remove redundant loads</text>
<text class="s e" x="482" y="609">twice</text>
<rect class="no" x="496" y="598" width="34" height="13" rx="3"/>
<rect class="g" x="538" y="598" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="598" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="598" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="631">Thread jumps</text>
<text class="s e" x="482" y="631">twice</text>
<rect class="no" x="496" y="620" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="620" width="34" height="13" rx="3"/>
<rect class="no" x="580" y="620" width="34" height="13" rx="3"/>
<rect class="g" x="622" y="620" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="653">Turn hard-to-predict branches into selects</text>
<text class="s e" x="482" y="653">twice</text>
<rect class="no" x="496" y="642" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="642" width="34" height="13" rx="3"/>
<rect class="no" x="580" y="642" width="34" height="13" rx="3"/>
<rect class="g" x="622" y="642" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="675">Move loop-invariant work out of loops</text>
<text class="s e" x="482" y="675">twice</text>
<rect class="no" x="496" y="664" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="664" width="34" height="13" rx="3"/>
<rect class="g" x="580" y="664" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="664" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="697">Unroll small loops</text>
<rect class="no" x="496" y="686" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="686" width="34" height="13" rx="3"/>
<rect class="no" x="580" y="686" width="34" height="13" rx="3"/>
<rect class="g" x="622" y="686" width="34" height="13" rx="3" fill-opacity="1"/>
<path class="wire" d="M342 712V732"/>
<rect class="box" x="12" y="734" width="660" height="146" rx="6"/>
<text class="t" x="24" y="754">Generate uisa: mach.cc</text>
<text x="24" y="777">Cover the work with uisa instructions</text>
<rect class="g" x="496" y="766" width="34" height="13" rx="3" fill-opacity="0.22"/>
<rect class="g" x="538" y="766" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="766" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="766" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="799">Schedule</text>
<rect class="no" x="496" y="788" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="788" width="34" height="13" rx="3"/>
<rect class="g" x="580" y="788" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="788" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="821">Fold pointer steps into loads and stores</text>
<rect class="no" x="496" y="810" width="34" height="13" rx="3"/>
<rect class="no" x="538" y="810" width="34" height="13" rx="3"/>
<rect class="g" x="580" y="810" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="810" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="843">Allocate registers across calls</text>
<rect class="g" x="496" y="832" width="34" height="13" rx="3" fill-opacity="0.22"/>
<rect class="g" x="538" y="832" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="832" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="832" width="34" height="13" rx="3" fill-opacity="1"/>
<text x="24" y="865">Lay out the code</text>
<rect class="g" x="496" y="854" width="34" height="13" rx="3" fill-opacity="0.22"/>
<rect class="g" x="538" y="854" width="34" height="13" rx="3" fill-opacity="0.45"/>
<rect class="g" x="580" y="854" width="34" height="13" rx="3" fill-opacity="0.7"/>
<rect class="g" x="622" y="854" width="34" height="13" rx="3" fill-opacity="1"/>
<path class="wire" d="M342 880V900"/>
<rect class="box" x="12" y="902" width="660" height="46" rx="6"/>
<text class="t" x="24" y="922">uisa assembly, then asm.py</text>
<text class="s" x="24" y="940">a memory image for the core, or for uiss</text>
<rect class="box hot" x="712" y="8" width="276" height="46" rx="6"/>
<text class="t" x="724" y="28">uisa.yaml</text>
<text class="s" x="724" y="46">the instruction set's specification</text>
<path class="wire" d="M862 54V74"/>
<rect class="box" x="712" y="76" width="276" height="62" rx="6"/>
<text class="t" x="724" y="96">gen_isa.py</text>
<text class="s" x="724" y="114">what each operation computes, and what</text>
<text class="s" x="724" y="130">combined instructions cover</text>
<path class="wire" d="M792 138V412"/>
<text class="s" x="802" y="354">operations</text>
<rect class="box hot" x="712" y="414" width="276" height="94" rx="6"/>
<text class="t" x="724" y="434">Check after every pass</text>
<text class="s" x="724" y="452">Run the program again. Its result and</text>
<text class="s" x="724" y="468">final data must match the original's,</text>
<text class="s" x="724" y="484">or rvopt stops. The run also updates</text>
<text class="s" x="724" y="500">the profile.</text>
<path class="wire" d="M672 444H710"/>
<path class="wire" d="M712 480H674"/>
<rect class="box" x="712" y="542" width="276" height="62" rx="6"/>
<text class="t" x="724" y="562">Too many values to keep?</text>
<text class="s" x="724" y="580">Start again from the ELF, with nothing</text>
<text class="s" x="724" y="596">inlined into that function.</text>
<path class="wire" d="M672 748H752V606"/>
<text class="s" x="762" y="714">out of registers and spill space</text>
<path class="wire" d="M988 107H996V773H674"/>
<text class="s e" x="982" y="767">patterns</text>
<rect class="box no2" x="712" y="790" width="276" height="62" rx="6"/>
<text class="t" x="724" y="810">Optional: sketch.py</text>
<text class="s" x="724" y="828">Z3 looks for shorter sequences, or</text>
<text class="s" x="724" y="844">proves there are none</text>
<path class="wire" d="M712 808H674"/>
<rect class="box" x="712" y="894" width="276" height="62" rx="6"/>
<text class="t" x="724" y="914">uiss</text>
<text class="s" x="724" y="932">runs the image on the specification's</text>
<text class="s" x="724" y="948">own semantics, for the tests</text>
<path class="wire" d="M672 925H710"/>
</svg>
<figcaption>A filled square means the pass runs on functions in that gear. The passes run from top to bottom.</figcaption>
</figure>

**Finding the functions.** `elf.cc` takes them from the symbol table, and `lift.cc` lifts them one by one. RV32
code goes through [rv64analyzer](https://github.com/dsheffie/rv64analyzer), the author's RISC-V trace and binary
analyzer, which already builds control flow graphs and SSA form. 68k code has its own
lifter. From there on both use the same passes.

**Gears.** `rvopt` runs the program first, so it knows where the time goes. The functions that do 99% of the
work get every optimization. Code that never ran gets little more than a straight translation.

**Checking.** The SSA form can be run too. After each pass the whole program runs again, and its result and
final data have to match the original's. The finished image is then run on the semantics in uisa's
specification.

**The stack stays put.** Every frame keeps the size and layout gcc gave it, because a program can
hold a pointer to anything on its stack. A stack slot only moves to a register if no pointer can
reach it.

The author suggested the gears and the fixed stack. Claude wrote `rvopt`.

## What the 68k needs

Most of the optimizer doesn't care where a program came from. Three things are only for 68k code:

- **Condition codes.** Nearly every 68k instruction sets the flags, and almost nothing reads them. They are only
  computed where something does.
- **Partial registers.** A byte or word operation keeps the rest of its register, so translated
  literally it needs a merge. One pass works out, across the whole program, which bits anything ever reads,
  and drops the merges nobody needs. This is what made 68k code fast: before it, translated
  CoreMark was barely better than the original.
- **Arguments on the stack.** When every caller of a function is known, its arguments are passed in
  registers.

## Results

Scores on the core in simulation, from gcc `-O2` programs. The gear is the highest one
allowed.

| | CoreMark, from RV32 | CoreMark, from 68k | Dhrystone, from RV32 | Dhrystone, from 68k |
|---|--:|--:|--:|--:|
| 68k code, as is | | 2.53 | | 0.91 |
| Gear 0 | 3.69 | 2.33 | 1.22 | 0.76 |
| Gear 1 | 3.72 | 3.41 | 1.22 | 1.01 |
| Gear 2 | 3.88 | 3.87 | 1.35 | 1.20 |
| Gear 3 | 4.78 | 4.24 | 1.55* | 1.31* |
| Gear 3, leaving gcc's CRC code alone | 4.24 | 4.04 | | |

CoreMark is iterations per second per MHz and Dhrystone is DMIPS per MHz. *Gear 3 inlines functions, which Dhrystone's rules don't
allow. Without inlining it scores 1.35 and 1.20, the same as gear 2.

- **The CRC code.** CoreMark computes a lot of CRCs. gcc already turns them into table lookups, but it
  reverses the bits before and after each one. `rvopt` works out that the whole sequence is linear and replaces it with
  better tables. That helps CoreMark far more than it would most programs, so both scores are in the table.
- **Straight translation isn't enough.** At gear 0, 68k code is slower than letting the core's own decoder
  do the work. The gain comes from seeing the whole program.
- **68k gets close to RV32.** With gcc's CRC code left alone, the two are within 5% on CoreMark.
- **These aren't official scores.** The runs are a few iterations long, and the profile comes from the same
  data.

Doom is a bigger test. This is three frames of its demo, in millions of cycles:

| | From RV32 | From 68k |
|---|--:|--:|
| 68k code, as is | | 33.4 |
| Gear 0 | 25.1 | 32.6 |
| Gear 1 | 25.1 | 31.6 |
| Gear 2 | 23.5 | 26.8 |
| Gear 3 | 23.0 | 26.4 |

The final memory is right at every gear. Most of the gain from 68k code comes at gear 2, and
gear 3 adds little.

### Picking the instructions

`rvopt` can choose uisa instructions in three ways, which makes it a place to try the ideas in [Finding better
uops](finding-uops.md). CoreMark at gear 3, from RV32:

| Method | CoreMark/MHz |
|---|--:|
| One instruction for each simple operation | 4.32 |
| Cover the operations with the largest instructions that fit | 4.40 |
| + pointer updates folded into loads and stores | 4.78 |
| + sequences found by sketching | 4.78 |

Sketching asks a solver for something shorter than the covering found, or a proof that there is nothing
shorter. On this program it removes 0.2% of the instructions and no cycles.

## Is uisa denser than other ISAs?

A little. uisa has shift-and-add, bit fields, compare-and-branch, and loads and stores that update their base
register. PA-RISC has most of those too, which is why it is in the table. These are instructions executed by
the same C programs at `-O2`:

| | CoreMark, LLVM | Dhrystone, LLVM | CoreMark, gcc | Dhrystone, gcc |
|---|--:|--:|--:|--:|
| **uisa** | **278,015** | **393** | | |
| AArch64 | 286,046 | 428 | 308,431 | 425 |
| RV32 with Zba, Zbb, Zicond | 301,030 | 737 | 294,894 | 469 |
| PowerPC, 32-bit | 311,692 | 617 | 311,877 | 726 |
| x32 (amd64 with 32-bit pointers) | 326,315 | 473 | 323,927 | 483 |
| amd64 | 341,740 | 475 | 341,098 | 487 |
| MIPS32r2 | 346,122 | 566 | 314,096 | 542 |
| PA-RISC 2.0, 32-bit | | | 374,873 | 572 |
| Alpha (EV67) | | | 402,601 | 648 |

CoreMark is per iteration and Dhrystone is per run. An amd64 instruction can load and compute at once, so its count isn't
like for like.

- **Everything was built the same way.** One version of LLVM (23.1.8) compiled the whole LLVM column. Neither compiler
  was allowed to turn CRCs into tables, and LLVM's loop unrolling and vectorizing were off. uisa's LLVM port is our own
  and isn't published yet.
- **We tuned only uisa.** Its port first needed 295,946 and 687 instructions, more than AArch64. We then looked at where these two
  programs lost ground and fixed it. None of the fixes looks for CoreMark or Dhrystone, but the other ISAs
  didn't get the same attention.
- **One fix is a pass of its own.** See [below](#an-aside-the-8-bit-loop-counter).
- **Compiler settings matter more than the ISA.** With its usual settings, our port needs 221,915 instructions for a
  CoreMark iteration, 20% fewer than in the table. All of that is CRC tables and unrolled loops.
- **PA-RISC pays for multiplication.** It multiplies integers in the floating-point unit, so gcc moves the
  values there and back through memory. That is about 70,000 of the 80,000 instructions it executes beyond RV32.
- **Alpha pays for small data.** Its registers are 64 bits wide and CoreMark's data is mostly 16. Instructions that only
  widen or trim values (`zapnot` and `sextw`) are 12% of the total, and separate compares before branches are
  another 7%.
- **AArch64's load and store pairs hardly matter here.** They are under 0.5% of its CoreMark instructions. Its
  multiply-add, which uisa doesn't have, is about 2%.
- **Dhrystone mostly measures copying.** Our simple library copies strings a byte at a time. What a compiler
  makes of that, and of a 48-byte structure copy, decides the score. Copying the structure inline
  instead of calling the library was most of uisa's gain.
- **gcc versions differ a little:** 15.2 for RV32, 14.2 for MIPS, and 16.2 for the rest.

Code size at `-Os`, in bytes:

| | CoreMark, LLVM | Dhrystone, LLVM | CoreMark, gcc | Dhrystone, gcc |
|---|--:|--:|--:|--:|
| RV32 with compressed instructions | | | 4,730 | 2,170 |
| amd64 | 5,364 | 2,282 | 4,801 | 2,071 |
| AArch64 | 6,108 | 2,396 | 5,692 | 2,148 |
| **uisa** | **6,712** | **2,560** | | |
| RV32 | 7,114 | 2,900 | 6,536 | 2,656 |
| MIPS32r2 | 7,560 | 2,648 | 6,612 | 2,364 |
| PowerPC, 32-bit | 7,680 | 2,780 | 6,152 | 2,612 |
| PA-RISC 2.0 | | | 6,832 | 2,452 |
| Alpha (EV67) | | | 8,092 | 3,560 |

### An aside: the 8-bit loop counter

CoreMark's CRC loop runs eight times and counts with an 8-bit variable. Without the fix, LLVM spends these three
uisa instructions on the counter, where `x13` holds 7:

```
mv    x15, x14       # keep the old i
addi  x14, x15, 1    # i + 1
b.ltu x15, x13, top  # was the old i below 7?
```

The old and new values of `i` are live at the same time, so they need two registers and a move. Asking whether
the *new* value is below 8 is the same question, and then one register is enough:

```
addi  x14, x14, 1
b.ltu x14, x13, top  # x13 is now 8
```

AArch64 never has this problem. It compares before it adds, and the answer waits in the flags. But that compare is an
instruction of its own, so its loop ends in three instructions and ours now ends in two. gcc sidesteps it on MIPS and
Alpha by counting down to zero.

LLVM knows the trick too. Its loop strength reduction pass rewrites the test for this very reason. But it only considers
counters as wide as a native register, so it passes over this one, and RISC-V gets the same
extra move. Declare the counter as an `int` and RISC-V's move is gone. A later pass does widen the
counter to 32 bits, but by then loop strength reduction has already run.

So Claude added a small custom pass that runs after the widening. The catch is overflow. If `i` could be the largest
32-bit number, `i + 1` would wrap to 0 and the new test would give the wrong answer. LLVM marks the add as one that
doesn't overflow, and Claude's first version trusted that. It was a mistake: the mark allows an
overflow as long as nobody uses the result, and the new test uses it. The final version asks LLVM's
scalar evolution analysis for the range of `i`, and leaves the loop alone unless that proves the add can't
wrap. Here it's 0 to 7.

This saves one instruction per bit of CRC, 4,672 in each CoreMark iteration. That is more than half of uisa's lead over
AArch64.

## What it can't do

- Programs need their symbols and relocations, since that is how `rvopt` finds functions and tells pointers from
  numbers.
- No floating point, `longjmp`, interrupts or devices.
- It refuses a program it can't follow, and says why. 68k code it can't translate becomes a stop, which only
  matters if the program gets there.

The [README](https://github.com/dsheffie/uisa/blob/main/rvopt/README.md) has the details, and how to run it.
