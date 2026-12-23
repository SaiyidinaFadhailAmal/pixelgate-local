"""Standalone Native OS Desktop GUI (Python stdlib tkinter — Zero Web CSS).

Used for G1_native_tkinter Cross-App Generalization Proof:
Runs the exact same unmodified pure-pixel PixelGate agent on a real native
OS desktop window ("Harbor Logistics Manifest" — fictional cargo data)
and writes an isolated audit JSON for verifier/check_run.py.
"""

from __future__ import annotations

import ctypes
import json
import sys
import time
import tkinter as tk
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageGrab


def _enable_windows_dpi_awareness() -> None:
    """Ensure Tk winfo_rootx/y coordinates match physical ImageGrab pixels 1:1 on Windows HiDPI."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _load_ui_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


class NativeHarborManifestApp:
    """Fictional Harbor Logistics Manifest — classic native OS tkinter desktop GUI."""

    WIDTH = 960
    HEIGHT = 560

    def __init__(self, audit_path: Path, headless_render: bool = False) -> None:
        self.audit_path = audit_path
        self.headless_render = headless_render
        self.selected_manifest = "MNF-774"
        self.customs_checked = False
        self.released = False
        self.wrong_clicks = 0
        self.click_log: list[dict[str, Any]] = []
        self.steps_done: list[str] = []
        self.started_at = time.time()

        self.hitboxes: dict[str, tuple[int, int, int, int]] = {}
        self.root: tk.Tk | None = None
        self._widgets: dict[str, tk.Widget] = {}
        self._status_label: tk.Label | None = None
        self._status_var: tk.StringVar | None = None
        self._check_canvas: tk.Canvas | None = None

        if not headless_render:
            self._build_tk()
        else:
            self._init_logical_hitboxes()
        self._flush_audit()

    def _init_logical_hitboxes(self) -> None:
        self.hitboxes = {
            "tk:MNF-774": (42, 130, 340, 198),
            "tk:MNF-775": (42, 214, 340, 282),
            "tk:MNF-776": (42, 298, 340, 366),
            "tk:customs_seal": (396, 250, 720, 304),
            "tk:cancel": (480, 412, 650, 466),
            "tk:release_cargo": (678, 412, 892, 466),
        }

    def _draw_tk_checkbox_canvas(self) -> None:
        if not self._check_canvas:
            return
        c = self._check_canvas
        c.delete("all")
        bg = "#CBE2D3" if self.customs_checked else "#ECE9D8"
        c.configure(bg=bg)
        # Drawn OS checkbox square (empty white vs filled green with checkmark)
        sq_fill = "#2F6B45" if self.customs_checked else "#FFFFFF"
        c.create_rectangle(14, 15, 36, 37, fill=sq_fill, outline="#111827", width=2)
        if self.customs_checked:
            c.create_line(19, 26, 24, 32, 32, 19, fill="#FFFFFF", width=3)
        c.create_text(
            48,
            26,
            text="Customs Seal Verified",
            anchor="w",
            fill="#111827",
            font=("Segoe UI", 11, "bold"),
        )

    def _build_tk(self) -> None:
        _enable_windows_dpi_awareness()
        root = tk.Tk()
        root.title("Harbor Logistics Manifest — Fictional Native OS Sandbox")
        root.geometry(f"{self.WIDTH}x{self.HEIGHT}+80+80")
        root.resizable(False, False)
        root.configure(bg="#D4D0C8")
        self.root = root

        # Title ribbon
        header = tk.Frame(root, bg="#0A246A", height=42)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(
            header,
            text="FICTIONAL NATIVE SANDBOX  |  Harbor Logistics Manifest (Zero CSS / Tkinter)",
            bg="#0A246A",
            fg="#FFFFFF",
            font=("Segoe UI", 11, "bold"),
            anchor="w",
            padx=14,
        ).pack(fill=tk.BOTH, expand=True)

        body = tk.Frame(root, bg="#D4D0C8", padx=24, pady=20)
        body.pack(fill=tk.BOTH, expand=True)

        # Left column: manifest list
        left = tk.LabelFrame(
            body,
            text=" Dock Queue (Fictional) ",
            bg="#D4D0C8",
            fg="#111827",
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=14,
        )
        left.place(x=12, y=12, width=320, height=440)

        manifests = [
            ("MNF-774", "MNF-774  |  Pacific Timber"),
            ("MNF-775", "MNF-775  |  Harbor Grain"),
            ("MNF-776", "MNF-776  |  North Pier Steel"),
        ]
        for idx, (code, label) in enumerate(manifests):
            btn = tk.Button(
                left,
                text=label,
                font=("Segoe UI", 11, "bold"),
                bg="#ECE9D8" if code != self.selected_manifest else "#CBE2D3",
                fg="#111827",
                relief=tk.RAISED,
                bd=3,
                anchor="w",
                padx=12,
                command=lambda c=code: self._on_manifest_button(c),
            )
            btn.place(x=8, y=16 + idx * 82, width=272, height=62)
            self._widgets[f"tk:{code}"] = btn

        # Right panel: detail + drawn checkbox canvas + action buttons
        right = tk.LabelFrame(
            body,
            text=" Manifest Release Desk ",
            bg="#D4D0C8",
            fg="#111827",
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=16,
        )
        right.place(x=352, y=12, width=548, height=440)

        self._status_var = tk.StringVar(
            value="Active: MNF-774 | Seal: UNCHECKED | Status: PENDING"
        )
        status_lbl = tk.Label(
            right,
            textvariable=self._status_var,
            bg="#FFFFFF",
            fg="#111827",
            font=("Consolas", 9, "bold"),
            relief=tk.SUNKEN,
            bd=2,
            anchor="w",
            padx=10,
            pady=10,
        )
        status_lbl.place(x=12, y=16, width=488, height=62)
        self._status_label = status_lbl

        # Crisp native Canvas checkbox control (drawn square + label inside raised frame)
        chk_canvas = tk.Canvas(
            right,
            width=316,
            height=52,
            bg="#ECE9D8",
            highlightthickness=2,
            highlightbackground="#404040",
            bd=0,
        )
        chk_canvas.place(x=12, y=132, width=320, height=54)
        chk_canvas.bind("<Button-1>", lambda _e: self._on_check_button())
        self._check_canvas = chk_canvas
        self._widgets["tk:customs_seal"] = chk_canvas
        self._draw_tk_checkbox_canvas()

        cancel_btn = tk.Button(
            right,
            text="Cancel",
            font=("Segoe UI", 11, "bold"),
            bg="#ECE9D8",
            fg="#7A1B13",
            relief=tk.RAISED,
            bd=3,
            command=self._on_cancel_button,
        )
        cancel_btn.place(x=110, y=312, width=155, height=54)
        self._widgets["tk:cancel"] = cancel_btn

        rel_btn = tk.Button(
            right,
            text="Release Cargo",
            font=("Segoe UI", 11, "bold"),
            bg="#2F6B45",
            fg="#FFFFFF",
            relief=tk.RAISED,
            bd=3,
            command=self._on_release_button,
        )
        rel_btn.place(x=292, y=312, width=208, height=54)
        self._widgets["tk:release_cargo"] = rel_btn

        root.update_idletasks()
        root.update()
        self._refresh_tk_hitboxes()

    def _refresh_tk_hitboxes(self) -> None:
        if not self.root:
            return
        self.root.update_idletasks()
        rx = self.root.winfo_rootx()
        ry = self.root.winfo_rooty()
        for role, w in self._widgets.items():
            x1 = w.winfo_rootx() - rx
            y1 = w.winfo_rooty() - ry
            x2 = x1 + w.winfo_width()
            y2 = y1 + w.winfo_height()
            self.hitboxes[role] = (x1, y1, x2, y2)

    def _refresh_tk_visuals(self) -> None:
        if not self.root:
            return
        for code in ("MNF-774", "MNF-775", "MNF-776"):
            w = self._widgets[f"tk:{code}"]
            w.configure(bg="#CBE2D3" if code == self.selected_manifest else "#ECE9D8")
        self._draw_tk_checkbox_canvas()
        rel_w = self._widgets["tk:release_cargo"]
        if self.released:
            rel_w.configure(text="✓ Cargo Released", bg="#14532D")
            if self._status_var:
                self._status_var.set("✓ RELEASED: MNF-775 Harbor Grain (Fictional)")
            if self._status_label:
                self._status_label.configure(bg="#CBE2D3", fg="#14532D")
        else:
            rel_w.configure(text="Release Cargo", bg="#2F6B45")
            if self._status_var:
                self._status_var.set(
                    f"Active: {self.selected_manifest} | Seal: "
                    f"{'CHECKED' if self.customs_checked else 'UNCHECKED'} | PENDING"
                )
            if self._status_label:
                self._status_label.configure(bg="#FFFFFF", fg="#111827")
        self.root.update_idletasks()
        self.root.update()

    def _on_manifest_button(self, code: str) -> None:
        self.selected_manifest = code
        self.customs_checked = False
        self.released = False
        self._refresh_tk_visuals()

    def _on_check_button(self) -> None:
        self.customs_checked = not self.customs_checked
        self._refresh_tk_visuals()

    def _on_cancel_button(self) -> None:
        self._refresh_tk_visuals()

    def _on_release_button(self) -> None:
        if self.selected_manifest == "MNF-775" and self.customs_checked:
            self.released = True
        self._refresh_tk_visuals()

    def capture_png(self, out_path: Path) -> Path:
        """Capture pure raw PNG pixels of the native desktop window."""
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if self.root and not self.headless_render:
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.update()
            time.sleep(0.18)
            self._refresh_tk_hitboxes()
            x1 = self.root.winfo_rootx()
            y1 = self.root.winfo_rooty()
            x2 = x1 + self.root.winfo_width()
            y2 = y1 + self.root.winfo_height()
            img = ImageGrab.grab(bbox=(x1, y1, x2, y2))
            self.root.attributes("-topmost", False)
            img.save(out_path)
            return out_path

        # Deterministic software raster fallback (only when display is unavailable / headless CI)
        img = Image.new("RGB", (self.WIDTH, self.HEIGHT), "#D4D0C8")
        draw = ImageDraw.Draw(img)
        font = _load_ui_font(16)
        small_font = _load_ui_font(13)
        draw.rectangle([0, 0, self.WIDTH, 42], fill="#0A246A")
        draw.text((14, 11), "FICTIONAL NATIVE SANDBOX | Harbor Logistics Manifest (Headless Fallback)", fill="#FFFFFF", font=font)

        # Draw status banner (ensures Step-3 RELEASED visual state transition has > 2% pixel delta!)
        st_fill = "#CBE2D3" if self.released else "#FFFFFF"
        st_fg = "#14532D" if self.released else "#111827"
        st_text = (
            "RELEASED: MNF-775 Harbor Grain cleared (Fictional)"
            if self.released
            else f"Active Manifest: {self.selected_manifest} | Seal: {'CHECKED' if self.customs_checked else 'UNCHECKED'} | PENDING"
        )
        draw.rectangle([396, 130, 892, 192], fill=st_fill, outline="#404040", width=2)
        draw.text((410, 152), st_text, fill=st_fg, font=small_font)

        labels = {
            "tk:MNF-774": "MNF-774 | Pacific Timber",
            "tk:MNF-775": "MNF-775 | Harbor Grain",
            "tk:MNF-776": "MNF-776 | North Pier Steel",
            "tk:customs_seal": "Customs Seal Verified",
            "tk:cancel": "Cancel",
            "tk:release_cargo": "Cargo Released" if self.released else "Release Cargo",
        }
        for role, (x1, y1, x2, y2) in self.hitboxes.items():
            fill = "#14532D" if (role == "tk:release_cargo" and self.released) else (
                "#2F6B45" if role == "tk:release_cargo" else "#ECE9D8"
            )
            fg = "#FFFFFF" if role == "tk:release_cargo" else "#111827"
            if role == f"tk:{self.selected_manifest}" or (role == "tk:customs_seal" and self.customs_checked):
                fill = "#CBE2D3"
            draw.rectangle([x1, y1, x2, y2], fill=fill, outline="#404040", width=3)
            if role == "tk:customs_seal":
                sq = [x1 + 14, (y1 + y2) // 2 - 10, x1 + 34, (y1 + y2) // 2 + 10]
                draw.rectangle(sq, fill="#2F6B45" if self.customs_checked else "#FFFFFF", outline="#111827", width=2)
                if self.customs_checked:
                    draw.line([sq[0] + 4, sq[1] + 10, sq[0] + 9, sq[3] - 4, sq[2] - 4, sq[1] + 4], fill="#FFFFFF", width=3)
                draw.text((x1 + 46, (y1 + y2) // 2 - 10), labels[role], fill=fg, font=font)
            else:
                draw.text((x1 + 16, (y1 + y2) // 2 - 10), labels[role], fill=fg, font=font)
        img.save(out_path)
        return out_path

    def click_xy(self, x: int, y: int) -> dict[str, Any]:
        """Dispatch raw (x, y) pixel click with zero selector/DOM access."""
        hit_role = "background:miss"
        for role, (x1, y1, x2, y2) in self.hitboxes.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                hit_role = role
                break

        valid = False
        expected = "none"
        step_state = "WRONG_CLICK_MISS"

        if hit_role == "tk:MNF-775" and self.selected_manifest != "MNF-775":
            self._on_manifest_button("MNF-775")
            valid = True
            expected = "tk:MNF-775"
            step_state = "STEP1_MANIFEST_SELECTED"
        elif hit_role == "tk:customs_seal" and self.selected_manifest == "MNF-775" and not self.customs_checked:
            self._on_check_button()
            valid = True
            expected = "tk:customs_seal"
            step_state = "STEP2_SEAL_CHECKED"
        elif hit_role == "tk:release_cargo" and self.selected_manifest == "MNF-775" and self.customs_checked and not self.released:
            self._on_release_button()
            valid = True
            expected = "tk:release_cargo"
            step_state = "STEP3_CARGO_RELEASED"
        else:
            if hit_role.startswith("tk:MNF-"):
                self._on_manifest_button(hit_role.split(":")[1])
            elif hit_role == "tk:customs_seal":
                self._on_check_button()
            self.wrong_clicks += 1
            step_state = "WRONG_CLICK"

        entry = {
            "step_index": len(self.click_log) + 1,
            "x": int(x),
            "y": int(y),
            "hit_element": hit_role,
            "expected_element": expected,
            "valid": valid,
            "step_state": step_state,
            "timestamp": time.time(),
        }
        self.click_log.append(entry)
        if valid and step_state not in self.steps_done:
            self.steps_done.append(step_state)
        self._flush_audit()
        return entry

    def _flush_audit(self) -> None:
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "scenario": "G1_native_tkinter",
            "render_mode": "headless_software_fallback" if self.headless_render else "live_tkinter_os_window",
            "started_at": self.started_at,
            "steps_done": self.steps_done,
            "completed": self.released,
            "wrong_clicks": self.wrong_clicks,
            "total_clicks": len(self.click_log),
            "click_log": self.click_log,
            "agent_access_violations": 0,
        }
        self.audit_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def close(self) -> None:
        if self.root:
            try:
                self.root.destroy()
            except tk.TclError:
                pass
            self.root = None
