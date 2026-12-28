# Project m68k

Source for the project site: https://dsheffie.github.io/m68k-project/

```sh
pip install pyyaml "mkdocs<2" mkdocs-material
tools/pull_uisa.sh ../uisa   # regenerate uisa's manual, PDF and docs into docs/uisa/
tools/pull_formal_spec.sh ../m68k-formal-spec   # docs/formal-spec/ from its README, nqthm/README and BACKGROUND
mkdocs serve
```

`.github/workflows/docs.yml` does the same against dsheffie/uisa and dsheffie/m68k-formal-spec and deploys to `gh-pages`.

## Acknowledgments
The project stands on other people's work: QEMU's Quadra 800, Previous, WinUAE, MAME,
Boyer and Yu's MC68020 specification, Berkeley SoftFloat and more.  Each repository's
README names the people.

## License
BSD 3-Clause (`LICENSE`).  The screenshots show Mac OS and Speedometer, which belong to
their owners.
