import tkinter as tk
from tkinter import messagebox, ttk

# ================= THEME =================

BG       = "#1e1e2e"
PANEL    = "#2a2a3d"
CARD     = "#313147"
ACCENT   = "#7c6af7"
FG       = "#e0e0f0"
MUTED    = "#6e6e8a"
HIT_COL  = "#5ddbb4"
MISS_COL = "#f4756a"
BORDER   = "#3d3d5c"
ENTRY_BG = "#252538"
EMPTY_BG = "#252538"
ACTIVE   = "#f5c542"

FONT_TITLE = ("Segoe UI", 18, "bold")
FONT_LABEL = ("Segoe UI", 10)
FONT_ENTRY = ("Segoe UI", 11)
FONT_MONO  = ("Courier New", 10)
FONT_STAT  = ("Segoe UI", 20, "bold")
FONT_SMLBL = ("Segoe UI", 9)
FONT_BTN   = ("Segoe UI", 11, "bold")
FONT_RADIO = ("Segoe UI", 10)
FONT_GRID  = ("Courier New", 9, "bold")

# ================= STEP GENERATORS =================

def steps_direct(cache_size, addresses):
    cache = [-1] * cache_size
    for addr in addresses:
        index = addr % cache_size
        if cache[index] == addr:
            yield ("hit",  list(cache), index, addr)
        else:
            cache[index] = addr
            yield ("miss", list(cache), index, addr)

def steps_fifo(cache_size, addresses):
    cache = []
    for addr in addresses:
        if addr in cache:
            yield ("hit",  list(cache), cache.index(addr), addr)
        else:
            if len(cache) < cache_size:
                cache.append(addr)
                yield ("miss", list(cache), len(cache)-1, addr)
            else:
                cache.pop(0)
                cache.append(addr)
                yield ("miss", list(cache), len(cache)-1, addr)

def steps_lru(cache_size, addresses):
    cache = []
    for addr in addresses:
        if addr in cache:
            cache.remove(addr)
            cache.append(addr)
            yield ("hit",  list(cache), len(cache)-1, addr)
        else:
            if len(cache) < cache_size:
                cache.append(addr)
                yield ("miss", list(cache), len(cache)-1, addr)
            else:
                cache.pop(0)
                cache.append(addr)
                yield ("miss", list(cache), len(cache)-1, addr)

def steps_set(cache_size, addresses, set_size):
    num_sets = cache_size // set_size
    cache = [[] for _ in range(num_sets)]
    for addr in addresses:
        s = addr % num_sets
        if addr in cache[s]:
            idx = cache[s].index(addr)  
            yield ("hit", [list(c) for c in cache], s, idx, addr)
        else:
            if len(cache[s]) < set_size:
                cache[s].append(addr)
                idx = len(cache[s]) - 1
            else:
                cache[s].pop(0)
                cache[s].append(addr)
                idx = len(cache[s]) - 1

            yield ("miss", [list(c) for c in cache], s, idx, addr)

# ================= SIMULATION STATE =================

sim_steps   = []
sim_index   = 0
sim_hits    = 0
sim_misses  = 0
sim_running = False
auto_id     = None

# ================= GRID =================

CELL_W = 70
CELL_H = 36
CELL_PAD = 6

def build_grid(cache_size, method, set_size=1):
    grid_canvas.delete("all")
    grid_canvas.grid_items = {}

    if method == "Set Associative":
        num_sets = cache_size // set_size
        cols = set_size
        rows = num_sets
        cw = max(260, cols * (CELL_W + CELL_PAD) + 60)
        ch = rows * (CELL_H + CELL_PAD) + 50
        grid_canvas.config(scrollregion=(0, 0, cw, ch))
        grid_canvas.create_text(cw//2, 14, text="cache grid  (set associative)",
                                fill=MUTED, font=FONT_SMLBL)
        for r in range(rows):
            grid_canvas.create_text(20, 30 + r*(CELL_H+CELL_PAD) + CELL_H//2,
                                    text=f"S{r}", fill=MUTED, font=FONT_GRID, anchor="w")
            for c in range(cols):
                x = 40 + c*(CELL_W+CELL_PAD)
                y = 28 + r*(CELL_H+CELL_PAD)
                rect = grid_canvas.create_rectangle(x, y, x+CELL_W, y+CELL_H,
                                                    fill=EMPTY_BG, outline=BORDER, width=1)
                lbl  = grid_canvas.create_text(x+CELL_W//2, y+CELL_H//2,
                                               text="—", fill=MUTED, font=FONT_GRID)
                grid_canvas.grid_items[(r, c)] = (rect, lbl)
    else:
        rows = cache_size
        cw = CELL_W + 80
        ch = rows * (CELL_H + CELL_PAD) + 50
        grid_canvas.config(scrollregion=(0, 0, cw, ch))
        grid_canvas.create_text(cw//2, 14, text="cache grid",
                                fill=MUTED, font=FONT_SMLBL)
        for r in range(rows):
            grid_canvas.create_text(20, 30 + r*(CELL_H+CELL_PAD) + CELL_H//2,
                                    text=f"{r}", fill=MUTED, font=FONT_GRID, anchor="w")
            x = 36
            y = 28 + r*(CELL_H+CELL_PAD)
            rect = grid_canvas.create_rectangle(x, y, x+CELL_W, y+CELL_H,
                                                fill=EMPTY_BG, outline=BORDER, width=1)
            lbl  = grid_canvas.create_text(x+CELL_W//2, y+CELL_H//2,
                                           text="—", fill=MUTED, font=FONT_GRID)
            grid_canvas.grid_items[r] = (rect, lbl)


def update_grid(event, cache_snap, affected, block_idx, addr, method):
    items = grid_canvas.grid_items
    color = HIT_COL if event == "hit" else MISS_COL

    if method == "Set Associative":
        for (r, c), (rect, lbl) in items.items():
            if r < len(cache_snap) and c < len(cache_snap[r]):
                val = cache_snap[r][c]
            else:
                val = None

            if val is not None:
                grid_canvas.itemconfig(rect, fill=CARD, outline=BORDER)
                grid_canvas.itemconfig(lbl,  text=str(val), fill=FG)
            else:
                grid_canvas.itemconfig(rect, fill=EMPTY_BG, outline=BORDER)
                grid_canvas.itemconfig(lbl,  text="—", fill=MUTED)

        r = affected
    
        if r < len(cache_snap):
            c = block_idx
            if (r, c) in items:
                rect, lbl = items[(r, c)]
                grid_canvas.itemconfig(rect, fill=color, outline=color)
                grid_canvas.itemconfig(lbl,  text=str(addr), fill=BG)
            root.after(600, lambda r=r, c=c, v=addr: _fade_cell((r,c), v))
    else:
        for idx, (rect, lbl) in items.items():
            if idx < len(cache_snap):
                val = cache_snap[idx]
            else:
                val = None

            if val == -1 or val is None:
                grid_canvas.itemconfig(rect, fill=EMPTY_BG, outline=BORDER)
                grid_canvas.itemconfig(lbl,  text="—", fill=MUTED)
            else:
                grid_canvas.itemconfig(rect, fill=CARD, outline=BORDER)
                grid_canvas.itemconfig(lbl,  text=str(val), fill=FG)

        if affected in items and affected < len(cache_snap):
            rect, lbl = items[affected]
            grid_canvas.itemconfig(rect, fill=color, outline=color)
            grid_canvas.itemconfig(lbl,  text=str(addr), fill=BG)
            root.after(600, lambda k=affected, v=addr: _fade_cell(k, v))


def _fade_cell(key, val):
    items = grid_canvas.grid_items
    if key in items:
        rect, lbl = items[key]
        grid_canvas.itemconfig(rect, fill=CARD, outline=BORDER)
        grid_canvas.itemconfig(lbl,  text=str(val), fill=FG)


# ================= STEP LOGIC =================

def init_simulation():
    global sim_steps, sim_index, sim_hits, sim_misses, sim_running, auto_id

    if auto_id:
        root.after_cancel(auto_id)
        auto_id = None

    try:
        cache_size = int(entry_cache.get())
        addresses  = list(map(int, entry_address.get().split()))
        method     = method_var.get()
        if cache_size <= 0 or not addresses:
            raise ValueError
    except:
        messagebox.showerror("Error", "Enter a valid cache size and at least one address.")
        return False

    set_size = 1
    if method == "Set Associative":
        try:
            set_size = int(entry_set.get())
            if set_size <= 0 or cache_size % set_size != 0:
                raise ValueError
        except:
            messagebox.showerror("Error", "Set size must divide cache size evenly.")
            return False

    gen_map = {
        "Direct":           lambda: steps_direct(cache_size, addresses),
        "Associative FIFO": lambda: steps_fifo(cache_size, addresses),
        "Associative LRU":  lambda: steps_lru(cache_size, addresses),
        "Set Associative":  lambda: steps_set(cache_size, addresses, set_size),
    }
    sim_steps   = list(gen_map[method]())
    sim_index   = 0
    sim_hits    = 0
    sim_misses  = 0
    sim_running = True

    text_output.config(state=tk.NORMAL)
    text_output.delete(1.0, tk.END)
    text_output.config(state=tk.DISABLED)
    for lbl in (lbl_hits, lbl_misses, lbl_hit_ratio, lbl_miss_ratio):
        lbl.config(text="0" if lbl in (lbl_hits, lbl_misses) else "—")
    hit_bar["value"]  = 0
    miss_bar["value"] = 0
    lbl_addr_now.config(text="—", fg=FG)
    lbl_event_now.config(text="", fg=FG)

    build_grid(cache_size, method, set_size)
    btn_step.config(state=tk.NORMAL)
    btn_auto.config(state=tk.NORMAL, text="▶▶  Auto Run", command=auto_run)
    return True


def do_step():
    global sim_index, sim_hits, sim_misses

    if sim_index >= len(sim_steps):
        finish_simulation()
        return

    method = method_var.get()
    step = sim_steps[sim_index]

    if len(step) == 5:
        event, cache_snap, affected, block_idx, addr = step
    else:
        event, cache_snap, block_idx, addr = step
        affected = block_idx  

    if event == "hit":
        sim_hits += 1
    else:
        sim_misses += 1

    total     = sim_index + 1
    hit_ratio = sim_hits / total

    lbl_addr_now.config(text=f"Address:  {addr}", fg=ACTIVE)
    lbl_event_now.config(
        text="✔  HIT" if event == "hit" else "✘  MISS",
        fg=HIT_COL if event == "hit" else MISS_COL
    )

    update_grid(event, cache_snap, affected, block_idx, addr, method)

    line = f"  [{sim_index+1:>3}]  addr={addr:<5}  {'HIT ' if event=='hit' else 'MISS'}\n"
    text_output.config(state=tk.NORMAL)
    text_output.insert(tk.END, line,
                       "hit_tag" if event == "hit" else "miss_tag")
    text_output.see(tk.END)
    text_output.config(state=tk.DISABLED)

    lbl_hits.config(text=str(sim_hits))
    lbl_misses.config(text=str(sim_misses))
    lbl_hit_ratio.config(text=f"{hit_ratio:.2%}")
    lbl_miss_ratio.config(text=f"{(1-hit_ratio):.2%}")
    hit_bar["value"]  = hit_ratio * 100
    miss_bar["value"] = (1 - hit_ratio) * 100

    sim_index += 1
    if sim_index >= len(sim_steps):
        root.after(300, finish_simulation)


def finish_simulation():
    global sim_running, auto_id
    if auto_id:
        root.after_cancel(auto_id)
        auto_id = None
    sim_running = False
    btn_step.config(state=tk.DISABLED)
    btn_auto.config(state=tk.DISABLED, text="✔  Done")
    lbl_addr_now.config(text="Simulation complete", fg=HIT_COL)
    lbl_event_now.config(text="")


def step_clicked():
    global sim_running
    if not sim_running:
        if not init_simulation():
            return
    do_step()


def auto_run():
    global auto_id
    speed = int(speed_var.get())
    delay = {1: 1200, 2: 700, 3: 350, 4: 120}[speed]
    if not sim_running:
        if not init_simulation():
            return
    btn_auto.config(text="⏸  Pause", command=pause_auto)
    _auto_loop(delay)


def _auto_loop(delay):
    global auto_id
    if not sim_running or sim_index >= len(sim_steps):
        return
    do_step()
    if sim_index < len(sim_steps):
        auto_id = root.after(delay, lambda: _auto_loop(delay))


def pause_auto():
    global auto_id
    if auto_id:
        root.after_cancel(auto_id)
        auto_id = None
    btn_auto.config(text="▶▶  Resume", command=auto_run)


def run_simulation():
    global sim_running
    sim_running = False
    if init_simulation():
        auto_run()


def clear_all():
    global sim_running, auto_id, sim_steps, sim_index
    if auto_id:
        root.after_cancel(auto_id)
        auto_id = None
    sim_running = False
    sim_steps   = []
    sim_index   = 0
    for e in (entry_cache, entry_address, entry_set):
        e.delete(0, tk.END)
    text_output.config(state=tk.NORMAL)
    text_output.delete(1.0, tk.END)
    text_output.config(state=tk.DISABLED)
    for lbl in (lbl_hits, lbl_misses, lbl_hit_ratio, lbl_miss_ratio):
        lbl.config(text="—")
    hit_bar["value"]  = 0
    miss_bar["value"] = 0
    lbl_addr_now.config(text="—", fg=FG)
    lbl_event_now.config(text="", fg=FG)
    grid_canvas.delete("all")
    btn_step.config(state=tk.DISABLED)
    btn_auto.config(state=tk.NORMAL, text="▶▶  Auto Run", command=auto_run)


def toggle_set_entry(*args):
    if method_var.get() == "Set Associative":
        entry_set.config(state=tk.NORMAL, fg=FG)
        lbl_set.config(fg=FG)
    else:
        entry_set.config(state=tk.DISABLED, fg=MUTED)
        lbl_set.config(fg=MUTED)


# ================= ROOT =================

root = tk.Tk()
root.title("Cache Memory Simulator")
root.geometry("980x800")
root.configure(bg=BG)
root.resizable(True, True)

style = ttk.Style()
style.theme_use("clam")
style.configure("Hit.Horizontal.TProgressbar",
                troughcolor=CARD, background=HIT_COL,
                bordercolor=CARD, lightcolor=HIT_COL, darkcolor=HIT_COL)
style.configure("Miss.Horizontal.TProgressbar",
                troughcolor=CARD, background=MISS_COL,
                bordercolor=CARD, lightcolor=MISS_COL, darkcolor=MISS_COL)

# ── Header ──────────────────────────────────────────
header = tk.Frame(root, bg=BG)
header.pack(fill=tk.X, padx=24, pady=(16, 6))
tk.Label(header, text="Cache Memory Simulator",
         font=FONT_TITLE, bg=BG, fg=FG).pack(side=tk.LEFT)
tk.Label(header, text="Computer Architecture & Organization",
         font=FONT_SMLBL, bg=BG, fg=MUTED).pack(side=tk.LEFT, padx=(12,0), pady=(6,0))

# ── Top row: config | method | grid ─────────────────
top = tk.Frame(root, bg=BG)
top.pack(fill=tk.BOTH, expand=False, padx=24, pady=4)

# Config
config_frame = tk.Frame(top, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
config_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0,8))

tk.Label(config_frame, text="Configuration", font=("Segoe UI", 11, "bold"),
         bg=PANEL, fg=ACCENT).pack(anchor=tk.W, padx=16, pady=(12,4))

def make_field(parent, label_text):
    row = tk.Frame(parent, bg=PANEL)
    row.pack(fill=tk.X, padx=16, pady=4)
    tk.Label(row, text=label_text, font=FONT_LABEL, bg=PANEL, fg=FG).pack(anchor=tk.W)
    e = tk.Entry(row, font=FONT_ENTRY, bg=ENTRY_BG, fg=FG,
                 insertbackground=FG, relief=tk.FLAT, bd=4,
                 highlightbackground=BORDER, highlightthickness=1)
    e.pack(fill=tk.X, ipady=5)
    return e

entry_cache   = make_field(config_frame, "Cache size (blocks)")
entry_address = make_field(config_frame, "Memory addresses (space-separated)")

row_set = tk.Frame(config_frame, bg=PANEL)
row_set.pack(fill=tk.X, padx=16, pady=4)
lbl_set = tk.Label(row_set, text="Set size (set associative only)",
                   font=FONT_LABEL, bg=PANEL, fg=MUTED)
lbl_set.pack(anchor=tk.W)
entry_set = tk.Entry(row_set, font=FONT_ENTRY, bg=ENTRY_BG, fg=MUTED,
                     insertbackground=FG, relief=tk.FLAT, bd=4,
                     highlightbackground=BORDER, highlightthickness=1, state=tk.DISABLED)
entry_set.pack(fill=tk.X, ipady=5)

spd_row = tk.Frame(config_frame, bg=PANEL)
spd_row.pack(fill=tk.X, padx=16, pady=(8,12))
tk.Label(spd_row, text="Auto speed:", font=FONT_LABEL, bg=PANEL, fg=FG).pack(side=tk.LEFT)
speed_var = tk.IntVar(value=2)
for v, t in [(1,"Slow"),(2,"Normal"),(3,"Fast"),(4,"Turbo")]:
    tk.Radiobutton(spd_row, text=t, variable=speed_var, value=v,
                   font=("Segoe UI", 9), bg=PANEL, fg=FG,
                   activebackground=PANEL, selectcolor=CARD).pack(side=tk.LEFT, padx=4)

# Method
method_frame = tk.Frame(top, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
method_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0,8))

tk.Label(method_frame, text="Mapping technique", font=("Segoe UI", 11, "bold"),
         bg=PANEL, fg=ACCENT).pack(anchor=tk.W, padx=16, pady=(12,4))

method_var = tk.StringVar(value="Direct")
for txt, val in [("Direct mapping","Direct"),
                 ("Associative – FIFO","Associative FIFO"),
                 ("Associative – LRU","Associative LRU"),
                 ("Set associative","Set Associative")]:
    tk.Radiobutton(method_frame, text=txt, variable=method_var, value=val,
                   font=FONT_RADIO, bg=PANEL, fg=FG,
                   activebackground=PANEL, activeforeground=ACCENT,
                   selectcolor=CARD, command=toggle_set_entry
                   ).pack(anchor=tk.W, padx=16, pady=6)

# Grid
grid_panel = tk.Frame(top, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
grid_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

tk.Label(grid_panel, text="Cache grid", font=("Segoe UI", 11, "bold"),
         bg=PANEL, fg=ACCENT).pack(anchor=tk.W, padx=12, pady=(12,4))

grid_canvas = tk.Canvas(grid_panel, bg=PANEL, bd=0, highlightthickness=0,
                        width=220, height=190)
grid_scroll = tk.Scrollbar(grid_panel, orient=tk.VERTICAL,
                           command=grid_canvas.yview,
                           bg=PANEL, troughcolor=PANEL, activebackground=ACCENT)
grid_canvas.config(yscrollcommand=grid_scroll.set)
grid_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,4))
grid_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=(0,10))
grid_canvas.grid_items = {}

# ── Current address banner ───────────────────────────
addr_row = tk.Frame(root, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
addr_row.pack(fill=tk.X, padx=24, pady=(6,2))

lbl_addr_now = tk.Label(addr_row, text="—",
                        font=("Segoe UI", 12, "bold"), bg=CARD, fg=FG)
lbl_addr_now.pack(side=tk.LEFT, padx=16, pady=8)

lbl_event_now = tk.Label(addr_row, text="",
                         font=("Segoe UI", 12, "bold"), bg=CARD, fg=FG)
lbl_event_now.pack(side=tk.LEFT, padx=8)

# ── Buttons ─────────────────────────────────────────
btn_row = tk.Frame(root, bg=BG)
btn_row.pack(fill=tk.X, padx=24, pady=6)

tk.Button(btn_row, text="▶  Run All", font=FONT_BTN,
          bg="#7c6af7", fg="white", relief=tk.FLAT, bd=0,
          padx=18, pady=7, cursor="hand2", command=run_simulation,
          activebackground="#6655d8", activeforeground="white"
          ).pack(side=tk.LEFT, padx=(0,8))

btn_step = tk.Button(btn_row, text="⏭  Step", font=FONT_BTN,
                     bg="#444460", fg=FG, relief=tk.FLAT, bd=0,
                     padx=18, pady=7, cursor="hand2", command=step_clicked,
                     activebackground="#555572", state=tk.DISABLED)
btn_step.pack(side=tk.LEFT, padx=(0,8))

btn_auto = tk.Button(btn_row, text="▶▶  Auto Run", font=FONT_BTN,
                     bg="#444460", fg=FG, relief=tk.FLAT, bd=0,
                     padx=18, pady=7, cursor="hand2", command=auto_run,
                     activebackground="#555572")
btn_auto.pack(side=tk.LEFT, padx=(0,8))

tk.Button(btn_row, text="✕  Clear", font=FONT_BTN,
          bg="#3a2a2a", fg=MISS_COL, relief=tk.FLAT, bd=0,
          padx=18, pady=7, cursor="hand2", command=clear_all,
          activebackground="#4a3030"
          ).pack(side=tk.LEFT)

# ── Stats ────────────────────────────────────────────
stats_frame = tk.Frame(root, bg=BG)
stats_frame.pack(fill=tk.X, padx=24, pady=(2,6))

def make_stat_card(parent, title, color):
    card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=4)
    tk.Label(card, text=title, font=FONT_SMLBL, bg=CARD, fg=MUTED).pack(pady=(8,0))
    val = tk.Label(card, text="—", font=FONT_STAT, bg=CARD, fg=color)
    val.pack()
    bar = ttk.Progressbar(card, length=100, mode="determinate",
                          style=("Hit" if color==HIT_COL else "Miss")+".Horizontal.TProgressbar")
    bar.pack(pady=(2,8), padx=10, fill=tk.X)
    return val, bar

lbl_hits,       hit_bar  = make_stat_card(stats_frame, "HITS",       HIT_COL)
lbl_misses,     miss_bar = make_stat_card(stats_frame, "MISSES",     MISS_COL)
lbl_hit_ratio,  _d1      = make_stat_card(stats_frame, "HIT RATIO",  HIT_COL)
lbl_miss_ratio, _d2      = make_stat_card(stats_frame, "MISS RATIO", MISS_COL)

# ── Log ─────────────────────────────────────────────
tk.Label(root, text="Simulation log", font=("Segoe UI", 11, "bold"),
         bg=BG, fg=ACCENT).pack(anchor=tk.W, padx=24, pady=(2,2))

log_frame = tk.Frame(root, bg=BORDER, bd=1)
log_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0,14))

text_output = tk.Text(log_frame, font=FONT_MONO, bg=PANEL, fg=FG,
                      insertbackground=FG, relief=tk.FLAT, bd=8,
                      state=tk.DISABLED, wrap=tk.NONE,
                      selectbackground=ACCENT, selectforeground="white")
log_sb = tk.Scrollbar(log_frame, command=text_output.yview,
                      bg=PANEL, troughcolor=PANEL, activebackground=ACCENT)
text_output.config(yscrollcommand=log_sb.set)
log_sb.pack(side=tk.RIGHT, fill=tk.Y)
text_output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
text_output.tag_config("hit_tag",  foreground=HIT_COL)
text_output.tag_config("miss_tag", foreground=MISS_COL)

# ── Init ────────────────────────────────────────────
method_var.trace_add("write", toggle_set_entry)
toggle_set_entry()

root.mainloop()