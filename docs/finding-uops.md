# Finding better uops from the formal model

A CISC core breaks each instruction into simpler internal operations (uops), and
somebody has to decide what those uops are. Usually that's experience, plus a long look
at traces. We have a machine-readable specification of the 68020, so we asked a
different question:

> for the data path we already have, which uops should exist?

This page is about how the search works, what it found, and what it can't tell you.

The matching and the proofs rest on Robert Boyer and Yuan Yu's [formal model of the
MC68020](formal-spec/background.md), written at UT Austin around 1992 to prove compiled 68k programs
correct. We translated it for a modern solver. When this page says "the specification", it
means their model.

!!! note
    The new uops described here run in the simulated core. They aren't on the FPGA yet.

## The rules

The core has to stay the core. New uops may add a little logic, but not register file
read ports, which are expensive in an FPGA. So one uop may read two integer
registers and the flags, use one immediate, and either do one ALU operation or make
one memory access. A memory uop can also update an address register, because the core
already has a write port for that.

## Five ways to look for uops

**0. Ask a language model.** This is where the core started: Claude wrote the table that
maps each 68k instruction to uops, and a prover checked it against the specification.
The result is correct, but nothing says it's short. The other methods start from that
table and look for something better.

**1. Cover the specification with the uops we have.** The [formal spec](formal-spec/index.md)
turns each instruction into an expression for every register, flag and byte of memory
it changes. Choosing the fewest uops that compute those expressions is the *covering*
problem compilers solve when they pick instructions (Aho and Johnson, 1976). It found
flows in our tables that were longer than they had to be: `DBcc` went from six uops to
four without any new hardware.

<figure class="fu-fig" markdown="0">
<style>
.md-typeset .fu-fig { margin: 1.5em 0; width: 100%; display: block; overflow-x: auto; }
.fu-fig svg { width: 100%; min-width: 720px; height: auto; display: block;
  font-family: var(--md-text-font-family, sans-serif); }
.fu-fig text { fill: var(--md-default-fg-color); font-size: 12px; text-anchor: middle; }
.fu-fig .t { font-weight: 700; font-size: 13px; }
.fu-fig .s { fill: var(--md-default-fg-color--light); font-size: 11.5px; }
.fu-fig .l { text-anchor: start; }
.fu-fig .box { fill: var(--md-code-bg-color); stroke: var(--md-default-fg-color--light); stroke-width: 1.2; }
.fu-fig .hole { stroke: var(--md-primary-fg-color); stroke-width: 2; stroke-dasharray: 5 4; }
.fu-fig .hot { stroke: var(--md-primary-fg-color); stroke-width: 2; }
.fu-fig .tile { fill: none; stroke: var(--md-primary-fg-color); stroke-width: 2; }
.fu-fig .no { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.6; stroke-dasharray: 5 4; }
.fu-fig .wire { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4; marker-end: url(#fu-arr); }
.fu-fig .bus { fill: none; stroke: var(--md-default-fg-color--light); stroke-width: 1.4; }
.fu-fig .head { fill: var(--md-default-fg-color--light); }
.md-typeset .fu-fig figcaption { max-width: none; font-style: normal; font-size: .7rem;
  color: var(--md-default-fg-color--light); text-align: left; margin-top: .6em; }
</style>
<svg viewBox="0 0 1000 360" role="img" aria-labelledby="fu1-t fu1-d" xmlns="http://www.w3.org/2000/svg">
<title id="fu1-t">Covering ADD.L (A1)+,D0 with uops</title>
<desc id="fu1-d">The expressions for the new D0, flags and A1, with two uops drawn around the parts they compute.</desc>
<defs><marker id="fu-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path class="head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<text class="t" x="500" y="20">ADD.L (A1)+,D0</text>
<rect class="tile" x="170" y="40" width="330" height="104" rx="10"/>
<text class="l" x="182" y="58">uop 2: add, and set the flags</text>
<rect class="tile" x="370" y="166" width="450" height="104" rx="10"/>
<text class="l" x="652" y="184">uop 1: load, and update A1</text>
<rect class="box" x="190" y="72" width="110" height="46" rx="5"/>
<text class="t" x="245" y="99.5">new flags</text>
<rect class="box" x="360" y="72" width="110" height="46" rx="5"/>
<text class="t" x="415" y="92">+</text>
<text class="s" x="415" y="107">new D0</text>
<rect class="box" x="230" y="206" width="90" height="46" rx="5"/>
<text class="t" x="275" y="226">D0</text>
<text class="s" x="275" y="241">old value</text>
<rect class="box" x="395" y="206" width="120" height="46" rx="5"/>
<text class="t" x="455" y="226">memory</text>
<text class="s" x="455" y="241">4 bytes at A1</text>
<rect class="box" x="675" y="206" width="120" height="46" rx="5"/>
<text class="t" x="735" y="226">+</text>
<text class="s" x="735" y="241">new A1</text>
<rect class="box" x="395" y="306" width="120" height="40" rx="5"/>
<text class="t" x="455" y="323">A1</text>
<text class="s" x="455" y="338">old value</text>
<rect class="box" x="675" y="306" width="120" height="40" rx="5"/>
<text class="t" x="735" y="330.5">4</text>
<path class="wire" d="M360,95 H302"/>
<path class="wire" d="M275,206 V160 H395 V120"/>
<path class="wire" d="M455,206 V120"/>
<path class="wire" d="M455,306 V254"/>
<path class="wire" d="M515,326 H600 V240 H673"/>
<path class="wire" d="M735,306 V254"/>
</svg>
<figcaption>Method 1. The specification gives an expression for each result: the new <code>D0</code>, the flags and the new <code>A1</code>. Each outline is one uop. Every operation has to sit inside an outline, with as few outlines as possible.</figcaption>
</figure>

**2. Glue uops together.** Take the uop sequences that run most often, and list neighbouring
pairs and triples that would fit in one uop. This is how custom instructions are found for
configurable processors (Atasu, Pozzi and Ienne, 2003). It works, but it only sees
combinations of uops we already thought of.

<figure class="fu-fig" markdown="0">
<svg viewBox="0 0 1000 212" role="img" aria-labelledby="fu2-t fu2-d" xmlns="http://www.w3.org/2000/svg">
<title id="fu2-t">Gluing neighbouring uops together</title>
<desc id="fu2-d">Four uops in the order they run. The first pair fits in one uop; the second would need an adder after the cache.</desc>
<rect class="box" x="50" y="66" width="205" height="46" rx="5"/>
<text class="t" x="152.5" y="93.5">load D0, (A0)</text>
<rect class="box" x="275" y="66" width="205" height="46" rx="5"/>
<text class="t" x="377.5" y="93.5">set flags from D0</text>
<rect class="box" x="520" y="66" width="205" height="46" rx="5"/>
<text class="t" x="622.5" y="93.5">load temp, (A1)</text>
<rect class="box" x="745" y="66" width="205" height="46" rx="5"/>
<text class="t" x="847.5" y="86">add D1, temp</text>
<text class="s" x="847.5" y="101">sets the flags</text>
<path class="wire" d="M255,89 H273"/>
<path class="wire" d="M725,89 H743"/>
<text class="t" x="265" y="28">MOVE.L (A0),D0</text>
<text class="t" x="735" y="28">ADD.L (A1),D1</text>
<path class="bus" d="M50,54 V42 H480 V54"/>
<path class="bus" d="M520,54 V42 H950 V54"/>
<rect class="tile" x="40" y="57" width="450" height="64" rx="10"/>
<rect class="no" x="510" y="57" width="450" height="64" rx="10"/>
<path class="wire" d="M265,121 V146"/>
<path class="wire" d="M735,121 V146"/>
<rect class="box hot" x="100" y="148" width="330" height="50" rx="5"/>
<text class="t" x="265" y="170">One uop: load and set flags</text>
<text class="s" x="265" y="185">one address register, one access: fits</text>
<rect class="box" x="570" y="148" width="330" height="50" rx="5"/>
<text class="t" x="735" y="170">Needs an adder after the cache</text>
<text class="s" x="735" y="185">fits the ports, but might slow every load</text>
</svg>
<figcaption>Method 2. Slide over the uops in the order they run, and ask of each pair whether one uop could do both jobs.</figcaption>
</figure>

**3. Match the data path against the specification.** This one starts from the
instruction and ignores our uops completely.

**4. Let a solver do the matching.** Method 3 tries a list of settings we wrote down. A solver
can search all of them, and prove the one it finds.

The author suggested covering the specification with uops, then looking for new uops by
matching the data path against it. Claude suggested treating that match as sketching
and giving it to a solver, and wrote the tools.

## Uops as a matching problem

Write down what the hardware can do in one uop as a circuit with free controls:

- which registers feed it, and whether each is extended or shifted
- which operation it does, on registers, an immediate or the word just loaded
- whether the result replaces the register or merges into its low byte or word
- how the flags are set
- what a branch tests while all that happens

<figure class="fu-fig" markdown="0">
<svg viewBox="0 0 1000 388" role="img" aria-labelledby="fu3-t fu3-d" xmlns="http://www.w3.org/2000/svg">
<title id="fu3-t">The data path as a template with holes</title>
<desc id="fu3-d">Registers, a loaded word, an immediate and the old flags pass through boxes whose settings are unknown, giving a register, flags and next PC that must equal the specification.</desc>
<text class="s" x="100" y="22">Inputs</text>
<text class="s" x="500" y="22">One uop, with its controls left open</text>
<text class="s" x="900" y="22">Must equal the specification</text>
<rect class="box" x="20" y="40" width="160" height="44" rx="5"/>
<text class="t" x="100" y="59">Registers</text>
<text class="s" x="100" y="74">at most two</text>
<rect class="box" x="20" y="104" width="160" height="44" rx="5"/>
<text class="t" x="100" y="123">Loaded word</text>
<text class="s" x="100" y="138">if it loads</text>
<rect class="box" x="20" y="168" width="160" height="44" rx="5"/>
<text class="t" x="100" y="194.5">Immediate</text>
<rect class="box" x="20" y="300" width="160" height="44" rx="5"/>
<text class="t" x="100" y="326.5">Old flags</text>
<rect class="box hole" x="240" y="60" width="150" height="54" rx="5"/>
<text class="t" x="315" y="84">Pick input A?</text>
<text class="s" x="315" y="99">extend it?</text>
<rect class="box hole" x="240" y="140" width="150" height="54" rx="5"/>
<text class="t" x="315" y="164">Pick input B?</text>
<text class="s" x="315" y="179">extend or shift it?</text>
<path class="bus" d="M180,62 H200 V190"/>
<path class="bus" d="M180,126 H200"/>
<path class="bus" d="M180,190 H200"/>
<path class="wire" d="M200,87 H238"/>
<path class="wire" d="M200,167 H238"/>
<rect class="box hole" x="450" y="92" width="140" height="70" rx="5"/>
<text class="t" x="520" y="116.5">Which operation?</text>
<text class="s" x="520" y="131.5">add, sub, and, or,</text>
<text class="s" x="520" y="146.5">xor, shift, multiply</text>
<path class="wire" d="M390,87 H420 V112 H448"/>
<path class="wire" d="M390,167 H420 V142 H448"/>
<rect class="box hole" x="650" y="60" width="150" height="54" rx="5"/>
<text class="t" x="725" y="84">Merge?</text>
<text class="s" x="725" y="99">byte, word or all</text>
<rect class="box hole" x="650" y="166" width="150" height="54" rx="5"/>
<text class="t" x="725" y="190">Which flag rule?</text>
<text class="s" x="725" y="205">keep, set, carry, ...</text>
<path class="wire" d="M590,116 H620 V87 H648"/>
<path class="wire" d="M620,116 V193 H648"/>
<rect class="box hole" x="650" y="295" width="150" height="54" rx="5"/>
<text class="t" x="725" y="319">Which branch test?</text>
<text class="s" x="725" y="334">a condition, a count</text>
<path class="wire" d="M180,322 H648"/>
<path class="wire" d="M500,322 V240 H725 V222"/>
<rect class="box" x="860" y="65" width="120" height="44" rx="5"/>
<text class="t" x="920" y="91.5">Register</text>
<rect class="box" x="860" y="171" width="120" height="44" rx="5"/>
<text class="t" x="920" y="197.5">Flags</text>
<rect class="box" x="860" y="300" width="120" height="44" rx="5"/>
<text class="t" x="920" y="326.5">Next PC</text>
<path class="wire" d="M800,87 H858"/>
<path class="wire" d="M800,193 H858"/>
<path class="wire" d="M800,322 H858"/>
<path class="wire" d="M200,190 V280 H725 V293"/>
<text class="s" x="500" y="374">Dashed boxes are holes: the search fills them in</text>
</svg>
<figcaption>Methods 3 and 4. One uop's hardware, with every control left open. The question is whether any way of filling the holes gives all of an instruction's results. (Address and store-data selection work the same way and aren't drawn.)</figcaption>
</figure>

Then ask whether *any* setting of those controls gives every result in the
specification. The least an instruction can need is one uop, or one per memory access. If a setting
exists at that number of uops, that setting is the new uop.

This is hardware sketching. The closest work we know of is SKETCHILOG (Becker, Novo and Ienne, 2014):
the designer draws a combinational circuit with holes in it, and a solver fills them so the
circuit matches a simple reference for every input. Our data path is the sketch, its control
bits are the holes, and the formal spec is the reference. The difference is what happens to
the answer. SKETCHILOG builds the filled-in values into the circuit. Ours stay control bits, so we solve the
same circuit again for each instruction, and each answer is a uop.

Both use the solving loop from program sketching (Solar-Lezama and others, 2006). The solver picks settings that work on a few test inputs, then
tries to prove them for every input. If the proof fails, the input that broke it joins the
tests and the loop goes round again.

<figure class="fu-fig" markdown="0">
<svg viewBox="0 0 1000 300" role="img" aria-labelledby="fu5-t fu5-d" xmlns="http://www.w3.org/2000/svg">
<title id="fu5-t">The solver loop</title>
<desc id="fu5-d">Find a setting that works on test inputs, try to prove it, and add any counterexample to the tests until a proof holds or no setting is left.</desc>
<rect class="box" x="40" y="40" width="200" height="50" rx="5"/>
<text class="t" x="140" y="62">Formal specification</text>
<text class="s" x="140" y="77">what the instruction does</text>
<rect class="box" x="40" y="130" width="200" height="50" rx="5"/>
<text class="t" x="140" y="152">Template with holes</text>
<text class="s" x="140" y="167">what one uop can do</text>
<rect class="box hot" x="340" y="75" width="240" height="70" rx="5"/>
<text class="t" x="460" y="99.5">Find a setting</text>
<text class="s" x="460" y="114.5">that gives the right results</text>
<text class="s" x="460" y="129.5">on the test inputs</text>
<rect class="box hot" x="700" y="75" width="240" height="70" rx="5"/>
<text class="t" x="820" y="107">Try to prove it</text>
<text class="s" x="820" y="122">for every input</text>
<path class="wire" d="M240,65 H290 V98 H338"/>
<path class="wire" d="M240,155 H290 V122 H338"/>
<path class="wire" d="M580,110 H698"/>
<text class="s" x="640" y="101">a setting</text>
<rect class="box" x="700" y="235" width="240" height="50" rx="5"/>
<text class="t" x="820" y="257">Proved</text>
<text class="s" x="820" y="272">this setting is the uop</text>
<path class="wire" d="M880,145 V233"/>
<text class="s l" x="892" y="195">proof holds</text>
<rect class="box" x="340" y="235" width="240" height="50" rx="5"/>
<text class="t" x="460" y="257">Test inputs</text>
<text class="s" x="460" y="272">start with a few</text>
<path class="wire" d="M760,145 V205 H540 V233"/>
<text class="s" x="650" y="197">the input that broke it</text>
<path class="wire" d="M460,235 V147"/>
<rect class="box" x="40" y="235" width="200" height="50" rx="5"/>
<text class="t" x="140" y="257">No setting exists</text>
<text class="s" x="140" y="272">in this template</text>
<path class="bus" d="M380,145 V212 H365"/>
<path class="wire" d="M271,212 H140 V233"/>
<text class="s" x="318" y="216">nothing works</text>
</svg>
<figcaption>Method 4, for one instruction. Each failed proof adds one test input, so the next guess has to be better.</figcaption>
</figure>

### An example: `DBNE`

`DBNE D1,loop` ends the usual 68k search loop. In the specification, its results are:

| Result | Value |
|---|---|
| low word of `D1` | unchanged if NE holds, otherwise `D1.W - 1` |
| high word of `D1` | unchanged |
| flags | unchanged |
| next PC | `loop` if NE is false and the old `D1.W` was not 0, otherwise the next instruction |

Our flow took four uops: turn the condition into a mask, AND the old count with it for the
test, add it to the count, and branch. The matcher does it in one: branch if NE is false
and `D1.W` isn't zero, and write back `D1.W - 1` unless NE holds.

<figure class="fu-fig" markdown="0">
<svg viewBox="0 0 1000 276" role="img" aria-labelledby="fu4-t fu4-d" xmlns="http://www.w3.org/2000/svg">
<title id="fu4-t">DBNE as one uop</title>
<desc id="fu4-d">D1 feeds an adder and a zero test at once. The NE condition decides whether to keep the count, and with the zero test decides the branch.</desc>
<rect class="box" x="20" y="62" width="150" height="50" rx="5"/>
<text class="t" x="95" y="84">D1</text>
<text class="s" x="95" y="99">old value</text>
<rect class="box" x="20" y="212" width="150" height="50" rx="5"/>
<text class="t" x="95" y="241.5">Old flags</text>
<rect class="box hot" x="260" y="38" width="150" height="50" rx="5"/>
<text class="t" x="335" y="60">Subtract 1</text>
<text class="s" x="335" y="75">low word</text>
<rect class="box hot" x="260" y="122" width="150" height="50" rx="5"/>
<text class="t" x="335" y="151.5">Low word not 0?</text>
<rect class="box hot" x="260" y="212" width="150" height="50" rx="5"/>
<text class="t" x="335" y="241.5">NE false?</text>
<path class="bus" d="M170,87 H215"/>
<path class="bus" d="M215,63 V147"/>
<path class="wire" d="M215,63 H258"/>
<path class="wire" d="M215,147 H258"/>
<path class="wire" d="M170,237 H258"/>
<rect class="box hot" x="560" y="38" width="190" height="50" rx="5"/>
<text class="t" x="655" y="60">Keep or decrement?</text>
<text class="s" x="655" y="75">decrement if NE is false</text>
<rect class="box hot" x="560" y="167" width="190" height="50" rx="5"/>
<text class="t" x="655" y="189">Both true?</text>
<text class="s" x="655" y="204">then take the branch</text>
<path class="wire" d="M410,63 H558"/>
<path class="wire" d="M215,63 V18 H655 V36"/>
<path class="wire" d="M410,147 H480 V182 H558"/>
<path class="wire" d="M410,237 H480 V202 H558"/>
<path class="wire" d="M520,202 V110 H655 V90"/>
<rect class="box" x="840" y="38" width="140" height="50" rx="5"/>
<text class="t" x="910" y="67.5">New D1</text>
<rect class="box" x="840" y="167" width="140" height="50" rx="5"/>
<text class="t" x="910" y="189">Next PC</text>
<text class="s" x="910" y="204">loop, or fall through</text>
<path class="wire" d="M750,63 H838"/>
<path class="wire" d="M750,192 H838"/>
</svg>
<figcaption>The holes filled in for <code>DBNE</code>: one register read, the flags, one register write and one branch, all in one uop.</figcaption>
</figure>

Everything it reads is one register and the flags, and it writes one register. The adder makes
the new count while the branch logic tests the old one. We hadn't seen it, because
we were thinking about a branch and a subtraction and not about `DBNE`.

## What it found

The matcher ran on the 246 instruction forms that dominate three workloads: booting Mac OS,
SimCity 2000, and CoreMark. Trying our list of settings (method 3) found a minimum-length
match for 212 of them. The table shows how much of all uops each family could remove.

| Family | Mac OS boot | SimCity | CoreMark | Status |
|---|--:|--:|--:|---|
| Count and branch (`DBcc`) | 13.9% | 6.0% | 0% | built |
| Load, then logic or a bit test | 10.7% | 1.6% | 0% | needs logic after the cache |
| Store that also sets the flags | 0.9% | 4.7% | 5.2% | built |
| Load, then add, subtract or compare | 1.1% | 4.1% | 1.6% | needs an adder after the cache |
| Return straight from the loaded word | 0.7% | 3.7% | 0.5% | not built |
| Call: push a constant | 1.3% | 2.0% | 0.5% | built |
| Extended and scaled index in the address adder | 0.1% | 1.5% | 1.3% | built for loads |
| Pop straight into an address register | 0% | 1.9% | 0.4% | built, no new hardware |

Loads that set the flags came out of the second method and were already in when these
numbers were taken. Building everything in the full list would take the average from 1.60 uops
per 68k instruction to 1.15 on SimCity.

### What the solver added

The solver ran on the same 246 forms, with one proof per form, for one encoding of it:

| Answer | Forms |
|---|--:|
| Proved at the minimum number of uops | 237 |
| No setting of the template works | 6 |
| Doesn't fit the template's shape | 3 |

Its template lets an address include a scaled index, which the core couldn't do when we
ran it. At least four of the six "no" answers are gaps in our template and not real limits, because
method 3 had matched them. A "no" is only as good as the template.

It also found something we had missed. `UNLK A6` loads `A6` from the stack and sets `A7` to
the old `A6` plus 4. That fits in one uop, if a load's address update may write a
*different* register from the one it used as the address. The execution hardware could already
do that. Only register renaming had to change.

### What "minimal" means

- **For one instruction,** a proved setting at the lower bound is minimal: one uop, or one per
  memory access. If no setting exists, the instruction needs more uops *on this template*.
- **For the whole set of uops,** choosing which few to build is also a covering problem, and could be solved
  exactly for a given workload and hardware budget. We haven't done that. We ranked the
  families by hand.
- **For cycles,** no. That depends on the program, the caches and the scheduler, so we
  measure it.

### Do the 68k's flags get in the way?

Less than expected. If the matcher may ignore the flags, SimCity only improves from 1.15 to
1.11. They do cost uops in a straightforward design, because nearly every 68k move sets
them and a load or store then needs a second uop just for that. Letting loads and stores
set the flags themselves removes most of it. Byte and word writes are harder: they keep the rest of
the register, so they have to read it, and that uses up a register read.

## What we built

Each step was built on the last and run in the simulated core. The starting point already
has the shorter flows that method 1 found.

| Cycles, against the core without them | CoreMark | Dhrystone | SimCity, two windows |
|---|--:|--:|--:|
| Loads that set the flags | -2.8% | -4.3% | -1.7%, -0.6% |
| + stores that set the flags, pops into `An` | -3.7% | -4.3% | -2.6%, -1.1% |
| + one-uop `DBcc`, one-uop push for calls | -3.6% | -4.6% | -3.0%, -2.6% |
| + one-uop `UNLK` | -3.6% | -4.6% | -3.2%, -2.6% |
| + indexed loads | -3.6% | -4.6% | -3.3%, -2.7% |

Uops per instruction fell from 1.27 to 1.12 on CoreMark, 1.51 to 1.17 on Dhrystone, and 2.05 to 1.81
and 2.15 to 1.81 in the SimCity windows. (These counts include microcode, so they are higher than
the ones above.)

Three things we learned from building them:

- **Fewer uops doesn't mean fewer cycles.** Flag-setting stores took Dhrystone from 1.35 uops per
  instruction to 1.20 and saved nothing.
- **Indexed loads barely help.** They save 0.15% at best. We kept them, since the extra adder
  input didn't slow the clock. CoreMark's common indexed
  load is `MOVE.W (d8,An,Xn),Dn`, which keeps the top half of `Dn` and so needs a third
  register read.
- **Test the uop you think you built.** Our first measurement of the one-uop push showed exactly zero
  change on Dhrystone, which makes thousands of calls. The fast decode path was still
  splitting it in two.

## Checking them

Method 3 compares results on 96 test inputs, so a match is a suggestion and not a proof.
The new uops are [checked against the same specification](formal-spec/pla.md)
for every register, flag and memory value:

| Change | Cases proved |
|---|--:|
| Flag-setting loads | 522 of 522 |
| Flag-setting stores and pops | 278 of 278 |
| `DBcc`, all 16 conditions | 64 of 64 |
| Calls | 37 of 37 |
| `UNLK`, and jumps through `A7` | 24 of 24 |
| Indexed loads | 99 of 99 |

These are samples of each kind of flow, with fixed extension words, and not every
encoding. The proofs cover the uops, not the hardware that runs them. For that, the
core runs its test suites beside a software model that checks every instruction.
We needed both. The first version of the `UNLK` change also altered
`JSR (d8,A7,Xn)`. Every `UNLK` proof passed, and a test of that `JSR` failed.

## What the search missed

This has not been a smooth process. There were many bugs along the way, and some
straightforward optimizations were only found by a person reading the output.

### An obvious uop, found by inspection

`addq.w #1,4(a1,d0.w*2)` used to start with two uops for its address:

| | Uops for the address |
|---|---|
| Then | `sext16 x31, d0`<br>`sh1add x31, a1, x31` |
| Now | `sh1add.w x31, a1, d0` |

The author saw the first version in an earlier edition of [our worked example](front-end.md#a-worked-example) and
asked why one uop didn't do both. The adder could, and our tools had even found it. They just ranked it low.

They only counted uops, and one uop fewer didn't look like much. But it took the instruction
from five uops to four, and four is what the fast decode path takes. That matters more than the uop.

So the ranking changed, with two rules from the author:

- **Getting an instruction onto the fast path always wins.** The uop count only breaks ties.
- **Look at every uop that has one source and whose result has one reader.** Can the reader do its job too?

The second rule is a few lines of code. Weighted by how often each instruction runs, it put this
pair first, and it put second the one that kept `switch` tables off the fast path.

| | Off the fast path, before | After | Cycles |
|---|--:|--:|--:|
| CoreMark | 0.4% | under 0.1% | -0.5% |
| Mac OS, three runs | 5.1%, 1.1%, 1.7% | 0.03%, 0.3%, 0.6% | -4.4%, -0.1%, -3.3% |
| Linux, an FPU test | 4.4% | 0.4% | -4.0% |

The first two columns count instructions that go to `low68k`, the main slow-path engine. The Linux gain
comes from another gap, the first bug below.

### Bugs

- **Fast-path entries that were never used.** The 32-bit forms of `MULU.L` and `MULS.L` had their
  table entries, but a condition in the decoder never let them through. Every test passed, because
  the slow path gave the right answers. Only counting which path each instruction took showed it.
- **A proof that passed and a core that didn't.** The one-uop `UNLK` was proved, and the same change
  broke `JSR (d8,A7,Xn)`. A test caught it.
- **A uop that wasn't there.** The one-uop push for calls was still being split in two on the fast path.
- **Counting the wrong thing.** Our first figures for how common these indexes are counted cycles, not instructions.

None of these was a mistake in a proof. They were in what surrounds the proofs: the decoder, the
ranking and the measurements. A proof says a uop is correct. It doesn't say that it's used, or that
a better one wasn't overlooked.

## What the search can't tell you

- **Time.** It knows what fits the ports, not how long the wires are. Doing arithmetic on
  a word as it leaves the cache fits, but might slow every load.
- **Cycles.** Fewer uops only helps when uops are the bottleneck.
- **What you left out.** It can only find uops the template can express.

## Sources

- A. V. Aho and S. C. Johnson, "[Optimal Code Generation for Expression
  Trees](https://doi.org/10.1145/321958.321970)", *Journal of the ACM*, 1976.
- R. S. Boyer and Y. Yu, "[Automated Proofs of Object Code for a Widely Used
  Microprocessor](https://doi.org/10.1145/227595.227603)", *Journal of the ACM*, 1996. The
  specification itself is in their [1992 report](https://www.cs.utexas.edu/ftp/techreports/tr92-04.pdf).
- H. Massalin, "[Superoptimizer: A Look at the Smallest
  Program](https://doi.org/10.1145/36206.36194)", *ASPLOS*, 1987.
- K. Atasu, L. Pozzi and P. Ienne, "[Automatic Application-Specific Instruction-Set Extensions
  under Microarchitectural Constraints](https://doi.org/10.1145/775832.775897)", *DAC*, 2003.
- A. Solar-Lezama, L. Tancau, R. Bodik, S. Seshia and V. Saraswat, "[Combinatorial Sketching for
  Finite Programs](https://doi.org/10.1145/1168857.1168907)", *ASPLOS*, 2006.
- A. Becker, D. Novo and P. Ienne, "[SKETCHILOG: Sketching Combinational
  Circuits](https://www.epfl.ch/labs/lap/wp-content/uploads/2018/05/BeckerMar14_SketchilogSketchingCombinationalCircuits_DATE14.pdf)",
  *DATE*, 2014.
