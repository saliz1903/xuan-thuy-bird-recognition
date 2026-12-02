"""Generate real (code-based) PNG illustrations for user-feature documentation.

Outputs images into docs/images/chapter3.

Run (PowerShell):
    & ./.venv/Scripts/python.exe "back end/tools/generate_user_feature_images.py"
"""

from __future__ import annotations

import os
import textwrap
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class Snippet:
    title: str
    file_path: str
    start_line: int
    end_line: int
    out_name: str
    max_lines: int = 22


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "docs", "images", "chapter3")


def _safe_read_lines(file_path: str) -> list[str]:
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def _load_font_candidates(candidates: list[tuple[str, int]]) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path, size in candidates:
        try:
            if os.path.exists(path):
                return ImageFont.truetype(path, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def _wrap_preserve_indent(line: str, width: int) -> list[str]:
    if len(line) <= width:
        return [line]

    indent = ""
    for ch in line:
        if ch in (" ", "\t"):
            indent += ch
        else:
            break

    stripped = line[len(indent) :]
    if not stripped:
        return [line[:width], *(_wrap_preserve_indent(line[width:], width))]

    wrapped = textwrap.wrap(
        stripped,
        width=max(1, width - len(indent)),
        expand_tabs=False,
        replace_whitespace=False,
        drop_whitespace=False,
    )
    return [indent + part for part in wrapped] if wrapped else [line]


def render_code_snippet(snippet: Snippet) -> str:
    abs_path = os.path.join(ROOT, snippet.file_path)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(abs_path)

    all_lines = _safe_read_lines(abs_path)
    start = max(1, snippet.start_line)
    end = min(len(all_lines), snippet.end_line)
    chosen = all_lines[start - 1 : end]

    # Fonts
    code_font = _load_font_candidates(
        [
            (r"C:\\Windows\\Fonts\\consola.ttf", 20),
            (r"C:\\Windows\\Fonts\\cour.ttf", 20),
            (r"C:\\Windows\\Fonts\\arial.ttf", 20),
        ]
    )
    title_font = _load_font_candidates(
        [
            (r"C:\\Windows\\Fonts\\arialbd.ttf", 26),
            (r"C:\\Windows\\Fonts\\arial.ttf", 26),
        ]
    )

    # Layout constants
    margin = 40
    line_gap = 8
    # Keep lines long to reduce wrapping (wrapping increases image height).
    max_chars = 160

    # Prepare wrapped lines
    header = f"{snippet.title}\n({snippet.file_path}:{start}-{end})"
    wrapped_lines: list[str] = []
    for line in chosen:
        wrapped_lines.extend(_wrap_preserve_indent(line.rstrip("\n"), max_chars))

    # Hard limit number of rendered lines to keep images short.
    if snippet.max_lines and len(wrapped_lines) > snippet.max_lines:
        wrapped_lines = wrapped_lines[: max(1, snippet.max_lines - 1)]
        wrapped_lines.append("… (đã rút gọn) …")

    # Measure
    dummy = Image.new("RGB", (10, 10), "white")
    draw = ImageDraw.Draw(dummy)

    title_bbox = draw.multiline_textbbox((0, 0), header, font=title_font, spacing=6)
    title_h = title_bbox[3] - title_bbox[1]

    # Estimate code block height
    try:
        ascent, descent = code_font.getmetrics()  # type: ignore[attr-defined]
        line_h = ascent + descent
    except Exception:
        line_h = 22

    code_h = len(wrapped_lines) * (line_h + line_gap)

    width = 1500
    height = margin + title_h + 18 + code_h + margin

    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    # Title
    draw.multiline_text((margin, margin), header, font=title_font, fill=(0, 0, 0), spacing=6)

    # Separator
    sep_y = margin + title_h + 12
    draw.line((margin, sep_y, width - margin, sep_y), fill=(200, 200, 200), width=2)

    # Code block
    y = sep_y + 18
    for line in wrapped_lines:
        draw.text((margin, y), line, font=code_font, fill=(20, 20, 20))
        y += line_h + line_gap

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, snippet.out_name)
    img.save(out_path, "PNG")
    return out_path


def main() -> None:
    snippets = [
        Snippet(
            title="Auth: Đăng nhập (GET/POST) và điều hướng an toàn",
            file_path=os.path.join("back end", "auth", "auth.py"),
            start_line=286,
            end_line=335,
            out_name="Hinh_3_8_auth_login_flow.png",
            max_lines=20,
        ),
        Snippet(
            title="Frontend: Auth modal (mở tab login/register, validate mật khẩu)",
            file_path=os.path.join("front end", "static", "js", "auth_modal.js"),
            start_line=36,
            end_line=120,
            out_name="Hinh_3_9_auth_modal_ui.png",
            max_lines=20,
        ),
        Snippet(
            title="API tra cứu: /api/birds/ (lọc + tìm kiếm + phân trang)",
            file_path=os.path.join("back end", "services", "bird_service.py"),
            start_line=1,
            end_line=95,
            out_name="Hinh_3_10_bird_service_search_filter.png",
            max_lines=20,
        ),
        Snippet(
            title="Frontend tra cứu: gọi API và khởi tạo filter",
            file_path=os.path.join("front end", "static", "js", "tracuu.js"),
            start_line=1,
            end_line=55,
            out_name="Hinh_3_11_tracuu_js_api_init.png",
            max_lines=20,
        ),
        Snippet(
            title="API nhận diện: /api/recognition/recognize (kiểm tra login + lưu kết quả)",
            file_path=os.path.join("back end", "services", "recognition_service.py"),
            start_line=392,
            end_line=452,
            out_name="Hinh_3_12_recognition_recognize_endpoint.png",
            max_lines=22,
        ),
        Snippet(
            title="Frontend nhận diện: xem chi tiết + lưu kết quả + báo cáo sai",
            file_path=os.path.join("front end", "static", "js", "recognition_ui.js"),
            start_line=138,
            end_line=220,
            out_name="Hinh_3_13_recognition_ui_save_report.png",
            max_lines=22,
        ),
        Snippet(
            title="Liên hệ/Phản hồi: gửi form về /api/feedback/submit",
            file_path=os.path.join("front end", "static", "js", "contact.js"),
            start_line=20,
            end_line=85,
            out_name="Hinh_3_14_contact_submit.png",
            max_lines=18,
        ),
    ]

    print(f"[INFO] Output dir: {OUT_DIR}")
    for s in snippets:
        out = render_code_snippet(s)
        print(f"[OK] {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
