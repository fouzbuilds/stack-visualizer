import tkinter as tk
from tkinter import messagebox
import math
import random
import time

MAX_SIZE = 9
GAP = 5

# ---------- colour helpers ----------

def mix(c1, c2, t):
    """Blend two hex colours. t=0 gives c1, t=1 gives c2."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


BG_TOP = "#04060f"
BG_BOT = "#0a1830"
GLASS = "#122540"
GLASS_EDGE = "#5f7fb8"
TEXT = "#eaf2ff"
MUTED = "#93a9cf"
GREEN = "#2ee6a8"
RED = "#ff5d7a"
YELLOW = "#ffd166"

RAMPS = {
    "Cyber":  ("#1e40af", "#0ea5c8"),
    "Matrix": ("#14532d", "#16a34a"),
    "Sunset": ("#6d28d9", "#f59e0b"),
}

THEMES = {
    "Cyber":  {"accent": "#22d3ee", "blob1": "#0e7490", "blob2": "#4338ca",
               "blob3": "#0f766e", "box": "#1c5fa8", "box_top": "#3f97dd"},
    "Matrix": {"accent": "#2bff88", "blob1": "#15803d", "blob2": "#1e40af",
               "blob3": "#166534", "box": "#177245", "box_top": "#2f9e63"},
    "Sunset": {"accent": "#ffab4a", "blob1": "#9d2449", "blob2": "#b45309",
               "blob3": "#6d28d9", "box": "#7a3ea8", "box_top": "#a05fd0"},
}

BUTTONS = [
    ("PUSH", "push"), ("POP", "pop"), ("PEEK", "peek"), ("SEARCH", "search"),
    ("DISPLAY", "display"), ("SIZE", "size"), ("BULK PUSH", "bulk_push"),
    ("RANDOM DATA", "random_push"), ("EDIT INDEX", "edit_index"),
    ("INSERT INDEX", "insert_index"), ("REVERSE", "reverse"),
    ("SWAP TOP 2", "swap_top"), ("AUTO DEMO", "toggle_demo"), ("CLEAR", "clear"),
]


BTN_TINTS = {
    "push": "#2ee6a8", "pop": "#ff5d7a", "peek": "#22d3ee", "search": "#38bdf8",
    "display": "#c792ea", "size": "#ffd166", "bulk_push": "#34d399",
    "random_push": "#b39dfb", "edit_index": "#4fc3f7", "insert_index": "#aed581",
    "reverse": "#ffb74d", "swap_top": "#ff8a9e", "toggle_demo": "#80cbc4",
    "clear": "#ff8a65",
}

CARD_ACCENTS = ["#22d3ee", "#2ee6a8", "#c792ea", "#ff5d7a", "#ffb74d"]


def round_rect_points(x1, y1, x2, y2, r):
    """Polygon points for a rounded rectangle."""
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    pts = []
    for cx, cy, a0 in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
                       (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
        for a in range(a0, a0 + 91, 15):
            rad = math.radians(a)
            pts += [cx + r * math.cos(rad), cy + r * math.sin(rad)]
    return pts


class StackVisualizer:
    def __init__(self, root):
        self.root = root
        root.title("Stack Visualizer")
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{sw}x{sh - 40}+0+0")
        root.minsize(980, 640)
        root.configure(bg=BG_TOP)

        self.cv = tk.Canvas(root, bg=BG_TOP, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)

        self.theme_name = "Cyber"
        self.theme = THEMES["Cyber"]
        self.items = []            # {"value","y","vy","target","ids":{...},"dying"}
        self.push_count = 0
        self.pop_count = 0
        self.peak = 0
        self.size_history = [0]
        self.history_lines = []
        self.speed = 2             # 1 slow, 2 normal, 3 fast
        self.demo_on = False
        self.modal = None
        self.toast_id = None
        self.t = 0.0
        self.W, self.H = sw, sh - 40
        self.layout = {}
        self.btn_boxes = {}
        self.blob_ids = []
        self.blob_specs = []
        self.bubble_ids = []
        self.bubbles = []
        self.entry = None
        self._btn_items = []
        self._build_static()
        self._build_controls()
        self.log("SYSTEM READY")
        self.set_status("READY", GREEN, "Stack is empty — push something to begin.")
        root.bind("<Configure>", self._on_resize)
        self._tick()

    # ---------- layout ----------

    def _compute_layout(self):
        W, H = self.W, self.H
        m = 14
        lay = {}
        lay["title_y"] = m + 20
        card_y = m + 74
        card_h = 64
        gap = 10
        cw = (W - 2 * m - 4 * gap) / 5
        lay["cards"] = [(m + i * (cw + gap), card_y, cw, card_h) for i in range(5)]
        mid_y = card_y + card_h + 12
        right_w = 300
        lay["right"] = (W - m - right_w, mid_y, right_w, H - mid_y - 150)
        lay["left"] = (m, mid_y, W - 2 * m - right_w - 12, H - mid_y - 150)
        bot_y = H - 136
        lay["history"] = (m, bot_y, W - 2 * m - 372, 122)
        lay["graph"] = (W - m - 360, bot_y, 360, 122)
        lx, ly, lw, lh = lay["left"]
        lay["stack_base"] = ly + lh - 118         # y of the stack floor line
        lay["box_w"] = min(400, lw * 0.52)
        lay["box_h"] = min(50, (lh - 200) / MAX_SIZE)
        lay["box_x"] = lx + (lw - lay["box_w"]) / 2
        lay["cap"] = (lx + 18, ly + lh - 64, lw - 36, 12)
        lay["status_y"] = ly + lh - 14
        self.layout = lay

    # ---------- drawing helpers ----------

    def glass_panel(self, x, y, w, h, r=18, fill=GLASS, edge=GLASS_EDGE, tags=None,
                    stipple=None):
        ids = []
        ids.append(self.cv.create_polygon(
            round_rect_points(x + 5, y + 7, x + w + 5, y + h + 7, r),
            fill="#01030a", outline="", tags=tags))
        ids.append(self.cv.create_polygon(
            round_rect_points(x, y, x + w, y + h, r),
            fill=fill, outline=edge, width=1, tags=tags))
        ids.append(self.cv.create_polygon(
            round_rect_points(x + 2, y + 2, x + w - 2, y + 2 + (h - 4) * 0.30,
                              max(6, r - 3)),
            fill=mix(fill, "#ffffff", 0.04), outline="", tags=tags))
        ids.append(self.cv.create_line(x + r, y + 2, x + w - r, y + 2,
                                       fill=mix(fill, "#ffffff", 0.35), width=1, tags=tags))
        return ids

    def _build_static(self):
        self.cv.delete("static")
        self._compute_layout()
        W, H = self.W, self.H
        steps = 40
        for i in range(steps):
            c = mix(BG_TOP, BG_BOT, i / (steps - 1))
            self.cv.create_rectangle(0, H * i / steps, W, H * (i + 1) / steps + 1,
                                     fill=c, outline="", tags="static")
        for _ in range(70):
            sx = random.uniform(0, W)
            sy = random.uniform(0, H)
            sr = random.uniform(0.7, 1.7)
            self.cv.create_oval(sx - sr, sy - sr, sx + sr, sy + sr,
                                fill="#cfe6ff", outline="", tags="static")
        self._build_blobs()
        self._build_bubbles()
        lay = self.layout
        th = self.theme
        self.cv.create_text(W / 2, lay["title_y"], text="STACK  VISUALIZER",
                            font=("Arial", 25, "bold"), fill=th["accent"],
                            tags="static")
        self.cv.create_text(W / 2, lay["title_y"] + 24,
                            text="D A T A   S T R U C T U R E S   ·   C S - 5 1 1   L A B   0 5",
                            font=("Arial", 10, "bold"), fill=MUTED, tags="static")
        for i in range(24):
            gx = W / 2 - 130 + i * (260 / 23)
            self.cv.create_line(gx, lay["title_y"] + 40, gx + 260 / 23 + 1,
                                lay["title_y"] + 40,
                                fill=mix(th["accent"], th["blob2"], i / 23), width=3,
                                tags="static")
        labels = ["STACK SIZE", "TOP ELEMENT", "PUSH COUNT", "POP COUNT", "PEAK SIZE"]
        self.stat_ids = []
        for (x, y, w, h), lab, acc in zip(lay["cards"], labels, CARD_ACCENTS):
            self.glass_panel(x, y, w, h, r=14, tags="static",
                             edge=mix(acc, "#ffffff", 0.05))
            self.cv.create_text(x + w / 2, y + 17, text=lab, font=("Arial", 10, "bold"),
                                fill=acc, tags="static")
            self.stat_ids.append(self.cv.create_text(
                x + w / 2, y + 43, text="0", font=("Arial", 20, "bold"),
                fill=TEXT, tags="static"))
        for key in ("left", "right", "history", "graph"):
            x, y, w, h = lay[key]
            self.glass_panel(x, y, w, h, r=18, tags="static",
                             fill=mix(GLASS, th["blob2"], 0.10))
        lx, ly, lw, lh = lay["left"]
        self.cv.create_text(lx + lw / 2, ly + 20, text="STACK VISUALIZATION",
                            font=("Arial", 12, "bold"), fill=th["accent"], tags="static")
        pcx = lx + lw / 2
        stage_cy = (ly + 60 + lay["stack_base"]) / 2
        self.cv.create_oval(pcx - lay["box_w"] * 0.85, stage_cy - 170,
                            pcx + lay["box_w"] * 0.85, stage_cy + 170,
                            fill=mix("#1b3252", th["accent"], 0.20), outline="",
                            tags="static")
        pool_w = lay["box_w"] * 1.25
        pcy = lay["stack_base"] + 26
        self.cv.create_oval(pcx - pool_w / 2, pcy - 15, pcx + pool_w / 2, pcy + 15,
                            fill=mix(BG_BOT, th["accent"], 0.22), outline="",
                            tags="static")
        self.cv.create_line(lx + 30, lay["stack_base"] + 6,
                            lx + lw - 30, lay["stack_base"] + 6,
                            fill=mix(GLASS_EDGE, "#ffffff", 0.25), width=2, tags="static")
        hx, hy, hw, hh = lay["history"]
        self.cv.create_text(hx + hw / 2, hy + 15, text="OPERATION HISTORY",
                            font=("Arial", 11, "bold"), fill=th["accent"], tags="static")
        gx, gy, gw, gh = lay["graph"]
        self.cv.create_text(gx + gw / 2, gy + 15, text="STACK SIZE GRAPH",
                            font=("Arial", 11, "bold"), fill=th["accent"], tags="static")
        self.hist_id = self.cv.create_text(hx + 14, hy + 32, text="", anchor="nw",
                                           font=("Consolas", 10), fill="#7ee787",
                                           tags="static")
        rx, ry, rw, rh = lay["right"]
        self.cv.create_text(rx + rw / 2, ry + 20, text="CONTROL CENTER",
                            font=("Arial", 13, "bold"), fill=th["accent"], tags="static")
        cx, cy, cw2, ch2 = lay["cap"]
        self.cv.create_polygon(round_rect_points(cx, cy, cx + cw2, cy + ch2, 6),
                               fill="#0a1428", outline=GLASS_EDGE, tags="static")
        self.cap_fill = self.cv.create_polygon([0, 0, 1, 0, 1, 1], fill=GREEN, outline="", tags="static")
        self.cap_text = self.cv.create_text(cx + cw2 / 2, cy + ch2 / 2, text="CAPACITY 0/9",
                                            font=("Arial", 8, "bold"), fill="#04140c",
                                            tags="static")
        self.status_id = self.cv.create_text(lx + lw / 2, lay["status_y"] - 24, text="",
                                             font=("Arial", 13, "bold"), fill=GREEN,
                                             tags="static")
        self.info_id = self.cv.create_text(lx + lw / 2, lay["status_y"], text="",
                                           font=("Arial", 10), fill=MUTED, tags="static")
        self._draw_graph()
        self._refresh_stats()
        self._draw_history()

    def _build_blobs(self):
        self.cv.delete("blob")
        self.blob_ids = []
        th = self.theme
        specs = [(0.22, 0.30, 280, th["blob1"]), (0.78, 0.22, 320, th["blob2"]),
                 (0.55, 0.85, 300, th["blob3"]), (0.10, 0.85, 200, th["blob2"]),
                 (0.45, 0.45, 240, th["blob3"])]
        self.blob_specs = []
        for fx, fy, r, col in specs:
            ids = []
            rings = 10
            for i in range(rings):
                t = i / (rings - 1)
                rr = r * (1 - 0.72 * t)
                c = mix(BG_BOT, col, 0.4 + 0.6 * t)
                oid = self.cv.create_oval(-rr, -rr, rr, rr, fill=c, outline="",
                                          tags="blob")
                ids.append((oid, rr))
            self.blob_ids.append(ids)
            self.blob_specs.append((fx, fy, r))

    def _build_bubbles(self):
        self.cv.delete("bubble")
        self.bubble_ids = []
        self.bubbles = []
        for _ in range(16):
            x = random.uniform(0, self.W)
            y = random.uniform(0, self.H)
            r = random.uniform(2, 6)
            sp = random.uniform(0.25, 0.8)
            oid = self.cv.create_oval(x - r, y - r, x + r, y + r, outline="#9fd0ff",
                                      fill="", tags="bubble")
            self.bubble_ids.append(oid)
            self.bubbles.append([x, y, r, sp])

    # ---------- controls (entry, buttons, slider, themes) ----------

    def _build_controls(self):
        self.cv.delete("ctrl")
        self._btn_items = []
        rx, ry, rw, rh = self.layout["right"]
        if self.entry is not None:
            self.entry.destroy()
        if getattr(self, "entry_win", None) is not None:
            self.cv.delete(self.entry_win)
        self.entry = tk.Entry(self.root, font=("Arial", 13), justify="center",
                              bg="#0a1730", fg=TEXT, insertbackground=TEXT,
                              relief="flat", highlightthickness=1,
                              highlightbackground=GLASS_EDGE,
                              highlightcolor=self.theme["accent"])
        self.entry.bind("<Return>", lambda e: self.push())
        self.entry_win = self.cv.create_window(rx + rw / 2, ry + 58,
                                               window=self.entry, width=rw - 36,
                                               height=34)
        cols, rows = 2, 7
        bw = (rw - 36 - 10) / cols
        bh = 38
        y0 = ry + 96
        self.btn_boxes = {}
        for i, (label, action) in enumerate(BUTTONS):
            cx = rx + 18 + (i % cols) * (bw + 10)
            cy = y0 + (i // cols) * (bh + 10)
            ids = self._make_button(cx, cy, bw, bh, label, action,
                                    tint=BTN_TINTS.get(action))
            self.btn_boxes[action] = (cx, cy, cx + bw, cy + bh, ids)
        sy = y0 + rows * (bh + 10) + 18
        self.cv.create_text(rx + rw / 2, sy, text="ANIMATION SPEED",
                            font=("Arial", 9, "bold"), fill=MUTED, tags="ctrl")
        self.slider = (rx + 30, sy + 22, rx + rw - 30)
        x1, yy, x2 = self.slider
        self.cv.create_line(x1, yy, x2, yy, fill=GLASS_EDGE, width=4, tags="ctrl")
        self.slider_fill = self.cv.create_line(x1, yy, x1, yy,
                                               fill=self.theme["accent"], width=4,
                                               tags="ctrl")
        self.knob = self.cv.create_oval(0, 0, 0, 0, fill="#ffffff",
                                        outline=self.theme["accent"], width=2,
                                        tags="ctrl")
        self._draw_slider()
        self.cv.tag_bind(self.knob, "<B1-Motion>", self._slider_drag)
        self.cv.tag_bind(self.knob, "<Button-1>", self._slider_drag)
        ty = sy + 52
        self.cv.create_text(rx + rw / 2, ty, text="THEME", font=("Arial", 9, "bold"),
                            fill=MUTED, tags="ctrl")
        pw = (rw - 36 - 20) / 3
        for i, name in enumerate(THEMES):
            px = rx + 18 + i * (pw + 10)
            ids = self._make_button(px, ty + 10, pw, 28, name, "theme:" + name)
            self.btn_boxes["theme:" + name] = (px, ty + 10, px + pw, ty + 38, ids)
        # small note card filling the bottom of the panel
        ny = ry + rh - 118
        self.glass_panel(rx + 18, ny, rw - 36, 100, r=14,
                         fill=mix(GLASS, self.theme["accent"], 0.08), tags="ctrl")
        self.cv.create_text(rx + rw / 2, ny + 18, text="LIFO PRINCIPLE",
                            font=("Arial", 10, "bold"), fill=self.theme["accent"],
                            tags="ctrl")
        self.cv.create_text(rx + rw / 2, ny + 44,
                            text="Last In, First Out — the last element\n"
                                 "pushed is the first one popped.",
                            font=("Arial", 9), fill=TEXT, justify="center", tags="ctrl")
        self.cv.create_text(rx + rw / 2, ny + 82,
                            text="Push / Pop / Peek: O(1)   ·   Search: O(n)",
                            font=("Arial", 9, "bold"), fill=MUTED, tags="ctrl")

    def _make_button(self, x, y, w, h, label, action, tint=None):
        th = self.theme
        tint = tint or th["accent"]
        fill = mix(GLASS, tint, 0.34)
        ids = {"_tint": tint}
        ids["shadow"] = self.cv.create_polygon(
            round_rect_points(x + 2, y + 3, x + w + 2, y + h + 3, 12),
            fill="#01030a", outline="", tags="ctrl")
        ids["body"] = self.cv.create_polygon(
            round_rect_points(x, y, x + w, y + h, 12),
            fill=fill, outline=mix(tint, "#ffffff", 0.2), width=1, tags="ctrl")
        ids["shine"] = self.cv.create_line(x + 12, y + 2, x + w - 12, y + 2,
                                           fill=mix(fill, "#ffffff", 0.5), width=1,
                                           tags="ctrl")
        ids["text"] = self.cv.create_text(x + w / 2, y + h / 2, text=label,
                                          font=("Arial", 10, "bold"), fill=TEXT,
                                          tags="ctrl")
        self._btn_items.append(ids)
        for key, iid in ids.items():
            if key.startswith("_"):
                continue
            self.cv.tag_bind(iid, "<Button-1>", lambda e, a=action: self._on_button(a))
            self.cv.tag_bind(iid, "<Enter>", lambda e, i2=ids: self._btn_hover(i2, True))
            self.cv.tag_bind(iid, "<Leave>", lambda e, i2=ids: self._btn_hover(i2, False))
        return ids

    def _btn_hover(self, ids, on):
        tint = ids.get("_tint", self.theme["accent"])
        fill = mix(GLASS, tint, 0.58 if on else 0.34)
        self.cv.itemconfigure(ids["body"], fill=fill)

    def _draw_slider(self):
        x1, yy, x2 = self.slider
        frac = (self.speed - 1) / 2
        kx = x1 + frac * (x2 - x1)
        self.cv.coords(self.slider_fill, x1, yy, kx, yy)
        self.cv.coords(self.knob, kx - 8, yy - 8, kx + 8, yy + 8)
        self.cv.tag_raise(self.knob)

    def _slider_drag(self, e):
        x1, yy, x2 = self.slider
        frac = min(1, max(0, (e.x - x1) / (x2 - x1)))
        self.speed = 1 + round(frac * 2)
        self._draw_slider()

    # ---------- status / stats / history / graph ----------

    def set_status(self, msg, color=GREEN, info=""):
        self.cv.itemconfigure(self.status_id, text=msg, fill=color)
        self.cv.itemconfigure(self.info_id, text=info)

    def log(self, msg):
        self.history_lines.append(f"{time.strftime('%H:%M:%S')}  |  {msg}")
        self.history_lines = self.history_lines[-5:]
        self._draw_history()

    def _draw_history(self):
        if hasattr(self, "hist_id"):
            self.cv.itemconfigure(self.hist_id, text="\n".join(self.history_lines))

    def _refresh_stats(self):
        vals = [str(len(self.items)),
                self.items[-1]["value"] if self.items else "—",
                str(self.push_count), str(self.pop_count), str(self.peak)]
        for iid, v in zip(self.stat_ids, vals):
            self.cv.itemconfigure(iid, text=v)
        cx, cy, cw2, ch2 = self.layout["cap"]
        n = len(self.items)
        if n:
            w = cw2 * n / MAX_SIZE
            self.cv.coords(self.cap_fill, *round_rect_points(cx, cy, cx + w, cy + ch2, 6))
            self.cv.itemconfigure(self.cap_fill, fill=RED if n == MAX_SIZE else GREEN)
        else:
            self.cv.coords(self.cap_fill, cx, cy, cx, cy)
        self.cv.itemconfigure(self.cap_text, text=f"CAPACITY {n}/{MAX_SIZE}")
        self.cv.tag_raise(self.cap_text)

    def _draw_graph(self):
        for iid in getattr(self, "graph_ids", []):
            self.cv.delete(iid)
        self.graph_ids = []
        gx, gy, gw, gh = self.layout["graph"]
        x1, y1, x2, y2 = gx + 16, gy + 34, gx + gw - 16, gy + gh - 14
        hist = self.size_history[-24:]
        if len(hist) < 2:
            hist = [0] + hist
        pts = []
        for i, v in enumerate(hist):
            px = x1 + (x2 - x1) * i / (len(hist) - 1)
            py = y2 - (y2 - y1) * v / MAX_SIZE
            pts += [px, py]
        area = pts + [x2, y2, x1, y2]
        self.graph_ids.append(self.cv.create_polygon(
            area, fill=mix(BG_BOT, self.theme["accent"], 0.25), outline=""))
        self.graph_ids.append(self.cv.create_line(
            *pts, fill=self.theme["accent"], width=2, smooth=True))
        self.graph_ids.append(self.cv.create_text(
            x1, gy + 26, text=f"Current: {len(self.items)}", anchor="w",
            font=("Arial", 9, "bold"), fill=YELLOW))

    def toast(self, msg, color=YELLOW):
        if self.toast_id:
            for iid in self.toast_id:
                self.cv.delete(iid)
        lx, ly, lw, lh = self.layout["left"]
        x, y = lx + lw / 2, ly + 56
        w = max(230, len(msg) * 8 + 44)
        bg = self.cv.create_polygon(
            round_rect_points(x - w / 2, y - 16, x + w / 2, y + 16, 16),
            fill=mix(GLASS, color, 0.25), outline=color, width=1)
        tx = self.cv.create_text(x, y, text=msg, font=("Arial", 11, "bold"), fill=TEXT)
        self.toast_id = [bg, tx]
        self.root.after(1900, self._toast_clear)

    def _toast_clear(self):
        if self.toast_id:
            for iid in self.toast_id:
                self.cv.delete(iid)
            self.toast_id = None

    # ---------- stack boxes ----------

    def _slot_y(self, index):
        """Top y of the box sitting at position index (0 = bottom)."""
        lay = self.layout
        return lay["stack_base"] - (index + 1) * (lay["box_h"] + GAP) + GAP

    def _make_box(self, value, index):
        lay = self.layout
        th = self.theme
        x = lay["box_x"]
        w = lay["box_w"]
        h = lay["box_h"]
        target = self._slot_y(index)
        ids = {}
        ids["refl"] = self.cv.create_polygon([0, 0, 1, 0, 1, 1],
                                              fill=mix(th["box"], BG_BOT, 0.55),
                                              outline="")
        ids["shadow"] = self.cv.create_polygon([0, 0, 1, 0, 1, 1], fill="#01030a", outline="")
        ids["glow"] = self.cv.create_polygon([0, 0, 1, 0, 1, 1], fill="", outline=th["accent"], width=2)
        ids["body"] = self.cv.create_polygon([0, 0, 1, 0, 1, 1], fill=th["box"], outline="#bfe3ff",
                                             width=1)
        ids["mid"] = self.cv.create_polygon([0, 0, 1, 0, 1, 1],
                                             fill=mix(th["box"], "#ffffff", 0.10),
                                             outline="")
        ids["shine"] = self.cv.create_polygon([0, 0, 1, 0, 1, 1],
                                               fill=mix(th["box_top"], "#ffffff", 0.18),
                                               outline="")
        ids["value"] = self.cv.create_text(0, 0, text=value, font=("Arial", 15, "bold"),
                                           fill="#ffffff")
        ids["addr"] = self.cv.create_text(0, 0, text="", font=("Consolas", 8),
                                          fill="#cfe6ff")
        ids["idx"] = self.cv.create_text(0, 0, text=str(index), font=("Arial", 10, "bold"),
                                         fill=YELLOW)
        ids["top"] = self.cv.create_text(0, 0, text="", font=("Arial", 11, "bold"),
                                         fill=GREEN)
        box = {"value": value, "y": target - 110, "vy": 0.0, "target": target,
               "ids": ids, "dying": False}
        self._draw_box(box, index)
        return box

    def _draw_box(self, box, index):
        lay = self.layout
        x = lay["box_x"]
        w = lay["box_w"]
        h = lay["box_h"]
        y = box["y"]
        ids = box["ids"]
        self.cv.coords(ids["shadow"], *round_rect_points(x + 4, y + 5, x + w + 4,
                                                         y + h + 5, 13))
        self.cv.coords(ids["body"], *round_rect_points(x, y, x + w, y + h, 13))
        self.cv.coords(ids["mid"], *round_rect_points(x + 2, y + h * 0.30, x + w - 2,
                                                      y + h * 0.74, 10))
        self.cv.coords(ids["shine"], *round_rect_points(x + 3, y + 3, x + w - 3,
                                                        y + h * 0.32, 10))
        floor = lay["stack_base"] + 6
        if index == 0 and not box["dying"]:
            self.cv.coords(ids["refl"], *round_rect_points(x, floor + 3, x + w,
                                                           floor + 17, 6))
            self.cv.itemconfigure(ids["refl"], state="normal")
        else:
            self.cv.itemconfigure(ids["refl"], state="hidden")
        lo, hi = RAMPS[self.theme_name]
        frac = index / (MAX_SIZE - 1)
        body_c = mix(lo, hi, frac)
        self.cv.itemconfigure(ids["body"], fill=body_c)
        self.cv.itemconfigure(ids["mid"], fill=mix(body_c, "#ffffff", 0.10))
        self.cv.itemconfigure(ids["shine"], fill=mix(body_c, "#ffffff", 0.30))
        self.cv.itemconfigure(ids["refl"], fill=mix(body_c, BG_BOT, 0.55))
        self.cv.coords(ids["glow"], *round_rect_points(x - 3, y - 3, x + w + 3,
                                                       y + h + 3, 15))
        self.cv.itemconfigure(ids["glow"], state="normal" if index == len(self.items) - 1
                              and not box["dying"] else "hidden")
        self.cv.coords(ids["value"], x + w / 2, y + h / 2 - 6)
        self.cv.coords(ids["addr"], x + w / 2, y + h / 2 + 12)
        self.cv.itemconfigure(ids["addr"], text="0x%04X" % (0x7F00 + index * 16))
        self.cv.coords(ids["idx"], x - 16, y + h / 2)
        self.cv.itemconfigure(ids["idx"], text=str(index))
        self.cv.coords(ids["top"], x + w + 36, y + h / 2)
        self.cv.itemconfigure(ids["top"],
                              text="<- TOP" if index == len(self.items) - 1
                              and not box["dying"] else "")

    def _delete_box(self, box):
        for iid in box["ids"].values():
            self.cv.delete(iid)

    def _retarget(self):
        for i, box in enumerate(self.items):
            box["target"] = self._slot_y(i)
            self._draw_box(box, i)

    # ---------- animation loop (liquid background + spring physics) ----------

    def _tick(self):
        self.t += 0.016
        # flowing liquid blobs
        for (fx, fy, r), ids in zip(self.blob_specs, self.blob_ids):
            cx = self.W * fx + math.sin(self.t * 0.31 + fx * 9) * 46
            cy = self.H * fy + math.cos(self.t * 0.23 + fy * 7) * 34
            for oid, rr in ids:
                self.cv.coords(oid, cx - rr, cy - rr, cx + rr, cy + rr)
        # rising bubbles
        for oid, b in zip(self.bubble_ids, self.bubbles):
            b[1] -= b[3]
            b[0] += math.sin(self.t * 1.4 + b[1] * 0.02) * 0.3
            if b[1] < -8:
                b[1] = self.H + 8
                b[0] = random.uniform(0, self.W)
            self.cv.coords(oid, b[0] - b[2], b[1] - b[2], b[0] + b[2], b[1] + b[2])
        if self.items:
            top = self.items[-1]
            if not top["dying"]:
                self.cv.itemconfigure(top["ids"]["glow"],
                                      width=int(2 + (math.sin(self.t * 3) + 1) * 0.75))
        # spring physics for the stack boxes — soft, liquid landing
        stiff = 0.14 + 0.05 * self.speed
        damp = 0.74 - 0.04 * self.speed
        alive = []
        for i, box in enumerate(self.items):
            box["vy"] = (box["vy"] + (box["target"] - box["y"]) * stiff) * damp
            box["y"] += box["vy"]
            if box["dying"] and box["y"] < box["target"] + 4:
                self._delete_box(box)
                continue
            alive.append(box)
            self._draw_box(box, len(alive) - 1 if not box["dying"] else i)
        if len(alive) != len(self.items):
            self.items = alive
            self._retarget()
            self._refresh_stats()
        self.root.after(16, self._tick)

    # ---------- operations ----------

    def _busy(self):
        return self.modal is not None

    def _on_button(self, action):
        if action.startswith("theme:"):
            self.set_theme(action.split(":", 1)[1])
            return
        if self._busy():
            return
        getattr(self, action)()

    def values(self):
        return [b["value"] for b in self.items if not b["dying"]]

    def _push_value(self, value, after=None):
        if len(self.values()) >= MAX_SIZE:
            self.set_status("STACK OVERFLOW!", RED,
                            "Push failed: stack is full | Max size is 9")
            self.toast("Overflow — stack is full (9/9)", RED)
            self.log(f"PUSH {value} FAILED (overflow)")
            return False
        box = self._make_box(value, len(self.items))
        self.items.append(box)
        self.push_count += 1
        self.peak = max(self.peak, len(self.items))
        self.size_history.append(len(self.items))
        self.set_status(f"PUSHED  '{value}'", GREEN,
                        "Push: element is added on the TOP | Time O(1) | Space O(1)")
        self.log(f"PUSH {value}  (size={len(self.items)})")
        self._refresh_stats()
        self._draw_graph()
        if after:
            self.root.after(420, after)
        return True

    def push(self):
        value = self.entry.get().strip()
        if value == "":
            self.toast("Type a value first", RED)
            return
        self.entry.delete(0, tk.END)
        self._push_value(value)

    def bulk_push(self):
        raw = self.entry.get().strip()
        if raw == "":
            self.toast("Type comma separated values, e.g. 1,2,3", RED)
            return
        parts = [p.strip() for p in raw.split(",") if p.strip() != ""]
        self.entry.delete(0, tk.END)

        def step(i=0):
            if i < len(parts):
                if not self._push_value(parts[i], after=lambda: step(i + 1)):
                    self.set_status("BULK PUSH STOPPED (overflow)", RED,
                                    "Remaining values did not fit in the stack")
            else:
                self.set_status(f"BULK PUSH DONE: {len(parts)} items", GREEN,
                                "Bulk Push: values pushed one by one | Time O(n)")
                self.log(f"BULK PUSH {parts}")
        step()

    def random_push(self):
        self._push_value(str(random.randint(1, 100)))

    def pop(self):
        if not self.items:
            self.set_status("STACK UNDERFLOW!", RED,
                            "Pop failed: stack is empty | Time O(1)")
            self.toast("Underflow — stack is empty", RED)
            self.log("POP FAILED (underflow)")
            return
        box = self.items.pop()
        box["dying"] = True
        box["target"] = box["y"] - 130
        self.items.append(box)          # keep during fly-out, tick removes it
        self.pop_count += 1
        self.size_history.append(len(self.values()))
        self.set_status(f"POPPED  '{box['value']}'", RED,
                        "Pop: TOP element is removed | Time O(1) | Space O(1)")
        self.log(f"POP {box['value']}  (size={len(self.values())})")
        self._refresh_stats()
        self._draw_graph()

    def peek(self):
        if not self.items:
            self.toast("Stack is empty", RED)
            return
        top = self.items[-1]
        self._flash(top)
        self.set_status(f"TOP ELEMENT:  '{top['value']}'", self.theme["accent"],
                        "Peek: only reads the TOP, nothing is removed | Time O(1)")
        self.log(f"PEEK -> {top['value']}")

    def search(self):
        value = self.entry.get().strip()
        if value == "":
            self.toast("Type the value to search", RED)
            return
        for i, box in enumerate(self.items):
            if box["value"] == value:
                self._flash(box)
                self.set_status(f"FOUND  '{value}'  at index {i}", GREEN,
                                f"Search: found at position {i} from bottom | Time O(n)")
                self.log(f"SEARCH {value} -> index {i}")
                return
        self.set_status(f"'{value}' NOT FOUND", RED,
                        "Search: value is not in the stack | Time O(n)")
        self.toast(f"'{value}' not in stack", RED)
        self.log(f"SEARCH {value} -> not found")

    def display(self):
        vals = self.values()
        txt = " -> ".join(reversed(vals)) if vals else "(empty)"
        self.set_status(f"STACK (top to bottom):  {txt}", self.theme["accent"],
                        "Display: prints the whole stack | Time O(n)")
        self.log(f"DISPLAY {vals}")

    def size(self):
        self.set_status(f"STACK SIZE:  {len(self.items)} / {MAX_SIZE}",
                        self.theme["accent"], "Size: number of elements | Time O(1)")
        self.log(f"SIZE -> {len(self.items)}")

    def reverse(self):
        if len(self.items) < 2:
            self.toast("Need at least 2 elements", RED)
            return
        self.items.reverse()
        self._retarget()
        self.set_status("STACK REVERSED", YELLOW,
                        "Reverse: order of all elements flipped | Time O(n)")
        self.log(f"REVERSE -> {self.values()}")

    def swap_top(self):
        if len(self.items) < 2:
            self.toast("Need at least 2 elements", RED)
            return
        self.items[-1], self.items[-2] = self.items[-2], self.items[-1]
        self._retarget()
        self.set_status("TOP 2 SWAPPED", YELLOW,
                        "Swap: top two elements exchanged | Time O(1)")
        self.log(f"SWAP TOP 2 -> {self.values()}")

    def clear(self):
        if not self.items:
            self.toast("Stack is already empty", RED)
            return
        for box in self.items:
            box["dying"] = True
            box["target"] = box["y"] - 160
        self.size_history.append(0)
        self.set_status("STACK CLEARED", RED,
                        "Clear: all elements removed | Time O(n)")
        self.log("CLEAR stack")
        self._refresh_stats()
        self._draw_graph()

    def toggle_demo(self):
        self.demo_on = not self.demo_on
        ids = self.btn_boxes["toggle_demo"][4]
        self.cv.itemconfigure(ids["text"],
                              text="AUTO DEMO: ON" if self.demo_on else "AUTO DEMO")
        self.set_status("AUTO DEMO ON" if self.demo_on else "AUTO DEMO OFF",
                        self.theme["accent"],
                        "Demo: push / pop keep running on their own")
        self.log("DEMO " + ("ON" if self.demo_on else "OFF"))
        if self.demo_on:
            self._demo_step()

    def _demo_step(self):
        if not self.demo_on:
            return
        if len(self.values()) == 0 or (len(self.values()) < MAX_SIZE
                                       and random.random() < 0.62):
            self._push_value(str(random.randint(1, 100)))
        else:
            self.pop()
        self.root.after(1100, self._demo_step)

    def _flash(self, box):
        body = box["ids"]["body"]
        old = self.cv.itemcget(body, "outline")
        self.cv.itemconfigure(body, outline=YELLOW, width=3)
        self.root.after(1600, lambda: self.cv.itemconfigure(body, outline=old, width=1))

    # ---------- index dialog (glass modal) ----------

    def edit_index(self):
        self._index_dialog("EDIT INDEX", insert=False)

    def insert_index(self):
        self._index_dialog("INSERT INDEX", insert=True)

    def _index_dialog(self, title, insert):
        if not self.items and not insert:
            self.toast("Stack is empty", RED)
            return
        W, H = self.W, self.H
        ids = []
        ids.append(self.cv.create_rectangle(0, 0, W, H, fill="#02040c", outline="",
                                            stipple="gray50"))
        w, h = 320, 218
        x, y = (W - w) / 2, (H - h) / 2
        ids += self.glass_panel(x, y, w, h, r=18)
        ids.append(self.cv.create_text(x + w / 2, y + 30, text=title,
                                       font=("Arial", 14, "bold"),
                                       fill=self.theme["accent"]))
        ids.append(self.cv.create_text(x + 52, y + 74, text="Index:",
                                       font=("Arial", 11, "bold"), fill=TEXT))
        ids.append(self.cv.create_text(x + 52, y + 116, text="Value:",
                                       font=("Arial", 11, "bold"), fill=TEXT))
        e_idx = tk.Entry(self.root, font=("Arial", 12), justify="center", width=10,
                         bg="#0a1730", fg=TEXT, insertbackground=TEXT, relief="flat",
                         highlightthickness=1, highlightbackground=GLASS_EDGE)
        e_val = tk.Entry(self.root, font=("Arial", 12), justify="center", width=10,
                         bg="#0a1730", fg=TEXT, insertbackground=TEXT, relief="flat",
                         highlightthickness=1, highlightbackground=GLASS_EDGE)
        w1 = self.cv.create_window(x + 190, y + 74, window=e_idx, width=130, height=30)
        w2 = self.cv.create_window(x + 190, y + 116, window=e_val, width=130, height=30)
        e_idx.focus_set()
        self.modal = {"ids": ids, "wins": [w1, w2], "widgets": [e_idx, e_val]}
        ok = self._make_button(x + 36, y + h - 52, 110, 34, "OK", "__ok__")
        no = self._make_button(x + w - 146, y + h - 52, 110, 34, "CANCEL", "__cancel__")
        self.modal["btns"] = [ok, no]
        for iid in ok.values():
            if isinstance(iid, int):
                self.cv.tag_bind(iid, "<Button-1>",
                                 lambda e: self._dialog_ok(insert, e_idx, e_val))
        for iid in no.values():
            if isinstance(iid, int):
                self.cv.tag_bind(iid, "<Button-1>", lambda e: self._close_dialog())

    def _close_dialog(self):
        if not self.modal:
            return
        for iid in self.modal["ids"]:
            self.cv.delete(iid)
        for wid in self.modal["wins"]:
            self.cv.delete(wid)
        for wd in self.modal["widgets"]:
            wd.destroy()
        for btn in self.modal["btns"]:
            for iid in btn.values():
                if isinstance(iid, int):
                    self.cv.delete(iid)
        self.modal = None

    def _dialog_ok(self, insert, e_idx, e_val):
        try:
            idx = int(e_idx.get().strip())
        except ValueError:
            messagebox.showwarning("Invalid", "Index must be a number.")
            return
        value = e_val.get().strip()
        if value == "":
            messagebox.showwarning("Empty", "Value cannot be empty.")
            return
        n = len(self.items)
        if insert:
            if idx < 0 or idx > n:
                messagebox.showwarning("Out of range", f"Index must be 0 to {n}.")
                return
            if n >= MAX_SIZE:
                self.toast("Overflow — stack is full (9/9)", RED)
                self._close_dialog()
                return
            box = self._make_box(value, idx)
            self.items.insert(idx, box)
            self.push_count += 1
            self.peak = max(self.peak, len(self.items))
            self.size_history.append(len(self.items))
            self._retarget()
            self.set_status(f"INSERTED  '{value}'  at index {idx}", GREEN,
                            "Insert: elements above shift up | Time O(n)")
            self.log(f"INSERT {value} @ {idx}  (size={len(self.items)})")
        else:
            if idx < 0 or idx >= n:
                messagebox.showwarning("Out of range", f"Index must be 0 to {n - 1}.")
                return
            self.items[idx]["value"] = value
            self.cv.itemconfigure(self.items[idx]["ids"]["value"], text=value)
            self.set_status(f"EDITED index {idx} -> '{value}'", GREEN,
                            "Edit: value replaced in place | Time O(1)")
            self.log(f"EDIT @ {idx} -> {value}")
        self._refresh_stats()
        self._draw_graph()
        self._close_dialog()

    # ---------- theme / resize ----------

    def set_theme(self, name):
        self.theme_name = name
        self.theme = THEMES[name]
        self._build_static()
        self._build_controls()
        for i, box in enumerate(self.items):
            self.cv.itemconfigure(box["ids"]["glow"], outline=self.theme["accent"])
            self._draw_box(box, i)
        self.set_status(f"THEME: {name.upper()}", self.theme["accent"],
                        "Colour theme changed")
        self.log(f"THEME -> {name}")

    def _on_resize(self, e):
        if e.widget is not self.root:
            return
        if abs(e.width - self.W) < 4 and abs(e.height - self.H) < 4:
            return
        self.W, self.H = e.width, e.height
        self._close_dialog()
        self._build_static()
        self._build_controls()
        self._retarget()


root = tk.Tk()
app = StackVisualizer(root)
root.mainloop()
