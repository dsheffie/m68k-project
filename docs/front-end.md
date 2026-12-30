# The front end

The front end turns 68k code into uops for [the core](core.md). It is two thirds
of the core: 112,000 of its 165,000 LUTs. The whole back end, the FPU, the data
cache and the L2 fit in the other third. This page is about what it does, where
the area goes, and how we plan to shrink it.

!!! note "Work in progress"
    The structure and sizes below are the design as it is today. The
    [improvements](#making-it-smaller) are planned or tried out, not finished.

## How it works

<figure class="fe-fig" markdown="0">
<style>
.md-typeset .fe-fig { margin: 1.5em 0; width: 100%; display: block; overflow-x: auto; }
.fe-fig svg { width: 100%; min-width: 720px; height: auto; display: block;
  font-family: var(--md-text-font-family, sans-serif); }
.fe-fig text { fill: var(--md-default-fg-color); font-size: 12px; text-anchor: middle; }
.fe-fig .t { font-weight: 700; font-size: 13px; }
.fe-fig .s { fill: var(--md-default-fg-color--light); font-size: 11.5px; }
.fe-fig .l { text-anchor: start; }
.fe-fig .r { text-anchor: end; }
.fe-fig .box { fill: var(--md-code-bg-color); stroke: var(--md-default-fg-color--light); stroke-width: 1.2; }
.fe-fig .slow { stroke: var(--md-primary-fg-color); stroke-width: 2; }
.fe-fig .gone { stroke-dasharray: 5 4; fill: none; }
.fe-fig .wire { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4; marker-end: url(#fe-arr); }
.fe-fig .bus { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4; }
.fe-fig .dash { stroke-dasharray: 4 3; }
.fe-fig .head { fill: var(--md-default-fg-color--light); }
.fe-fig .bar { fill: var(--md-default-fg-color--light); }
.fe-fig .bars { fill: var(--md-primary-fg-color); }
.md-typeset .fe-fig figcaption { max-width: none; font-style: normal; font-size: .7rem;
  color: var(--md-default-fg-color--light); text-align: left; margin-top: .6em; }
</style>
<svg viewBox="0 0 1000 734" role="img" aria-labelledby="fe1-t fe1-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe1-t">The front end from fetch to rename</title>
<desc id="fe1-d">Predictors, instruction cache and ATC feed a block queue; a length table and a pointer loop find instructions; a classifier sends each to one of seven routes, which meet again at the raw instruction queue and decode.</desc>
<defs><marker id="fe-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path class="head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<rect class="box" x="40" y="14" width="210" height="50" rx="5"/>
<text class="t" x="145" y="36">Fast predictor</text>
<text class="s" x="145" y="51">512 entries, answers in 1 cycle</text>
<rect class="box" x="270" y="14" width="210" height="50" rx="5"/>
<text class="t" x="375" y="36">BTB, TAGE, indirect, returns</text>
<text class="s" x="375" y="51">a cycle later, overrides it</text>
<rect class="box" x="500" y="14" width="210" height="50" rx="5"/>
<text class="t" x="605" y="36">Instruction cache</text>
<text class="s" x="605" y="51">4 KB, 4-way, 16-byte lines</text>
<rect class="box" x="730" y="14" width="210" height="50" rx="5"/>
<text class="t" x="835" y="36">Instruction ATC</text>
<text class="s" x="835" y="51">16 entries</text>
<path class="bus" d="M145,64 V80 H835 V64"/>
<path class="bus" d="M375,64 V80"/>
<path class="bus" d="M605,64 V80"/>
<path class="wire" d="M490,80 V98"/>
<rect class="box" x="330" y="100" width="320" height="44" rx="5"/>
<text class="t" x="490" y="119">Block queue</text>
<text class="s" x="490" y="134">8 lines, with their predictions and history</text>
<path class="wire" d="M490,144 V164"/>
<rect class="box" x="330" y="166" width="320" height="44" rx="5"/>
<text class="t" x="490" y="185">Length table</text>
<text class="s" x="490" y="200">every 16-bit slot sized; a pointer to the next</text>
<path class="wire" d="M490,210 V230"/>
<rect class="box" x="330" y="232" width="320" height="44" rx="5"/>
<text class="t" x="490" y="251">Pointer loop</text>
<text class="s" x="490" y="266">one table lookup a cycle</text>
<path class="wire" d="M650,246 H690 V262 H652"/>
<path class="wire" d="M490,276 V296"/>
<rect class="box" x="330" y="298" width="320" height="44" rx="5"/>
<text class="t" x="490" y="317">Window queue</text>
<text class="s" x="490" y="332">4 instructions, 22 bytes each</text>
<path class="wire" d="M490,342 V362"/>
<rect class="box" x="330" y="364" width="320" height="44" rx="5"/>
<text class="t" x="490" y="383">Classify</text>
<text class="s" x="490" y="398">a ROM lookup by opword picks one route</text>
<path class="bus" d="M490,408 V426"/>
<path class="bus" d="M85,426 H915"/>
<path class="wire" d="M86,426 V444"/>
<rect class="box" x="25" y="446" width="122" height="62" rx="5"/>
<text class="t" x="86" y="474">Fast path</text>
<text class="s" x="86" y="489">up to 4 uops</text>
<path class="bus" d="M86,508 V560"/>
<path class="wire" d="M224,426 V444"/>
<rect class="box slow" x="163" y="446" width="122" height="62" rx="5"/>
<text class="t" x="224" y="466.5">low68k</text>
<text class="s" x="224" y="481.5">up to 6 rows,</text>
<text class="s" x="224" y="496.5">one cycle</text>
<path class="bus" d="M224,508 V560"/>
<path class="wire" d="M362,426 V444"/>
<rect class="box slow" x="301" y="446" width="122" height="62" rx="5"/>
<text class="t" x="362" y="466.5">lw68k</text>
<text class="s" x="362" y="481.5">longer flows,</text>
<text class="s" x="362" y="496.5">a row at a time</text>
<path class="bus" d="M362,508 V560"/>
<path class="wire" d="M500,426 V444"/>
<rect class="box slow" x="439" y="446" width="122" height="62" rx="5"/>
<text class="t" x="500" y="474">lf68k</text>
<text class="s" x="500" y="489">MOVEM</text>
<path class="bus" d="M500,508 V560"/>
<path class="wire" d="M638,426 V444"/>
<rect class="box slow" x="577" y="446" width="122" height="62" rx="5"/>
<text class="t" x="638" y="466.5">lx68k</text>
<text class="s" x="638" y="481.5">FMOVEM, FMOVE.X</text>
<text class="s" x="638" y="496.5">stores</text>
<path class="bus" d="M638,508 V560"/>
<rect class="box slow" x="715" y="446" width="122" height="62" rx="5"/>
<text class="t" x="776" y="466.5">lfe68k</text>
<text class="s" x="776" y="481.5">cuts and splits</text>
<text class="s" x="776" y="496.5">long flows</text>
<path class="bus" d="M776,508 V560"/>
<path class="wire" d="M914,426 V444"/>
<rect class="box" x="853" y="446" width="122" height="62" rx="5"/>
<text class="t" x="914" y="474">Millicode</text>
<text class="s" x="914" y="489">ROM, 8,192 words</text>
<path class="bus" d="M914,508 V560"/>
<path class="wire dash" d="M352,508 V522 H628 V510"/>
<path class="wire dash" d="M628,522 H748 V510"/>
<path class="wire dash" d="M512,508 V538 H766 V510"/>
<path class="bus" d="M86,560 H914"/>
<path class="wire" d="M490,560 V578"/>
<rect class="box" x="330" y="580" width="320" height="44" rx="5"/>
<text class="t" x="490" y="599">Raw instruction queue</text>
<text class="s" x="490" y="614">4 entries, each at most 4 uops</text>
<path class="wire" d="M490,624 V644"/>
<rect class="box" x="330" y="646" width="320" height="44" rx="5"/>
<text class="t" x="490" y="665">Decode</text>
<text class="s" x="490" y="680">read the rows, fill in registers and immediates</text>
<path class="wire" d="M490,690 V708"/>
<text class="s" x="490" y="724">to rename, two uops a cycle</text>
</svg>
<figcaption>The front end. Blue outlines are the slow-path engines. Dashed lines: <code>lw68k</code> hands what it built to <code>lx68k</code> to issue, or to <code>lfe68k</code> if it must be cut up; <code>lf68k</code> uses <code>lfe68k</code> when a <code>MOVEM</code> is misaligned.</figcaption>
</figure>

Two things make 68k code hard to feed to a uop core:

- **Instructions are 2 to 22 bytes long,** and the length can depend on words
  after the first. The start of an instruction is known only once the one before
  it has been sized.
- **One instruction can be many uops.** `MOVEM` can move 16 registers, and a
  memory-to-memory move with two indexed operands does several address
  calculations.

### Finding instructions

The first problem is solved by brute force, before the loop that needs the
answer. Every 16-bit slot of a line is sized as if an instruction started
there, and the result is a table of pointers. Following the instructions is then
one table lookup a cycle.

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 252" role="img" aria-labelledby="fe2-t fe2-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe2-t">The length table for one line</title>
<desc id="fe2-d">Eight 16-bit slots of a line; four hold the start of an instruction and point to the next one; the other four are extension words whose table entries are never used.</desc>
<text class="s l" x="10" y="24">A 16-byte line, as eight 16-bit slots:</text>
<rect class="box" x="130" y="40" width="100" height="34"/>
<text class="t" x="180" y="62">slot 0</text>
<rect class="box" x="230" y="40" width="100" height="34"/>
<text class="t" x="280" y="62">slot 1</text>
<rect class="box" x="330" y="40" width="100" height="34"/>
<text class="s" x="380" y="62">slot 2</text>
<rect class="box" x="430" y="40" width="100" height="34"/>
<text class="t" x="480" y="62">slot 3</text>
<rect class="box" x="530" y="40" width="100" height="34"/>
<text class="s" x="580" y="62">slot 4</text>
<rect class="box" x="630" y="40" width="100" height="34"/>
<text class="s" x="680" y="62">slot 5</text>
<rect class="box" x="730" y="40" width="100" height="34"/>
<text class="t" x="780" y="62">slot 6</text>
<rect class="box" x="830" y="40" width="100" height="34"/>
<text class="s" x="880" y="62">slot 7</text>
<text class="s r" x="120" y="62">line</text>
<text class="s r" x="120" y="104">instructions</text>
<text class="s r" x="120" y="142">length</text>
<text class="s r" x="120" y="176">next</text>
<rect class="box slow" x="133" y="84" width="94" height="30" rx="4"/>
<text class="" x="180" y="104">moveq</text>
<rect class="box slow" x="233" y="84" width="194" height="30" rx="4"/>
<text class="" x="330" y="104">move.l 8(a0),d1</text>
<rect class="box slow" x="433" y="84" width="294" height="30" rx="4"/>
<text class="" x="580" y="104">addi.l #$10000,d1</text>
<rect class="box slow" x="733" y="84" width="194" height="30" rx="4"/>
<text class="" x="830" y="104">move.w d1,12(a1)</text>
<text class="t" x="180" y="142">1</text>
<text class="t" x="180" y="176">1</text>
<text class="t" x="280" y="142">2</text>
<text class="t" x="280" y="176">3</text>
<text class="s" x="380" y="142">unused</text>
<text class="s" x="380" y="176">unused</text>
<text class="t" x="480" y="142">3</text>
<text class="t" x="480" y="176">6</text>
<text class="s" x="580" y="142">unused</text>
<text class="s" x="580" y="176">unused</text>
<text class="s" x="680" y="142">unused</text>
<text class="s" x="680" y="176">unused</text>
<text class="t" x="780" y="142">2</text>
<text class="t" x="780" y="176">next line, 0</text>
<text class="s" x="880" y="142">unused</text>
<text class="s" x="880" y="176">unused</text>
<path class="wire" d="M180,184 C180,226 280,226 280,188"/>
<path class="wire" d="M280,184 C280,226 480,226 480,188"/>
<path class="wire" d="M480,184 C480,226 780,226 780,188"/>
<path class="wire" d="M780,184 C780,226 975,226 975,188"/>
<text class="s" x="500" y="240">The pointer visits slots 0, 1, 3, 6, then the next line: one instruction a cycle.</text>
</svg>
<figcaption>All eight slots are sized at once, before anyone knows which ones start an instruction. Entries for extension words are computed too, and never looked at.</figcaption>
</figure>

It sounds expensive, but it isn't: the table and its loop are 4,500 LUTs, 4% of
the front end. Uops are made only for the one instruction the pointer picks.

### Making uops

A ROM lookup by opword picks the route:

- **The fast path** takes 62,446 of the 65,536 opwords when the instruction is at
  most four uops. The instruction waits in the raw queue as it is; decode reads
  its rows and fills in registers and immediates.
- **The slow-path engines** take what does not fit that: more than four uops,
  some indexed addressing modes, register lists. Each builds uops its own way
  and puts them in the same queue.
- **Millicode** takes the rest, one routine at a time, with a branch predictor of
  its own.

## Where the area goes

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 332" role="img" aria-labelledby="fe3-t fe3-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe3-t">Front-end LUTs by block</title>
<desc id="fe3-d">Horizontal bars: low68k 23,598, lf68k 15,966, lfe68k 10,754, lw68k 8,737, lx68k 1,016, fetch68k 20,926, Branch predictors 9,243, dec68k 5,578, ptr68k 4,494, Everything else 11,873</desc>
<text class="t l" x="0" y="16">Slow-path engines: 60,100 LUTs</text>
<g><title>low68k: 23,598 LUTs, less common instructions, one cycle</title><text class="r" x="150" y="45">low68k</text>
<rect class="bars" x="160" y="31" width="430.0" height="18" rx="3"/><text class="l" x="598" y="45">23,598 <tspan class="s" dx="8">less common instructions, one cycle</tspan></text>
</g>
<g><title>lf68k: 15,966 LUTs, MOVEM</title><text class="r" x="150" y="71">lf68k</text>
<rect class="bars" x="160" y="57" width="290.9" height="18" rx="3"/><text class="l" x="458.931" y="71">15,966 <tspan class="s" dx="8">MOVEM</tspan></text>
</g>
<g><title>lfe68k: 10,754 LUTs, long and split flows</title><text class="r" x="150" y="97">lfe68k</text>
<rect class="bars" x="160" y="83" width="196.0" height="18" rx="3"/><text class="l" x="363.958" y="97">10,754 <tspan class="s" dx="8">long and split flows</tspan></text>
</g>
<g><title>lw68k: 8,737 LUTs, longer flows, a row at a time</title><text class="r" x="150" y="123">lw68k</text>
<rect class="bars" x="160" y="109" width="159.2" height="18" rx="3"/><text class="l" x="327.205" y="123">8,737 <tspan class="s" dx="8">longer flows, a row at a time</tspan></text>
</g>
<g><title>lx68k: 1,016 LUTs, FMOVEM, FMOVE.X stores</title><text class="r" x="150" y="149">lx68k</text>
<rect class="bars" x="160" y="135" width="18.5" height="18" rx="3"/><text class="l" x="186.513" y="149">1,016 <tspan class="s" dx="8">FMOVEM, FMOVE.X stores</tspan></text>
</g>
<text class="t l" x="0" y="182">The rest: 52,100 LUTs</text>
<g><title>fetch68k: 20,926 LUTs, block queue, branch history</title><text class="r" x="150" y="211">fetch68k</text>
<rect class="bar" x="160" y="197" width="381.3" height="18" rx="3"/><text class="l" x="549.311" y="211">20,926 <tspan class="s" dx="8">block queue, branch history</tspan></text>
</g>
<g><title>Branch predictors: 9,243 LUTs, one for 68k code, one for millicode</title><text class="r" x="150" y="237">Branch predictors</text>
<rect class="bar" x="160" y="223" width="168.4" height="18" rx="3"/><text class="l" x="336.425" y="237">9,243 <tspan class="s" dx="8">one for 68k code, one for millicode</tspan></text>
</g>
<g><title>dec68k: 5,578 LUTs, raw queue and decode</title><text class="r" x="150" y="263">dec68k</text>
<rect class="bar" x="160" y="249" width="101.6" height="18" rx="3"/><text class="l" x="269.642" y="263">5,578 <tspan class="s" dx="8">raw queue and decode</tspan></text>
</g>
<g><title>ptr68k: 4,494 LUTs, length table and pointer loop</title><text class="r" x="150" y="289">ptr68k</text>
<rect class="bar" x="160" y="275" width="81.9" height="18" rx="3"/><text class="l" x="249.889" y="289">4,494 <tspan class="s" dx="8">length table and pointer loop</tspan></text>
</g>
<g><title>Everything else: 11,873 LUTs, caches, ATC, exceptions, control</title><text class="r" x="150" y="315">Everything else</text>
<rect class="bar" x="160" y="301" width="216.3" height="18" rx="3"/><text class="l" x="384.348" y="315">11,873 <tspan class="s" dx="8">caches, ATC, exceptions, control</tspan></text>
</g>
</svg>
<figcaption>LUTs by block, in the whole design placed and routed for a Zynq UltraScale+ ZU7EV. 112,185 in all.</figcaption>
</figure>

The slow path is more than half of the front end, and more than ten times the
size of the decoder that handles most instructions.

And it is used for little of the code. This is the route taken by the
instructions that are not millicode, counted in simulation of the RTL:

| Route | CoreMark | Mac OS, SimCity 2000 | Linux, an FPU test |
|---|--:|--:|--:|
| Fast path | 99.5% | 95.9% | 94.9% |
| `low68k` | 0.4% | 3.3% | 3.3% |
| `lf68k` | 0.1% | 0.7% | 0.6% |
| `lw68k` | under 0.1% | none | 1.1% |
| `lx68k`, for `FMOVEM` | none | none | 0.1% |
| `lfe68k`, long flows | none | none | under 0.1% |

`lfe68k` also redoes accesses that turn out to be misaligned, which are rarer
still. These are short runs, one to four million instructions each.


## Making it smaller

**`low68k` does not need to be single-cycle.** It reads up to six rows and builds
up to eight uops from them at once, so it repeats the same logic for every row
and then packs the results. `lw68k` already does the same job a row at a time in
a bit over a third of the area.

It can't just hand its work to `lw68k` as that is now, though: `lw68k` spends about
three cycles on a row, and `low68k` still sees a few percent of Mac OS and Linux
code. The replacement should be a pipelined sequencer that takes a row a cycle.

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 246" role="img" aria-labelledby="fe4-t fe4-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe4-t">The slow path today and as planned</title>
<desc id="fe4-d">Today five engines each make uops; the plan is one row sequencer and one register-list loop.</desc>
<text class="t" x="230" y="20">Today</text>
<text class="t" x="760" y="20">Planned</text>
<rect class="box" x="130" y="34" width="200" height="36" rx="5"/>
<text class="t" x="230" y="56.5">Classify</text>
<path class="bus" d="M230,70 V88"/>
<path class="bus" d="M50,88 H410"/>
<path class="wire" d="M45,88 V104"/>
<rect class="box slow" x="5" y="106" width="80" height="36" rx="5"/>
<text class="t" x="45" y="128.5">low68k</text>
<path class="bus" d="M45,142 V160"/>
<path class="wire" d="M135,88 V104"/>
<rect class="box slow" x="95" y="106" width="80" height="36" rx="5"/>
<text class="t" x="135" y="128.5">lw68k</text>
<path class="bus" d="M135,142 V160"/>
<path class="wire" d="M225,88 V104"/>
<rect class="box slow" x="185" y="106" width="80" height="36" rx="5"/>
<text class="t" x="225" y="128.5">lf68k</text>
<path class="bus" d="M225,142 V160"/>
<path class="wire" d="M315,88 V104"/>
<rect class="box slow" x="275" y="106" width="80" height="36" rx="5"/>
<text class="t" x="315" y="128.5">lx68k</text>
<path class="bus" d="M315,142 V160"/>
<path class="wire" d="M405,88 V104"/>
<rect class="box slow" x="365" y="106" width="80" height="36" rx="5"/>
<text class="t" x="405" y="128.5">lfe68k</text>
<path class="bus" d="M405,142 V160"/>
<path class="bus" d="M45,160 H405"/>
<path class="wire" d="M230,160 V176"/>
<rect class="box" x="130" y="178" width="200" height="36" rx="5"/>
<text class="t" x="230" y="200.5">Raw instruction queue</text>
<text class="s" x="230" y="236">five uop generators</text>
<rect class="box" x="660" y="34" width="200" height="36" rx="5"/>
<text class="t" x="760" y="56.5">Classify</text>
<path class="bus" d="M760,70 V88"/>
<path class="bus" d="M640,88 H880"/>
<path class="wire" d="M640,88 V104"/>
<path class="wire" d="M880,88 V104"/>
<rect class="box slow" x="540" y="106" width="200" height="36" rx="5"/>
<text class="t" x="640" y="128.5">One row sequencer</text>
<rect class="box slow" x="780" y="106" width="200" height="36" rx="5"/>
<text class="t" x="880" y="128.5">MOVEM, FMOVEM loop</text>
<path class="bus" d="M640,142 V160"/>
<path class="bus" d="M880,142 V160"/>
<path class="bus" d="M640,160 H880"/>
<path class="wire" d="M760,160 V176"/>
<rect class="box" x="660" y="178" width="200" height="36" rx="5"/>
<text class="t" x="760" y="200.5">Raw instruction queue</text>
<text class="s" x="760" y="236">a shared row reader; rows take a cycle each</text>
</svg>
<figcaption>A sketch, not a finished design: long and split flows still need a home in it.</figcaption>
</figure>

Some of this has been tried, on an experimental branch from before the 80-bit FPU.
These are LUTs for each block synthesized alone:

| Block | Before | After | What changed |
|---|--:|--:|---|
| `lf68k` | 13,469 | 2,877 | Uops carry a small selector instead of a 32-bit constant each |
| `low68k` | 19,385 | 13,680 | The same, and a second cycle |
| `fetch68k` | 22,133 | 16,299 | One copy of the history update instead of two; fewer compares |

Only `low68k`'s second cycle changed performance, by 0.3% at most on the programs
measured. In the whole design the front end went from 108,000 to 89,000 LUTs.

What is next:

1. Bring those changes to the current core.
2. Replace `low68k` and `lw68k` with one sequencer that takes a row a cycle, and
   measure what the extra cycles cost.
3. Fold the other engines into it where that works.
4. Look at `fetch68k` again: it keeps the branch history and return addresses
   with every queued line.
