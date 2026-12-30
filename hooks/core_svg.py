"""MkDocs hook: publish core.md's pipeline diagram as a file, img/core-pipeline.svg.

The page's SVG takes its colors and font from the site's theme, so a copy of it
alone would not draw. This makes one that stands alone: the theme's variables
become fixed colors, on a white background. It is cut from core.md at build
time, so the two can't differ.
"""

import re

from mkdocs.structure.files import File

THEME = {
    "--md-text-font-family": "Helvetica, Arial, sans-serif",
    "--md-default-fg-color": "#212121",
    "--md-default-fg-color--light": "#616161",
    "--md-code-bg-color": "#f5f5f5",
    "--md-primary-fg-color": "#4051b5",
}


def standalone(page):
    svg = re.search(r"<svg.*?</svg>", page, re.S).group(0)
    css = re.search(r'<figure class="core-fig".*?<style>\n(.*?)</style>', page, re.S).group(1)
    css = "".join(m.group(0) + "\n" for m in re.finditer(r"^\.core-fig [^{]*\{[^}]*\}", css, re.M))
    css = css.replace(".core-fig svg {", "svg {").replace(".core-fig ", "")
    css = re.sub(r"var\((--[\w-]+)(?:, [\w-]+)?\)", lambda m: THEME[m.group(1)], css)
    w, h = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg).groups()
    head, body = svg.split(">", 1)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n%s width="%s" height="%s">\n<style>\n%s</style>\n'
            '<rect width="%s" height="%s" fill="#ffffff"/>%s\n' % (head, w, h, css, w, h, body))


def on_files(files, config):
    page = files.get_file_from_path("core.md").content_string
    files.append(File.generated(config, "img/core-pipeline.svg", content=standalone(page)))
    return files
