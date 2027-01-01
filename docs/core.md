# The core

The out-of-order core that runs uisa is derived from superdupersparc, an
out-of-order SPARC V8 core (itself forked from r9999). It is a 32-bit
renamed machine with flags, and it executes only the
[uisa micro-op ISA](uisa/index.md): its ALU (`uisa_alu.sv`), guest-semantic
ops (`uisa_gop.sv`) and uisa decoder are built from the tables uisa generates
from `spec/uisa.yaml`. The FPU computes in the 68881's 80-bit extended format,
and uisa's FP extension is its operations.

All of it is RTL, front end included, and it runs on an FPGA at 100 MHz in
[wombat33](wombat33.md), a Quadra 800.

The PLA translation of common 68k instructions and the millicode for the
rest are documented in the [uisa reference](uisa/reference.md).

## The pipeline

<figure class="core-fig" markdown="0">
<style>
.md-typeset .core-fig { margin: 1.5em 0; width: 100%; display: block; overflow-x: auto; }
.core-fig svg { width: 100%; min-width: 760px; height: auto; display: block;
  font-family: var(--md-text-font-family, sans-serif); }
.core-fig text { fill: var(--md-default-fg-color); font-size: 12px; text-anchor: middle; }
.core-fig .t { font-weight: 700; font-size: 13px; }
.core-fig .s { fill: var(--md-default-fg-color--light); font-size: 11.5px; }
.core-fig .g { font-weight: 700; font-size: 12.5px; }
.core-fig .n { fill: var(--md-default-fg-color--light); }
.core-fig .box { fill: var(--md-code-bg-color); stroke: var(--md-default-fg-color--light); stroke-width: 1.2; }
.core-fig .stage { fill: none; stroke: var(--md-primary-fg-color); stroke-width: 1; opacity: .4; }
.core-fig .wire { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4;
  marker-end: url(#core-arr); }
.core-fig .dash { stroke-dasharray: 4 3; }
.core-fig .bus { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4; }
.core-fig .head { fill: var(--md-default-fg-color--light); }
.md-typeset .core-fig figcaption { max-width: none; font-style: normal; font-size: .7rem;
  color: var(--md-default-fg-color--light); text-align: left; margin-top: .6em; }
</style>
<svg viewBox="0 0 1000 1266" role="img" aria-labelledby="core-fig-title core-fig-desc" xmlns="http://www.w3.org/2000/svg">
<title id="core-fig-title">The core's pipeline in 68k mode</title>
<desc id="core-fig-desc">One row per pipeline stage: two fetch, two length, two align and four decode stages, then rename, queue, schedule, three execute stages, commit and store. The units are drawn in the stages they occupy.</desc>
<defs><marker id="core-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path class="head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<path class="stage" d="M104,34 H980"/>
<text class="n" x="92" y="70">1</text>
<path class="stage" d="M104,98 H980"/>
<text class="n" x="92" y="154">2</text>
<path class="stage" d="M104,202 H980"/>
<text class="n" x="92" y="230">1</text>
<path class="stage" d="M104,250 H980"/>
<text class="n" x="92" y="278">2</text>
<path class="stage" d="M104,298 H980"/>
<text class="n" x="92" y="334">1</text>
<path class="stage" d="M104,362 H980"/>
<text class="n" x="92" y="390">2</text>
<path class="stage" d="M104,410 H980"/>
<text class="n" x="92" y="446">1</text>
<path class="stage" d="M104,474 H980"/>
<text class="n" x="92" y="502">2</text>
<path class="stage" d="M104,522 H980"/>
<text class="n" x="92" y="555">3</text>
<path class="stage" d="M104,580 H980"/>
<text class="n" x="92" y="613">4</text>
<path class="stage" d="M104,638 H980"/>
<path class="stage" d="M104,704 H980"/>
<path class="stage" d="M104,766 H980"/>
<path class="stage" d="M104,894 H980"/>
<text class="n" x="92" y="929">1</text>
<path class="stage" d="M104,956 H980"/>
<text class="n" x="92" y="993">2</text>
<path class="stage" d="M104,1022 H980"/>
<text class="n" x="92" y="1055">3</text>
<path class="stage" d="M104,1080 H980"/>
<path class="stage" d="M104,1136 H980"/>
<path class="stage" d="M104,1190 H980"/>
<text class="g" transform="translate(66,118) rotate(-90)">Fetch</text>
<text class="g" transform="translate(66,250) rotate(-90)">Length</text>
<text class="g" transform="translate(66,354) rotate(-90)">Align</text>
<text class="g" transform="translate(66,524) rotate(-90)">Decode</text>
<text class="g" x="60" y="675">Rename</text>
<text class="g" x="60" y="739">Queue</text>
<text class="g" x="60" y="834">Schedule</text>
<text class="g" transform="translate(66,987) rotate(-90)">Execute</text>
<text class="g" x="60" y="1112">Commit</text>
<text class="g" x="60" y="1167">Store</text>
<rect class="box" x="124" y="42" width="186" height="102" rx="5"/>
<text class="t" x="217" y="75.5">BTB, TAGE, indirect</text>
<text class="s" x="217" y="90.5">BTB 256 × 4 ways</text>
<text class="s" x="217" y="105.5">one tagged table on a base</text>
<text class="s" x="217" y="120.5">return stack 8</text>
<rect class="box" x="340" y="42" width="150" height="102" rx="5"/>
<text class="t" x="415" y="90.5">L1I · 4 KB</text>
<text class="s" x="415" y="105.5">4-way, 16 B lines</text>
<rect class="box" x="500" y="104" width="130" height="40" rx="5"/>
<text class="t" x="565" y="129">ITLB · 16</text>
<rect class="box" x="660" y="44" width="206" height="44" rx="5"/>
<text class="t" x="763" y="63.5">Fast predictor · 512</text>
<text class="s" x="763" y="78.5">next fetch pc, each cycle</text>
<path class="wire" d="M866,66 H884 V16 H415 V40"/>
<path class="bus" d="M217,42 V16 H415"/>
<text class="s" x="224" y="12" style="text-anchor:start">overrides, a cycle later</text>
<rect class="box" x="340" y="156" width="290" height="36" rx="5"/>
<text class="t" x="485" y="179">Block queue · 8 × 16 B</text>
<path class="wire" d="M415,144 V154"/>
<path class="wire" d="M565,144 V154"/>
<rect class="box" x="340" y="210" width="290" height="32" rx="5"/>
<text class="t" x="485" y="231">8 length decoders, one per parcel</text>
<path class="wire" d="M485,192 V208"/>
<rect class="box" x="340" y="258" width="290" height="32" rx="5"/>
<text class="t" x="485" y="279">8 lengths, 8 next-instruction pointers</text>
<path class="wire" d="M485,242 V256"/>
<rect class="box" x="340" y="306" width="136" height="48" rx="5"/>
<text class="t" x="408" y="327.5">Pointer</text>
<text class="s" x="408" y="342.5">next instruction</text>
<rect class="box" x="494" y="306" width="136" height="48" rx="5"/>
<text class="t" x="562" y="327.5">22-byte window</text>
<text class="s" x="562" y="342.5">opword map read</text>
<path class="wire" d="M408,290 V304"/>
<path class="wire" d="M476,330 H492"/>
<path class="wire" d="M360,354 V359 H326 V330 H338"/>
<path class="wire dash" d="M630,174 H650 V330 H632"/>
<text class="s" x="658" y="246" style="text-anchor:start">after a redirect: straight</text>
<text class="s" x="658" y="261" style="text-anchor:start">from the decode pc</text>
<rect class="box" x="340" y="370" width="290" height="32" rx="5"/>
<text class="t" x="485" y="391">Window queue · 4 instructions</text>
<path class="wire" d="M562,354 V368"/>
<rect class="box" x="340" y="418" width="290" height="48" rx="5"/>
<text class="t" x="485" y="439.5">Class, route, branch check</text>
<text class="s" x="485" y="454.5">1 instruction / cycle</text>
<path class="wire" d="M485,402 V416"/>
<path class="wire dash" d="M340,442 H217 V146"/>
<text class="s" x="211" y="260" style="text-anchor:end">refetch when a</text>
<text class="s" x="211" y="275" style="text-anchor:end">branch was missed</text>
<rect class="box" x="672" y="418" width="204" height="96" rx="5"/>
<text class="t" x="774" y="448.5">Slow path (more cycles)</text>
<text class="s" x="774" y="463.5">long flows, MOVEM</text>
<text class="s" x="774" y="478.5">millicode: 8K-word ROM</text>
<text class="s" x="774" y="493.5">with its own predictors</text>
<path class="wire" d="M630,442 H670"/>
<rect class="box" x="340" y="482" width="290" height="32" rx="5"/>
<text class="t" x="485" y="503">Pipeline register</text>
<path class="wire" d="M485,466 V480"/>
<path class="wire" d="M672,498 H632"/>
<rect class="box" x="340" y="529" width="290" height="44" rx="5"/>
<text class="t" x="485" y="548.5">Raw instruction queue · 4</text>
<text class="s" x="485" y="563.5">PLA row read: 1,494 templates, 3,515 rows</text>
<path class="wire" d="M485,514 V527"/>
<rect class="box" x="340" y="587" width="290" height="44" rx="5"/>
<text class="t" x="485" y="606.5">Fill in registers and immediates</text>
<text class="s" x="485" y="621.5">2 uops / cycle</text>
<path class="wire" d="M485,573 V585"/>
<rect class="box" x="340" y="647" width="290" height="48" rx="5"/>
<text class="t" x="485" y="668.5">Decode queue · 8 → rename, 2 / cycle</text>
<text class="s" x="485" y="683.5">NZVC and X renamed apart; 6 free lists</text>
<path class="wire" d="M485,631 V645"/>
<path class="bus" d="M485,695 V704"/>
<path class="bus" d="M228,704 H774"/>
<path class="wire" d="M228,704 V712"/>
<path class="wire" d="M500,704 V712"/>
<path class="wire" d="M774,704 V712"/>
<rect class="box" x="128" y="714" width="200" height="42" rx="5"/>
<text class="t" x="228" y="740">Integer queue · 8</text>
<rect class="box" x="380" y="714" width="240" height="42" rx="5"/>
<text class="t" x="500" y="740">Memory queue · 4</text>
<rect class="box" x="672" y="714" width="204" height="42" rx="5"/>
<text class="t" x="774" y="732.5">FP queue · 8</text>
<text class="s" x="774" y="747.5">in order; reads the FP registers</text>
<rect class="box" x="128" y="774" width="200" height="42" rx="5"/>
<text class="t" x="228" y="800">ALU scheduler · 4</text>
<rect class="box" x="380" y="774" width="240" height="42" rx="5"/>
<text class="t" x="500" y="792.5">Load/store unit · 6</text>
<text class="s" x="500" y="807.5">picks 1 / cycle</text>
<path class="wire" d="M228,756 V772"/>
<path class="wire" d="M500,756 V772"/>
<path class="wire" d="M774,756 V772"/>
<rect class="box" x="128" y="832" width="492" height="50" rx="5"/>
<text class="t" x="374" y="850">Integer registers · 256, 5 read, 3 write</text>
<path class="bus" d="M128,858 H620 M290,858 V882 M470,858 V882"/>
<text class="s" x="209" y="874">ALU bank 128</text>
<text class="s" x="380" y="874">load bank 96</text>
<text class="s" x="545" y="874">address bank 32</text>
<path class="wire" d="M228,816 V830"/>
<path class="wire" d="M500,816 V830"/>
<rect class="box" x="128" y="902" width="62" height="46" rx="5"/>
<text class="t" x="159" y="922.5">ALU</text>
<text class="s" x="159" y="937.5">branch</text>
<rect class="box" x="197" y="902" width="62" height="170" rx="5"/>
<text class="t" x="228" y="984.5">MUL</text>
<text class="s" x="228" y="999.5">3 cycles</text>
<rect class="box" x="266" y="902" width="62" height="170" rx="5"/>
<text class="t" x="297" y="984.5">DIV</text>
<text class="s" x="297" y="999.5">≤ 34 cyc</text>
<path class="wire" d="M159,882 V900"/>
<path class="wire" d="M228,882 V900"/>
<path class="wire" d="M297,882 V900"/>
<rect class="box" x="380" y="902" width="240" height="46" rx="5"/>
<text class="t" x="500" y="922.5">Address</text>
<text class="s" x="500" y="937.5">and the folded (An)+, −(An) update</text>
<path class="wire" d="M500,882 V900"/>
<rect class="box" x="380" y="964" width="74" height="50" rx="5"/>
<text class="t" x="417" y="986.5">D-ATC</text>
<text class="s" x="417" y="1001.5">16 entries</text>
<rect class="box" x="462" y="964" width="84" height="50" rx="5"/>
<text class="t" x="504" y="986.5">L1D</text>
<text class="s" x="504" y="1001.5">64 KB</text>
<rect class="box" x="554" y="964" width="66" height="50" rx="5"/>
<text class="t" x="587" y="986.5">Store</text>
<text class="s" x="587" y="1001.5">buffer</text>
<path class="wire" d="M417,948 V962"/>
<path class="wire" d="M504,948 V962"/>
<path class="wire" d="M587,948 V962"/>
<rect class="box" x="380" y="1030" width="240" height="42" rx="5"/>
<text class="t" x="500" y="1048.5">Load result</text>
<text class="s" x="500" y="1063.5">L1D non-blocking, 3 miss engines</text>
<path class="wire" d="M504,1014 V1028"/>
<rect class="box" x="672" y="774" width="204" height="298" rx="5"/>
<text class="t" x="774" y="890.5">FPU · 80-bit extended</text>
<text class="s" x="774" y="905.5">add, sub, mul, compare: 5 cycles</text>
<text class="s" x="774" y="920.5">loads, moves: 1 cycle</text>
<text class="s" x="774" y="935.5">divide, square root: a unit</text>
<text class="s" x="774" y="950.5">of their own, 2 bits a cycle,</text>
<text class="s" x="774" y="965.5">rounded by the pipeline</text>
<rect class="box" x="900" y="647" width="72" height="425" rx="5"/>
<text class="t" x="936" y="857">ROB</text>
<text class="s" x="936" y="872">16 uops</text>
<path class="wire" d="M630,671 H898"/>
<rect class="box" x="900" y="1088" width="72" height="40" rx="5"/>
<text class="t" x="936" y="1105.5">Retire</text>
<text class="s" x="936" y="1120.5">2 / cycle</text>
<path class="wire" d="M936,1072 V1086"/>
<path class="wire dash" d="M972,1108 H990 V6 H400 V40"/>
<text class="s" x="894" y="1104" style="text-anchor:end">mispredict: restart here, 9 cycles</text>
<text class="s" x="894" y="1119" style="text-anchor:end">to the next rename</text>
<rect class="box" x="380" y="1144" width="240" height="38" rx="5"/>
<text class="t" x="500" y="1168">Store writes the L1D</text>
<path class="wire" d="M936,1128 V1163 H622"/>
<rect class="box" x="128" y="1206" width="200" height="52" rx="5"/>
<text class="t" x="228" y="1229.5">Table walker</text>
<text class="s" x="228" y="1244.5">256-entry second-level ATC</text>
<rect class="box" x="380" y="1206" width="320" height="52" rx="5"/>
<text class="t" x="540" y="1229.5">L2 · 512 KB</text>
<text class="s" x="540" y="1244.5">inclusive; fills the L1D and L1I</text>
<rect class="box" x="740" y="1206" width="136" height="52" rx="5"/>
<text class="t" x="808" y="1237">DRAM</text>
<path class="wire" d="M500,1182 V1204"/>
<path class="wire" d="M328,1232 H378"/>
<path class="wire" d="M700,1232 H738"/>
</svg>
<figcaption>One row per pipeline stage, at the default configuration; units are drawn
in the stages they occupy. Dashed lines are redirects and the shorter path after one.</figcaption>
</figure>

[Download the diagram (SVG)](img/core-pipeline.svg){ .md-button download="core-pipeline.svg" }

## Fetch

This section and the next two are a summary; [the front end](front-end.md) has a
page of its own. It is Henry Wong's front end design, retargeted to the 68k and a
narrower decode.

A 512-entry predictor picks the next fetch pc every cycle. The full prediction
(a branch target buffer, a small TAGE, an indirect-jump table and a return
stack) is ready a cycle later and overrides it, at a cost of one cycle when the
two differ. Fetched 16-byte lines wait in an eight-entry queue.

## Finding the instructions

68k instructions are 2 to 22 bytes long, and the length can depend on extension
words. Finding the next instruction is a loop, so the work is moved out of
it: each of a line's eight 16-bit parcels is sized as if an instruction began
there, and the result is a table of next-instruction pointers. The loop
is then one table lookup a cycle.

After a redirect there is no table yet, so the first instruction is read
straight from the decode pc. The next correct instruction is renamed nine
cycles after a mispredicted branch retires.

## Decode

One 68k instruction is decoded a cycle, by one of two paths:

- **Fast path.** 62,446 of the 65,536 opwords map to one of 1,494 templates,
  3,515 rows in all. An instruction of up to four core uops takes this path:
  its rows are read and the registers and immediates filled in. It
  leaves the queue only when there is room for all its uops.
- **Slow path.** Longer flows, MOVEM, FMOVEM and millicode take more cycles. Millicode is a
  ROM of 8,192 words with its own branch predictors.

## The back end

- **Rename:** two uops a cycle, with NZVC and X renamed as separate resources.
- **Banked registers:** the 256 integer registers are three banks, each with a
  single write port. [Why](#the-register-file) is below.
- **Folded updates:** the address update of `(An)+` and `-(An)` rides
  on the load or store itself instead of taking a uop of its own.
- **Recovery:** mispredicts restart when the branch retires, by copying the
  retired register map. There are no checkpoints.
- **Memory:** a non-blocking 64 KB L1D, a 16-entry data ATC backed by a
  256-entry second level, a hardware walker for 68040 tables, and an inclusive
  512 KB L2.
- **FPU:** 80-bit registers, with the 68040's rounding, NaN rules and
  exception flags. Common FP instructions, FBcc included, are decoded straight
  to uops; FP uops issue in order. Exceptions the program enables are not
  trapped yet.

As on a 68040, the transcendentals and packed decimal trap to the
operating system's software. Trace, address errors and the other 68040
exceptions are taken in millicode.

### The register file

The core can write three integer results a cycle: one from the ALU, multiplier or divider,
one from a load, and one address update. It can read five.

That shape is awkward on an FPGA. The small memories built from LUTs have one write port.
Extra read ports are easy, since each one just reads another copy of the data. Extra write
ports are not. When we let two results write the same bank, the tools gave up on LUT memory
and built it from flip-flops, which cost 9,600 more LUTs.

The fix comes from Henry Wong's PhD thesis, [*A Superscalar Out-of-Order x86 Soft Processor for
FPGA*](https://hdl.handle.net/1807/80713) (University of Toronto, 2017): split the registers into banks by
which unit writes them.

| Bank | Registers | Written by |
|---|---|---|
| ALU | 128 | ALU, multiply and divide results |
| Load | 96 | Loads |
| Address | 32 | Address updates folded into loads and stores, such as `(An)+` and `-(An)` |

Each bank has one write port, and no two units write the same one. Register renaming makes
this work: every result gets a new physical register anyway, so rename takes it from the bank
its unit writes. A 68k register isn't tied to a bank. `a0` is in the address bank after
`move.l (a0)+,d0` and in the ALU bank after `add.l d1,a0`.

Any read port can read any bank, and the register number says which. Two ports feed the ALU, two feed
the address adder (base and index), and one reads store data.

## Checking

In simulation the core runs in lockstep with [q800sim](q800sim.md), which
checks it at every 68k instruction boundary, on directed tests, random programs
and Linux. The uop flows themselves are being
[proved against a formal 68020 specification](formal-spec/pla.md). For the FPGA,
the synthesized netlist is also simulated against the source.

Source: [github.com/dsheffie/m68k](https://github.com/dsheffie/m68k).
