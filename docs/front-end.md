# The front end

The front end turns 68k code into uops for [the core](core.md). It is two thirds
of the core: 91,000 of its 141,000 LUTs. The whole back end, the FPU, the data
cache and the L2 fit in the other third.

It is also where most of the difficulty is. The back end sees simple uops and
does not know what a 68k is. Everything awkward about the 68k has to be dealt with
before that: variable length, addressing modes, instructions that touch memory
many times, exceptions partway through. This page covers how it works, the hard
cases, where the area goes and how we plan to shrink it.

!!! note "This is Henry Wong's front end"
    The design is Henry Wong's, from his PhD thesis [*A Superscalar Out-of-Order x86
    Soft Processor for FPGA*](https://hdl.handle.net/1807/80713) (University of Toronto, 2017). We pointed Claude at the
    thesis, and it retargeted the design to the 68k and to a narrower decode, one
    instruction a cycle instead of two. [What changed](#what-we-changed-from-wongs-design)
    is listed below.

!!! note "Why it exists"
    The front end is infrastructure. The experiment is
    [whether a high-level language can be used to write millicode](index.md) for a machine
    with a complex ISA. Testing that on real 68k software takes a front end that can run it. The author has little to no experience with
    front ends like this one, or interest in them, so don't read this page as expert advice
    on how to build one.

!!! note "Work in progress"
    The structure and sizes below are the design as it is today. The
    [improvements](#making-it-smaller) are partly done.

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
<text class="s" x="224" y="496.5">all at once</text>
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

### Fetching down the predicted path

Fetch asks for a line every cycle, before it knows what is in the last one:

- **The fast predictor** (512 entries) says where to go next, in one cycle.
- **The full predictor** answers a cycle later and wins if they differ, which costs
  one cycle. It has four parts:
    - a branch target buffer, 256 sets of 4 ways;
    - a direction for each of a line's eight slots, from 16K two-bit counters and a
      1K-entry tagged table that uses the last 16 branches;
    - a 1K-entry table for indirect jumps, using 48 bits of history;
    - an 8-entry return stack.
- **Each fetched line gets a record** of the branch history it was predicted with.
  Every uop carries its line's number to retirement, so a branch trains the
  predictor with the history that was really used.

All of this happens before anyone knows where the instructions are, so a prediction
can be nonsense: a stale entry can claim a branch in the middle of an instruction.
That gets caught [further on](#checking-the-prediction).

### Finding instructions

The first problem is solved by brute force, before the loop that needs the
answer. Every 16-bit slot of a line is sized as if an instruction started
there, and the result is a table of pointers. Following the instructions is then
one table lookup a cycle.

!!! note "Why half as many positions as x86"
    An x86 instruction can start at any byte. A 68k instruction always starts on a 2-byte
    boundary, so a 16-byte line has 8 possible start positions, not 16.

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

It sounds expensive, but it isn't: the table and its loop are 4,400 LUTs on their own, 5% of
the front end. Uops are made only for the one instruction the pointer picks.

The opword gives most lengths, but not all of them:

- **Full-format index words.** An indexed address can use a longer extension word,
  whose own bits say how many more words follow. A `MOVE` can have two, and the
  second one's position depends on the first. So sizing takes two steps: from
  the opword, then again with the index words added in.
- **Line crossings.** An instruction can be 22 bytes, so it can touch three lines. A
  slot near the end of a line is sized again when the next line arrives.
- **Dead ends.** The loop stops and reports it when an instruction runs past the end
  of a block predicted to jump away, runs into a page that faulted, or starts at an
  odd address.

### Checking the prediction

Once the instruction is known, its real type is compared with what fetch assumed:

- **Not that kind of branch:** the prediction came from a stale or aliased entry. It
  is dropped, and if fetch had jumped, it goes back to the straight-line path.
- **Right branch, wrong target:** a direct branch's target can be worked out here, so
  fetch is sent there without waiting for the branch to execute.
- **A branch fetch missed:** a jump, call or return is taken from here.
- **An `RTS` that isn't a return:** 68k code sometimes pushes an address and uses `RTS`
  to jump to it. A small table learns which ones do, and uses the indirect
  predictor for them.

### Making uops

A ROM lookup by opword picks the route:

- **The fast path** takes 62,446 of the 65,536 opwords when the instruction is at
  most four uops. The instruction waits in the raw queue as it is; decode reads
  its [rows](#what-a-row-is) from a table and fills in registers and immediates.
- **The slow-path engines** take what does not fit that: more than four uops,
  indirect addressing through memory, register lists. Each builds uops its own way
  and puts them in the same queue.
- **Millicode** takes the rest, one routine at a time, with a branch predictor of
  its own.

For 682 of the opwords the opword isn't enough: the next word picks among several
quite different operations. Those need a second lookup, with 2,741 variants.

#### What a row is

The fast path and two of the engines, `low68k` and `lw68k`, get their uops from tables in
ROM. A **row** is one line of a table, and describes one uop. An instruction's rows are next
to each other, in the order the uops run, so the lookup only has to say which row is first
and how many there are.

A row isn't a finished uop. It is a form with blanks:

- **the operation**, such as "load a byte",
- **the registers**, each either a fixed one or "the number in these bits of the instruction",
- **the immediate**, either a constant or "the one in this word of the instruction".

That is why the tables can be small: `add.l d0,d1` and `add.l d5,d2` use the same row, with
different numbers filled in. Filling in the blanks is most of what an engine does, and
`low68k` does it for up to six rows at once:

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 452" role="img" aria-labelledby="fe7-t fe7-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe7-t">Six rows of the table, read together</title>
<desc id="fe7-d">The instruction's three words, the six table rows 1438 to 1443 that describe it, each from a different memory bank, and the six uops they become.</desc>
<rect class="box" x="290" y="8" width="135" height="44" rx="4"/>
<text class="t" x="357.5" y="27">eff1</text>
<text class="s" x="357.5" y="44">bfins, (d8,a1,xn)</text>
<rect class="box" x="435" y="8" width="135" height="44" rx="4"/>
<text class="t" x="502.5" y="27">10c5</text>
<text class="s" x="502.5" y="44">d1, {3:5}</text>
<rect class="box" x="580" y="8" width="135" height="44" rx="4"/>
<text class="t" x="647.5" y="27">2c08</text>
<text class="s" x="647.5" y="44">d2.l*4, 8</text>
<text class="r" x="280" y="27">bfins d1,8(a1,d2.l*4){3:5}</text>
<text class="s r" x="280" y="44">its three words</text>
<path class="wire" d="M357 52 V78" />
<text class="s l" x="366" y="70">the first two words pick the first row, 1438, and how many, 6</text>
<text class="s" x="66" y="102">bank</text>
<text class="s" x="121" y="102">row</text>
<text class="s" x="197" y="102">operation</text>
<text class="s" x="287" y="102">writes</text>
<text class="s" x="377" y="102">reads</text>
<text class="s" x="487" y="102">immediate</text>
<text class="s" x="655" y="102">filled in from the instruction</text>
<text class="s" x="873" y="102">uop</text>
<rect class="box slow" x="44" y="112" width="44" height="34" rx="4"/>
<text class="t" x="66" y="134">6</text>
<rect class="box" x="92" y="112" width="464" height="34" rx="4"/>
<path class="bus" d="M150 112 V146"/>
<path class="bus" d="M245 112 V146"/>
<path class="bus" d="M330 112 V146"/>
<path class="bus" d="M425 112 V146"/>
<text class="" x="121" y="134">1438</text>
<text class="t" x="197" y="134">index</text>
<text class="" x="287" y="134">x30</text>
<text class="" x="377" y="134">1st word: An</text>
<text class="" x="490" y="134">3rd word</text>
<path class="wire" d="M556 129 H776" />
<text class="s" x="664" y="123">a1, 1st word; d2.l*4, 3rd word</text>
<rect class="box" x="780" y="112" width="190" height="34" rx="4"/>
<text class="" x="875" y="134">sh2add x30, a1, d2</text>
<rect class="box slow" x="44" y="158" width="44" height="34" rx="4"/>
<text class="t" x="66" y="180">7</text>
<rect class="box" x="92" y="158" width="464" height="34" rx="4"/>
<path class="bus" d="M150 158 V192"/>
<path class="bus" d="M245 158 V192"/>
<path class="bus" d="M330 158 V192"/>
<path class="bus" d="M425 158 V192"/>
<text class="" x="121" y="180">1439</text>
<text class="t" x="197" y="180">ld.8u.gd</text>
<text class="" x="287" y="180">x28</text>
<text class="" x="377" y="180">x30</text>
<text class="" x="490" y="180">3rd word: d8</text>
<path class="wire" d="M556 175 H776" />
<text class="s" x="664" y="169">8, from the 3rd word</text>
<rect class="box" x="780" y="158" width="190" height="34" rx="4"/>
<text class="" x="875" y="180">ld.8u.gd x28, 8(x30)</text>
<rect class="box slow" x="44" y="204" width="44" height="34" rx="4"/>
<text class="t" x="66" y="226">0</text>
<rect class="box" x="92" y="204" width="464" height="34" rx="4"/>
<path class="bus" d="M150 204 V238"/>
<path class="bus" d="M245 204 V238"/>
<path class="bus" d="M330 204 V238"/>
<path class="bus" d="M425 204 V238"/>
<text class="" x="121" y="226">1440</text>
<text class="t" x="197" y="226">bfextsi</text>
<text class="" x="287" y="226">x29</text>
<text class="" x="377" y="226">2nd word: Dn</text>
<text class="" x="490" y="226">2nd word: field</text>
<path class="wire" d="M556 221 H776" />
<text class="s" x="664" y="215">d1 and {3:5}, from the 2nd word</text>
<rect class="box" x="780" y="204" width="190" height="34" rx="4"/>
<text class="" x="875" y="226">bfextsi x29, d1, 0, 5</text>
<rect class="box slow" x="44" y="250" width="44" height="34" rx="4"/>
<text class="t" x="66" y="272">1</text>
<rect class="box" x="92" y="250" width="464" height="34" rx="4"/>
<path class="bus" d="M150 250 V284"/>
<path class="bus" d="M245 250 V284"/>
<path class="bus" d="M330 250 V284"/>
<path class="bus" d="M425 250 V284"/>
<text class="" x="121" y="272">1441</text>
<text class="t" x="197" y="272">mov.32</text>
<text class="" x="287" y="272">flags</text>
<text class="" x="377" y="272">x29</text>
<text class="" x="490" y="272"></text>
<path class="wire" d="M556 267 H776" />
<text class="s" x="664" y="261">nothing: a fixed row</text>
<rect class="box" x="780" y="250" width="190" height="34" rx="4"/>
<text class="" x="875" y="272">mov.32 x0, x29</text>
<rect class="box slow" x="44" y="296" width="44" height="34" rx="4"/>
<text class="t" x="66" y="318">2</text>
<rect class="box" x="92" y="296" width="464" height="34" rx="4"/>
<path class="bus" d="M150 296 V330"/>
<path class="bus" d="M245 296 V330"/>
<path class="bus" d="M330 296 V330"/>
<path class="bus" d="M425 296 V330"/>
<text class="" x="121" y="318">1442</text>
<text class="t" x="197" y="318">bfinsi</text>
<text class="" x="287" y="318">x28, read too</text>
<text class="" x="377" y="318">2nd word: Dn</text>
<text class="" x="490" y="318">2nd word: field</text>
<path class="wire" d="M556 313 H776" />
<text class="s" x="664" y="307">d1 and {3:5}, from the 2nd word</text>
<rect class="box" x="780" y="296" width="190" height="34" rx="4"/>
<text class="" x="875" y="318">bfinsi x28, d1, 0, 5</text>
<rect class="box slow" x="44" y="342" width="44" height="34" rx="4"/>
<text class="t" x="66" y="364">3</text>
<rect class="box" x="92" y="342" width="464" height="34" rx="4"/>
<path class="bus" d="M150 342 V376"/>
<path class="bus" d="M245 342 V376"/>
<path class="bus" d="M330 342 V376"/>
<path class="bus" d="M425 342 V376"/>
<text class="" x="121" y="364">1443</text>
<text class="t" x="197" y="364">st.8.gd</text>
<text class="" x="287" y="364">memory</text>
<text class="" x="377" y="364">x28, x30</text>
<text class="" x="490" y="364">3rd word: d8</text>
<path class="wire" d="M556 359 H776" />
<text class="s" x="664" y="353">8, from the 3rd word</text>
<rect class="box" x="780" y="342" width="190" height="34" rx="4"/>
<text class="" x="875" y="364">st.8.gd x28, 8(x30)</text>
<path class="bus" d="M36 112 H28 V376 H36"/>
<text class="s l" x="40" y="414">Banks 4 and 5 sit this one out. Row n is always in bank n mod 8, so any six rows that follow each other are in six different</text>
<text class="s l" x="40" y="432">banks, and each bank needs to read only one of them.</text>
</svg>
<figcaption>What "reads six rows together" means, for <code>bfins d1,8(a1,d2.l*4){3:5}</code>, which puts the low 5 bits of <code>d1</code> into a byte in memory. The rows are the real ones; an index row has no operation of its own, because the index word decides which add it becomes.</figcaption>
</figure>

`lw68k` does the same job with one row at a time. It is slower, but it needs one
copy of the logic between the row and the uop, where `low68k` has six.

#### The engines

Each engine exists because of one kind of awkward instruction:

| Engine | What it has to do |
|---|---|
| `low68k` | Work on up to six rows together: expand index words, find each immediate, resolve PC-relative addresses, fold address updates, drop uops that are no longer needed, and pack what is left into queue entries |
| `lw68k` | The same work for longer flows, one row at a time, at about three cycles a row |
| `lf68k` | `MOVEM`: walk a 16-bit register list in either direction, up to four uops a cycle, including the case where the base register is itself in the list |
| `lx68k` | `FMOVEM` and `FMOVE.X` stores: three memory words for each 80-bit register |
| `lfe68k` | Cut long flows into pieces that are safe to restart, and split misaligned accesses into bytes and words |

### A worked example

Here is a small loop, one basic block. It adds up an array, looks up a table,
counts into a histogram and copies a table entry:

```asm
loop:   move.l  (a0)+,d0              ; 1
        add.l   d0,d1                 ; 2
        move.l  8(a2,d2.l*4),d3       ; 3
        addq.w  #1,4(a1,d0.w*2)       ; 4
        addq.l  #1,d2                 ; 5
        move.l  (a2,d2.l*4),(a3)+     ; 6
        subq.l  #1,d7                 ; 7
        bne.s   loop                  ; 8
```

**1. Fetch and size.** The loop is 22 bytes, so it covers one 16-byte line and
part of the next. Every slot of both lines is sized as it arrives:

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 346" role="img" aria-labelledby="fe5-t fe5-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe5-t">The example loop in two cache lines</title>
<desc id="fe5-d">Eleven 16-bit words in two 16-byte lines, with the length and next pointer made for each slot; instruction 6 starts in the last slot of line A and ends in the first slot of line B.</desc>
<text class="s r" x="110" y="52">line A</text>
<rect class="box" x="120" y="30" width="105" height="34"/>
<text class="t" x="172.5" y="52">2018</text>
<rect class="box" x="225" y="30" width="105" height="34"/>
<text class="t" x="277.5" y="52">d280</text>
<rect class="box" x="330" y="30" width="105" height="34"/>
<text class="t" x="382.5" y="52">2632</text>
<rect class="box" x="435" y="30" width="105" height="34"/>
<text class="s" x="487.5" y="52">2c08</text>
<rect class="box" x="540" y="30" width="105" height="34"/>
<text class="t" x="592.5" y="52">5271</text>
<rect class="box" x="645" y="30" width="105" height="34"/>
<text class="s" x="697.5" y="52">0204</text>
<rect class="box" x="750" y="30" width="105" height="34"/>
<text class="t" x="802.5" y="52">5282</text>
<rect class="box" x="855" y="30" width="105" height="34"/>
<text class="t" x="907.5" y="52">26f2</text>
<text class="s r" x="110" y="94">instructions</text>
<rect class="box slow" x="123" y="74" width="99" height="30" rx="4"/>
<text class="" x="172.5" y="94">1</text>
<rect class="box slow" x="228" y="74" width="99" height="30" rx="4"/>
<text class="" x="277.5" y="94">2</text>
<rect class="box slow" x="333" y="74" width="204" height="30" rx="4"/>
<text class="" x="435" y="94">3</text>
<rect class="box slow" x="543" y="74" width="204" height="30" rx="4"/>
<text class="" x="645" y="94">4</text>
<rect class="box slow" x="753" y="74" width="99" height="30" rx="4"/>
<text class="" x="802.5" y="94">5</text>
<rect class="box slow" x="858" y="74" width="99" height="30" rx="4"/>
<text class="" x="907.5" y="94">6, first half</text>
<text class="s r" x="110" y="130">length</text>
<text class="s r" x="110" y="156">next</text>
<text class="t" x="172.5" y="130">1</text>
<text class="t" x="172.5" y="156">A1</text>
<text class="t" x="277.5" y="130">1</text>
<text class="t" x="277.5" y="156">A2</text>
<text class="t" x="382.5" y="130">2</text>
<text class="t" x="382.5" y="156">A4</text>
<text class="s" x="487.5" y="130">(1)</text>
<text class="s" x="487.5" y="156">(A4)</text>
<text class="t" x="592.5" y="130">2</text>
<text class="t" x="592.5" y="156">A6</text>
<text class="s" x="697.5" y="130">(2)</text>
<text class="s" x="697.5" y="156">(A7)</text>
<text class="t" x="802.5" y="130">1</text>
<text class="t" x="802.5" y="156">A7</text>
<text class="t" x="907.5" y="130">2</text>
<text class="t" x="907.5" y="156">B1</text>
<text class="s r" x="110" y="222">line B</text>
<rect class="box" x="120" y="200" width="105" height="34"/>
<text class="s" x="172.5" y="222">2c00</text>
<rect class="box" x="225" y="200" width="105" height="34"/>
<text class="t" x="277.5" y="222">5387</text>
<rect class="box" x="330" y="200" width="105" height="34"/>
<text class="t" x="382.5" y="222">66ea</text>
<rect class="box" x="435" y="200" width="105" height="34"/>
<text class="s" x="487.5" y="222"></text>
<rect class="box" x="540" y="200" width="105" height="34"/>
<text class="s" x="592.5" y="222"></text>
<rect class="box" x="645" y="200" width="105" height="34"/>
<text class="s" x="697.5" y="222"></text>
<rect class="box" x="750" y="200" width="105" height="34"/>
<text class="s" x="802.5" y="222"></text>
<rect class="box" x="855" y="200" width="105" height="34"/>
<text class="s" x="907.5" y="222"></text>
<text class="s r" x="110" y="264">instructions</text>
<rect class="box slow" x="123" y="244" width="99" height="30" rx="4"/>
<text class="" x="172.5" y="264">6, second half</text>
<rect class="box slow" x="228" y="244" width="99" height="30" rx="4"/>
<text class="" x="277.5" y="264">7</text>
<rect class="box slow" x="333" y="244" width="99" height="30" rx="4"/>
<text class="" x="382.5" y="264">8</text>
<text class="s r" x="110" y="300">length</text>
<text class="s r" x="110" y="326">next</text>
<text class="s" x="172.5" y="300">(1)</text>
<text class="s" x="172.5" y="326">(B1)</text>
<text class="t" x="277.5" y="300">1</text>
<text class="t" x="277.5" y="326">B2</text>
<text class="t" x="382.5" y="300">1</text>
<text class="t" x="382.5" y="326">A0, predicted</text>
<text class="s" x="487.5" y="300"></text>
<text class="s" x="487.5" y="326"></text>
<text class="s" x="592.5" y="300"></text>
<text class="s" x="592.5" y="326"></text>
<text class="s" x="697.5" y="300"></text>
<text class="s" x="697.5" y="326"></text>
<text class="s" x="802.5" y="300"></text>
<text class="s" x="802.5" y="326"></text>
<text class="s" x="907.5" y="300"></text>
<text class="s" x="907.5" y="326"></text>
<text class="s" x="700" y="222">after the loop</text>
</svg>
<figcaption>The loop's 11 words, in hex, and the table made from them. Bracketed entries are extension words sized as if they were instructions: <code>2c08</code> would be <code>move.l a0,d6</code>. The pointer never lands on them.</figcaption>
</figure>

Instruction 6 crosses into line B, so its entry has to wait until line B is
there too.

**2. Follow the pointers.** The pointer loop visits A0, A1, A2, A4, A6, A7, B1 and
B2, one a cycle. The `bne` at B2 is predicted taken, so the next stop is A0 again,
from the block the predictor has already fetched.

**3. Classify and make uops.** All eight take the fast path:

| | Instruction | Route | Uops |
|--:|---|---|---|
| 1 | `move.l (a0)+,d0` | fast | `ld.32.f.gd d0, 0(a0)`, which also adds 4 to `a0` |
| 2 | `add.l d0,d1` | fast | `add.32 d1, d1, d0` |
| 3 | `move.l 8(a2,d2.l*4),d3` | fast | `ld.32.f.gd d3, 8(a2 + d2*4)` |
| 4 | `addq.w #1,4(a1,d0.w*2)` | fast | `sh1add.w x31, a1, d0`<br>`ld.16u.gd x29, 4(x31)`<br>`addi.16z x29, x29, 1`<br>`st.16.gd x29, 4(x31)` |
| 5 | `addq.l #1,d2` | fast | `addi.32 d2, d2, 1` |
| 6 | `move.l (a2,d2.l*4),(a3)+` | fast | `ld.32.f.gd x28, 0(a2 + d2*4)`<br>`st.32.post.gd x28, 4(a3)` |
| 7 | `subq.l #1,d7` | fast | `subi.32 d7, d7, 1` |
| 8 | `bne.s loop` | fast | `gbcc.ne -20` |

`x28` to `x31` are temporaries 68k code can't see. Three details save uops:

- The `(a0)+` update rides on the load instead of being an add of its own.
- A load adds its index itself, so numbers 3 and 6 need no shift or add.
- An index is never more than one uop. `sh1add.w` sign-extends the `.w` index in number 4,
  scales it and adds the base, all at once.

**4. Into the raw queue.** That is 8 instructions and 12 uops, and the best a pass can do
here is 10 cycles:

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 284" role="img" aria-labelledby="fe6-t fe6-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe6-t">One pass of the loop, cycle by cycle</title>
<desc id="fe6-d">Instructions 1 to 7 leave in cycles 0 to 6, and 8 leaves in cycle 9 after waiting two cycles.</desc>
<text class="s" x="311" y="20">0</text>
<text class="s" x="353" y="20">1</text>
<text class="s" x="395" y="20">2</text>
<text class="s" x="437" y="20">3</text>
<text class="s" x="479" y="20">4</text>
<text class="s" x="521" y="20">5</text>
<text class="s" x="563" y="20">6</text>
<text class="s" x="605" y="20">7</text>
<text class="s" x="647" y="20">8</text>
<text class="s" x="689" y="20">9</text>
<text class="s r" x="280" y="20">cycle</text>
<text class="r" x="280" y="46">1 &#160; move.l (a0)+,d0</text>
<rect class="bar" x="292" y="33" width="38" height="18" rx="3"/>
<text class="r" x="280" y="74">2 &#160; add.l d0,d1</text>
<rect class="bar" x="334" y="61" width="38" height="18" rx="3"/>
<text class="r" x="280" y="102">3 &#160; move.l 8(a2,d2.l*4),d3</text>
<rect class="bar" x="376" y="89" width="38" height="18" rx="3"/>
<text class="r" x="280" y="130">4 &#160; addq.w #1,4(a1,d0.w*2)</text>
<rect class="bar" x="418" y="117" width="38" height="18" rx="3"/>
<text class="r" x="280" y="158">5 &#160; addq.l #1,d2</text>
<rect class="bar" x="460" y="145" width="38" height="18" rx="3"/>
<text class="r" x="280" y="186">6 &#160; move.l (a2,d2.l*4),(a3)+</text>
<rect class="bar" x="502" y="173" width="38" height="18" rx="3"/>
<text class="r" x="280" y="214">7 &#160; subq.l #1,d7</text>
<rect class="bar" x="544" y="201" width="38" height="18" rx="3"/>
<text class="r" x="280" y="242">8 &#160; bne.s loop</text>
<rect class="box gone" x="586" y="229" width="80" height="18" rx="3"/>
<rect class="bar" x="670" y="229" width="38" height="18" rx="3"/>
<rect class="bar" x="292" y="262" width="20" height="12" rx="2"/>
<text class="s l" x="320" y="272">enters the raw queue</text>
<rect class="box gone" x="480" y="262" width="20" height="12" rx="2"/>
<text class="s l" x="508" y="272">waiting</text>
</svg>
<figcaption>When each instruction goes from classify to the raw instruction queue, in a pass with no cache misses. Measured in simulation of the RTL.</figcaption>
</figure>

- **Cycles 0 to 6:** one instruction a cycle, the most the front end does.
- **Cycles 7 and 8:** the raw queue is full and number 8 waits. Rename takes at
  most two uops a cycle and is still working through the ones before it.
- **Cycle 9 to the next pass:** the `bne` leaves in cycle 9 and number 1 of the
  next pass right behind it. A correctly predicted branch costs nothing.

Other passes take 12 to 32 cycles: on a data cache miss the back end fills up, and
the front end waits.

Until January 2027 number 4 needed a separate uop to sign-extend its index. That made five,
one more than the fast path takes, so it went to `low68k`. The best pass was 15 cycles then,
and that one instruction cost six of them. [How we found the better uop](finding-uops.md#what-the-search-missed)
is a story of its own.

## What we changed from Wong's design

The backbone is his: size every possible start position ahead of time, keep the loop
that picks the next instruction as short as possible, decode through opcode ROMs, fill
in the operands a stage later, and let decode run ahead of rename through a queue.

| | Wong's x86 | This core |
|---|---|---|
| Instructions a cycle | 2 | 1 |
| Possible start positions | Every byte: x86 instructions have no alignment | Every second byte: 68k instructions are 2-byte aligned |
| Picking the next instruction | From a 24-byte queue, with the lengths of pairs worked out ahead | From a table of pointers over the fetched lines |
| Longer instructions | Microcode, estimated but not built | Five engines and millicode |

The last row is where the two part ways. In his x86 workloads, instructions of more than
four uops were 0.08% of the total. The 68k has `MOVEM` and richer addressing modes, so the
slow paths matter much more, and they are the part we added.

## The hard cases

The loop in the worked example is the easy part. Most of the design effort went into
the instructions that don't behave like that.

### Instructions too long for the core

The core takes at most eight uops as one unit that retires together. A `MOVEM` of 16
registers is far more than that, so it goes in as several units, called chunks. If a
later one takes a page fault, the operating system fixes the page and the whole
instruction runs again from the start. That is only safe if nothing it needs has
already changed.

So long instructions follow four rules:

1. After the first chunk that changes a 68k register, no later chunk touches memory.
2. A register changed before the last chunk is one the instruction doesn't read first.
3. A chunk before the last may store only if the instruction never loads.
4. The first chunk changes no 68k registers.

These decide what the uops look like. A `MOVEM` from memory can't load straight into
its registers. When the list is long, it loads into temporaries, and copies them only
after every load has succeeded:

```
movem.l (a0)+,d0-d7/a1-a6

  chunks 1, 2...   load each value into a temporary   (may fault, nothing lost)
  the last chunks  copy the temporaries to d0-d7/a1-a6
  the very end     a0 = a0 + 56
```

Those are the kinds of cuts `lf68k` and `lfe68k` have to find, in hardware, for every
combination of registers and addressing mode.

### Misaligned accesses

68k code can read a long from an odd address. Inside one 16-byte line that costs
nothing, and across two lines of a page the data cache makes two passes. The front
end gets involved when an access crosses into another page, because that needs two
translations. The core throws the instruction out when it reaches the head of the
reorder buffer, and the front end issues it again with every access split into
aligned pieces.

### Device registers

Reading a device register can change it, so it must happen exactly once and never on
a wrong guess. An instruction that makes several uops and reaches uncached memory is
stopped before the access and run again alone. A memory-to-memory `MOVE` does two
accesses, and restarting between them would repeat the first. It goes to a millicode
routine that does one access at a time. That is safe but slow: a couple of hundred
cycles.

### Millicode

Millicode is ordinary [uisa](uisa/index.md) code in a ROM inside the front end, so
running it means being a second, simpler front end:

- **Going in:** five uops hand the routine the opword, the next eight bytes, and the
  address of the next instruction. If the instruction sits at the end of a block
  predicted to jump away, those eight bytes aren't there, and the prediction is
  dropped.
- **Inside:** a word a cycle, with its own branch predictor. Decode also tracks the
  registers a routine sets to constants, so that jumps through a table don't have to
  wait for the back end.
- **Coming out:** fetch has been working on the 68k code after the instruction all
  along, so there is no gap if the guess was right.
- **Restarts:** a wrong branch inside a routine restarts inside the routine, not at
  the 68k instruction, so every restart has to say which kind of address it has.

### Exceptions and interrupts

They come from three places: decode (an illegal opword), a millicode routine (a
`TRAP`), or an instruction already in the back end (a page fault, a divide by zero).
All three end in the same routine, which builds the stack frame. The front end
remembers where each vector went last and which address each exception saved, so it can
predict both the handler and the `RTE` that comes back.

Interrupts are only taken between 68k instructions, never between the pieces of one.

## How it got this way

The first complete version, in December 2026, was **630,000 LUTs**, too big to be
useful.

**The size** was mostly plumbing. About ten sources could each hand decode up to eight
uops a cycle, and more than half the logic was the switch that picked between them
and packed the results side by side. Giving every uop a fixed place, instead of packing
them, brought the front end down to 327,000.

**Ports** were behind much of the rest. An FPGA's small memories have one write port,
and each extra read port is another copy. Asking for more than that turns a memory into
flip-flops and wide muxes. So the front end is shaped by how many things it reads and
writes at once:

- `low68k` reads [six rows of its table](#what-a-row-is) together. As one memory with six read
  ports, the tables took 17,100 LUTs. Split into eight banks, so that six neighboring rows are
  always in six different ones, they moved to block RAM, and `low68k` went from 28,900 LUTs to
  10,100.
- Decode used to send the core four uops a cycle. The core renames two, so the other
  two only filled the queue sooner. Sending two saved 11,600 LUTs across the core, and
  cost about 1% in speed at most.

**The clock** was one loop. An early routed version needed **38.5 ns, about 26 MHz**. Finding the next instruction meant working out this one's
length, deciding whether it could leave, moving the window and starting the next
lookup, all in a single cycle. The table of pointers came from cutting that loop: the
lengths are worked out ahead of time, so the loop is only a lookup. That, a one-cycle
predictor and several more pipeline stages got it to 100 MHz, for 2.8% fewer
instructions per cycle.

**One idea was dropped.** The instruction cache used to store the position of
instructions in each line, so that two could be decoded a cycle. The second one gained
0.1% at most and the extra bits made the cache 75% bigger.

## Where the area goes

<figure class="fe-fig" markdown="0">
<svg viewBox="0 0 1000 306" role="img" aria-labelledby="fe3-t fe3-d" xmlns="http://www.w3.org/2000/svg">
<title id="fe3-t">Front-end LUTs by block</title>
<desc id="fe3-d">Horizontal bars: low68k 22,781, lw68k 8,136, lfe68k 5,662, lf68k 4,724, lx68k 1,296, fetch68k 21,788, dec68k, ptr68k 9,636, Branch predictors 4,248, Everything else 12,275</desc>
<text class="t l" x="0" y="16">Slow-path engines: 42,600 LUTs</text>
<g><title>low68k: 22,781 LUTs, less common instructions, all rows at once</title><text class="r" x="150" y="45">low68k</text>
<rect class="bars" x="160" y="31" width="415.2" height="18" rx="3"/><text class="l" x="583.2" y="45">22,781 <tspan class="s" dx="8">less common instructions, all rows at once</tspan></text>
</g>
<g><title>lw68k: 8,136 LUTs, longer flows, a row at a time</title><text class="r" x="150" y="71">lw68k</text>
<rect class="bars" x="160" y="57" width="148.3" height="18" rx="3"/><text class="l" x="316.3" y="71">8,136 <tspan class="s" dx="8">longer flows, a row at a time</tspan></text>
</g>
<g><title>lfe68k: 5,662 LUTs, long and split flows</title><text class="r" x="150" y="97">lfe68k</text>
<rect class="bars" x="160" y="83" width="103.2" height="18" rx="3"/><text class="l" x="271.2" y="97">5,662 <tspan class="s" dx="8">long and split flows</tspan></text>
</g>
<g><title>lf68k: 4,724 LUTs, MOVEM</title><text class="r" x="150" y="123">lf68k</text>
<rect class="bars" x="160" y="109" width="86.1" height="18" rx="3"/><text class="l" x="254.1" y="123">4,724 <tspan class="s" dx="8">MOVEM</tspan></text>
</g>
<g><title>lx68k: 1,296 LUTs, FMOVEM, FMOVE.X stores</title><text class="r" x="150" y="149">lx68k</text>
<rect class="bars" x="160" y="135" width="23.6" height="18" rx="3"/><text class="l" x="191.6" y="149">1,296 <tspan class="s" dx="8">FMOVEM, FMOVE.X stores</tspan></text>
</g>
<text class="t l" x="0" y="182">The rest: 47,900 LUTs</text>
<g><title>fetch68k: 21,788 LUTs, block queue, branch history</title><text class="r" x="150" y="211">fetch68k</text>
<rect class="bar" x="160" y="197" width="397.1" height="18" rx="3"/><text class="l" x="565.1" y="211">21,788 <tspan class="s" dx="8">block queue, branch history</tspan></text>
</g>
<g><title>dec68k, ptr68k: 9,636 LUTs, raw queue and decode; length table and pointer loop</title><text class="r" x="150" y="237">dec68k, ptr68k</text>
<rect class="bar" x="160" y="223" width="175.6" height="18" rx="3"/><text class="l" x="343.6" y="237">9,636 <tspan class="s" dx="8">raw queue and decode; length table and pointer loop</tspan></text>
</g>
<g><title>Branch predictors: 4,248 LUTs, one for 68k code, one for millicode</title><text class="r" x="150" y="263">Branch predictors</text>
<rect class="bar" x="160" y="249" width="77.4" height="18" rx="3"/><text class="l" x="245.4" y="263">4,248 <tspan class="s" dx="8">one for 68k code, one for millicode</tspan></text>
</g>
<g><title>Everything else: 12,275 LUTs, caches, ATC, exceptions, control</title><text class="r" x="150" y="289">Everything else</text>
<rect class="bar" x="160" y="275" width="223.7" height="18" rx="3"/><text class="l" x="391.7" y="289">12,275 <tspan class="s" dx="8">caches, ATC, exceptions, control</tspan></text>
</g>
</svg>
<figcaption>LUTs by block, in the whole design placed and routed for a Zynq UltraScale+ ZU7EV. 90,546 in all. The tools move some logic from one block to the next, so the smaller numbers are approximate.</figcaption>
</figure>

The slow path is almost half of the front end, and little of the code uses it. This is the route taken by the
instructions that are not millicode, counted in simulation of the RTL:

| Route | CoreMark | Mac OS, SimCity 2000 | Linux, an FPU test |
|---|--:|--:|--:|
| Fast path | 99.9% | 98.9% | 98.8% |
| `low68k` | under 0.1% | 0.4% | 0.4% |
| `lf68k` | 0.1% | 0.7% | 0.6% |
| `lw68k` | none | none | under 0.1% |
| `lx68k`, for `FMOVEM` | none | none | 0.1% |
| `lfe68k`, long flows | none | none | under 0.1% |

`lfe68k` also redoes accesses that turn out to be misaligned, which are rarer
still. These are short runs, one to five million instructions each.

`low68k` used to see 3.0% of the Mac OS code and 4.4% of the Linux test. Most of that was
jumps through a `switch` table, word-sized indexes, and multiplies by a constant. They all
fit the fast path now.


## Making it smaller

**`low68k` does not need to do every row at once.** It reads up to six rows and builds
up to eight uops from them at once, so it repeats the same logic for every row
and then packs the results. `lw68k` already does the same job a row at a time in
less than a third of the area.

It can't just hand its work to `lw68k` as that is now, though: `lw68k` spends about
three cycles on a row. The replacement should be a pipelined sequencer that takes a row a cycle.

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

**Done so far.** Each block below is measured on its own, except `fetch68k`, which is
measured inside the whole design:

| Block | Before | After | What changed |
|---|--:|--:|---|
| `lf68k` | 14,076 | 2,334 | Uops carry a small selector instead of a 32-bit constant each; one-uop indexes |
| `fetch68k` | 24,117 | 22,628 | One copy of the history update instead of two; fewer compares |
| `low68k` | 22,440 | 20,403 | One-uop indexes |
| `dec68k` | 3,619 | 3,304 | No second set of templates for the 68020's longer index words |
| The whole front end, routed | 105,463 | 90,546 | |

None of this made the core slower. The one-uop indexes made it faster: 4.4% fewer cycles in the
best of three Mac OS runs, and 0.1% in the worst.

The selector and the history changes were proved equal to the blocks they replaced. A tool turns the old and the new
block into logic, ties their inputs and registers together, and searches for any case
where an output or a next register value differs. There is none, for any input the
rest of the front end can give them. The one exception is code in the last 16 bytes of
the address space, where `fetch68k` may keep different branch predictions. [Notes on how](https://github.com/dsheffie/m68k/blob/main/docs/FE68K.md)
are in the core's repository.

A smaller `low68k` has only been tried on an experimental branch: a second cycle took
it from 19,385 LUTs to 13,680 on its own, and cost at most 0.3% in speed.

What is next:

1. Replace `low68k` and `lw68k` with one sequencer that takes a row a cycle, and
   measure what the extra cycles cost.
2. Fold the other engines into it where that works.
3. Look at `fetch68k` again: it keeps the branch history and return addresses
   with every queued line.
