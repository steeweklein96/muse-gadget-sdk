# Copyright (c) Meta Platforms, Inc. and affiliates.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""display.show_text: word wrap and screen geometry for the text notice.

Runs the firmware's own `show_text_next_line()` (main/led_status.c) on the
host, and checks the notice layout computed from the 1.14 inch panel's
geometry (135x240, bars 10 rows): title characters, body columns and lines.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LED_C = ROOT / "main" / "led_status.c"

BACKEND_114 = "CONFIG_HOMEHUB_LED_BACKEND_IDEASPARK_114_ST7789"


def _cc() -> list[str]:
    return shlex.split(os.environ.get("CC", "cc"))


def _between(source: str, start: str, end: str) -> str:
    i = source.index(start)
    return source[i:source.index(end, i)]


def _run_c(text: str, defines: dict[str, int]) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "probe.c"
        exe = Path(tmp) / "probe"
        src.write_text(text)
        (Path(tmp) / "sdkconfig.h").write_text("")
        args = [f"-D{k}={v}" for k, v in defines.items()]
        includes = [f"-I{tmp}", f"-I{ROOT / 'avatar'}", f"-I{ROOT / 'main'}"]
        subprocess.run([*_cc(), "-std=c11", *includes, *args, str(src), "-o", str(exe)],
                       check=True, capture_output=True, text=True)
        return subprocess.run([str(exe)], check=True, capture_output=True,
                              text=True).stdout


def _wrap_lines(text: str, cols: int) -> list[str]:
    """All lines show_text_next_line() emits for `text` at `cols` columns."""
    source = LED_C.read_text()
    fn = _between(source,
                  "static bool show_text_next_line",
                  "// ---- end show_text_next_line ----")
    # Each case is one line of the probe's argv, so the C side needs no
    # escaping: the case text rides in as a quoted literal built here.
    probe = (
        "#include <stdio.h>\n#include <string.h>\n#include <stdbool.h>\n"
        "#include <stddef.h>\n"
        + fn +
        "\nint main(int argc, char **argv) {\n"
        "    int cols = 0;\n"
        "    sscanf(argv[1], \"%d\", &cols);\n"
        "    const char *cursor = argv[2];\n"
        "    char line[256];\n"
        "    int first = 1;\n"
        "    while (show_text_next_line(&cursor, cols, line)) {\n"
        "        printf(\"%s%s\", first ? \"\" : \"\\n\", line);\n"
        "        first = 0;\n"
        "    }\n"
        "    printf(\"\\n\");\n"
        "    return 0;\n}\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "probe.c"
        exe = Path(tmp) / "probe"
        src.write_text(probe)
        subprocess.run([*_cc(), "-std=c11", str(src), "-o", str(exe)],
                       check=True, capture_output=True, text=True)
        out = subprocess.run([str(exe), str(cols), text], check=True,
                             capture_output=True, text=True).stdout
    if out == "\n":
        return []
    return out[:-1].split("\n")


class WrapTest(unittest.TestCase):
    def test_short_text_is_one_line(self) -> None:
        self.assertEqual(_wrap_lines("hello world", 22), ["hello world"])

    def test_line_exactly_cols_wide_stays_whole(self) -> None:
        self.assertEqual(_wrap_lines("1234567890123456789012", 22),
                         ["1234567890123456789012"])

    def test_word_boundary_exactly_at_cols_stays_whole(self) -> None:
        self.assertEqual(_wrap_lines("aaaa bbbb cccc", 9),
                         ["aaaa bbbb", "cccc"])

    def test_wraps_at_the_last_space_that_fits(self) -> None:
        self.assertEqual(
            _wrap_lines("alpha beta gamma delta epsilon zeta", 10),
            ["alpha beta", "gamma", "delta", "epsilon", "zeta"])

    def test_word_longer_than_cols_hard_breaks(self) -> None:
        self.assertEqual(_wrap_lines("abcdefghijklmnopqrstuv", 10),
                         ["abcdefghij", "klmnopqrst", "uv"])

    def test_newlines_break_lines_and_a_bare_newline_is_blank(self) -> None:
        self.assertEqual(_wrap_lines("one\ntwo\n\nthree", 10),
                         ["one", "two", "", "three"])

    def test_leading_spaces_are_skipped_and_nothing_left_is_no_line(self) -> None:
        self.assertEqual(_wrap_lines("  hello world  ", 22), ["hello world  "])
        self.assertEqual(_wrap_lines("", 22), [])
        self.assertEqual(_wrap_lines("   ", 22), [])


class NoticeGeometryTest(unittest.TestCase):
    def _geometry(self) -> dict[str, int]:
        source = LED_C.read_text()
        block = _between(source, 'static const char *TAG = "link.led";',
                         "static SemaphoreHandle_t s_mutex")
        probe = (
            "#include <stdio.h>\n"
            '#include "happy_anim.h"\n#include "pixel_font.h"\n'
            + block +
            "\nint main(void) {\n"
            "    int body_y0 = SHOW_TEXT_TITLE_Y + SHOW_TEXT_TITLE_ROWS + SHOW_TEXT_BODY_GAP;\n"
            "    int lines_with = (LCD_V_RES - LCD_BAR_ROWS - body_y0) / SHOW_TEXT_BODY_PITCH;\n"
            "    int lines_without = (LCD_V_RES - LCD_BAR_ROWS - SHOW_TEXT_TITLE_Y) / SHOW_TEXT_BODY_PITCH;\n"
            "    printf(\"%d %d %d %d %d %d\\n\", SHOW_TEXT_TITLE_MAX_CHARS,\n"
            "           SHOW_TEXT_BODY_COLS, lines_with, lines_without,\n"
            "           SHOW_TEXT_TITLE_Y, body_y0);\n"
            "    return 0;\n}\n"
        )
        out = _run_c(probe, {BACKEND_114: 1, "CONFIG_HOMEHUB_DISPLAY": 1})
        chars, cols, with_title, without_title, title_y, body_y = map(int, out.split())
        return {"title_chars": chars, "body_cols": cols,
                "lines_with_title": with_title,
                "lines_without_title": without_title,
                "title_y": title_y, "body_y": body_y}

    def test_114_notice_fits_11_char_title_22_columns_19_lines(self) -> None:
        # The documented limits for display.show_text on the 135x240 panel.
        g = self._geometry()
        self.assertEqual(g["title_chars"], 11)
        self.assertEqual(g["body_cols"], 22)
        self.assertEqual(g["lines_with_title"], 19)
        self.assertEqual(g["lines_without_title"], 21)
        self.assertGreaterEqual(g["title_y"], 10)  # below the top bar
        self.assertGreater(g["body_y"], g["title_y"])


if __name__ == "__main__":
    unittest.main()
