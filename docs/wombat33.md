# wombat33

A Macintosh Quadra 800 built around [the core](core.md), on an AWS F2 FPGA.
"Wombat 33" was the Quadra 800's code name. It boots Mac OS 7.5.3 from Apple's
ROM, and Linux 6.6. The core runs at 100 MHz; the clock can be lowered at run
time.

## Mac OS on the FPGA

Speedometer 4.02 under Mac OS 7.5.3, on the card:

![Speedometer's title screen over the Mac OS desktop](img/macos-card-speedometer.png){ width="640" }

![Speedometer's results window, with a message saying the tests are done](img/macos-card-results.png){ width="640" }

The ratings are relative to a Quadra 605, which is 1.0. These screens are from
before the FPU went to 80 bits; the [current ratings](index.md#performance) have
Math at 18.14.

## What is in hardware

| Part | Where |
|---|---|
| The core, its caches and the memory decode | RTL |
| VIA1 (with the clock chip and PRAM) and VIA2 | RTL |
| 53C96 SCSI controller with pseudo-DMA | RTL |
| ADB, with a keyboard and a mouse | RTL |
| Video, sound, serial and Ethernet registers | [q800sim](q800sim.md)'s models on the host |
| Disks | files on the host, behind the SCSI controller |

The host models are reached through a ring of device accesses. The
screen, keyboard, mouse and sound are served to a browser.

Ethernet does not work yet: nothing keeps the caches coherent with
its DMA.

!!! note
    wombat33's source is not public yet. The Mac ROM and Mac OS are Apple's and
    are not distributed.
