"""Graphical catalog and session controls for Dock Station."""
import tkinter as tk
from tkinter import ttk, font

BG, RAIL, CARD = "#10141e", "#191f2e", "#202839"
TEXT, DIM, MINT = "#f4f7fd", "#abb8d0", "#66e7c2"
COLORS = ("#365ea4", "#935231", "#246d67", "#7c50ab", "#a43e63", "#43619a")


def build(panel, config, profiles):
    root = panel.root
    root.configure(bg=BG)
    root.minsize(740, 500)
    root.geometry(f"{min(1080, root.winfo_screenwidth()-60)}x{min(720, root.winfo_screenheight()-90)}")
    root.option_add("*Font", "{Segoe UI} 10")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TCombobox", padding=7, arrowsize=14, bordercolor=CARD,
                    foreground=TEXT, arrowcolor=MINT, background=CARD)
    style.map("TCombobox", fieldbackground=[("readonly", CARD), ("disabled", RAIL)],
              foreground=[("disabled", DIM)], selectbackground=[("readonly", CARD)],
              selectforeground=[("readonly", TEXT)])
    style.configure("TButton", padding=(7, 9), borderwidth=0, background=CARD,
                    foreground=TEXT, font=("Segoe UI", 10))
    style.map("TButton", background=[("active", "#35445e")], foreground=[("disabled", "#77849e")])
    style.configure("Run.TButton", background=MINT, foreground=BG, font=("Segoe UI", 11, "bold"))
    style.map("Run.TButton", background=[("disabled", CARD), ("active", "#9ff7db")])
    style.configure("TCheckbutton", background=RAIL, foreground=TEXT, padding=4)
    style.map("TCheckbutton", background=[("active", RAIL)], foreground=[("disabled", DIM)])

    def label(parent, text, size=10, color=DIM, weight="normal"):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                        font=("Segoe UI", size, weight), anchor="w")

    rail = tk.Frame(root, bg=RAIL, padx=19, pady=17)
    rail.pack(side="left", fill="y")
    label(rail, "◈  Dock Station", 17, MINT, "bold").pack(fill="x", pady=(0, 20))
    label(rail, "Устройство").pack(fill="x")
    panel.phone = ttk.Combobox(rail, state="readonly", width=23)
    panel.phone.pack(fill="x", pady=5)
    panel.phone.bind("<<ComboboxSelected>>", lambda _: panel.load_apps())
    panel.refresh = ttk.Button(rail, text="Обновить список", command=panel.scan)
    panel.refresh.pack(fill="x")
    label(rail, "Режим экрана").pack(fill="x", pady=(16, 0))
    panel.profile = ttk.Combobox(rail, state="readonly", values=profiles, width=23)
    saved = config.get("profile")
    panel.profile.set(saved if saved in profiles else profiles[1])
    panel.profile.pack(fill="x", pady=5)
    panel.audio = tk.BooleanVar(value=config.get("audio") is True)
    panel.uhid = tk.BooleanVar(value=config.get("uhid") is True)
    panel.settings = [panel.refresh]
    for title, variable in [("Звук телефона", panel.audio), ("Клавиатура UHID", panel.uhid)]:
        check = ttk.Checkbutton(rail, text=title, variable=variable)
        check.pack(fill="x")
        panel.settings.append(check)
    panel.toggle = ttk.Button(rail, style="Run.TButton", command=panel.start)
    panel.toggle.pack(fill="x", pady=13)
    panel.status = tk.StringVar()
    status = label(rail, "")
    status.configure(textvariable=panel.status, wraplength=204, justify="left")
    status.pack(fill="x")

    body = tk.Frame(root, bg=BG, padx=22, pady=17)
    body.pack(fill="both", expand=True)
    panel.nav = tk.Frame(body, bg=BG)
    panel.nav.pack(side="bottom", fill="x", pady=(12, 0))
    for title, code in [("Назад", "4"), ("Домой", "3"), ("Недавние", "187"),
                        ("Звук −", "25"), ("Звук +", "24")]:
        ttk.Button(panel.nav, text=title, width=8,
                   command=lambda key=code: panel.control("input", "-d", panel.target, "keyevent", key)
                   ).pack(side="left", fill="x", expand=True, padx=2)
    header = tk.Frame(body, bg=BG)
    header.pack(fill="x")
    label(header, "Приложения", 19, TEXT, "bold").pack(side="left")
    panel.count = label(header, "", 11, MINT)
    panel.count.pack(side="left", padx=10)
    panel.only_favorites = tk.BooleanVar()
    tk.Checkbutton(header, text="★  Избранное", variable=panel.only_favorites, command=panel.filter,
                   indicatoron=False, bg=CARD, fg="#ffda83", selectcolor="#574421", activebackground=RAIL,
                   activeforeground=TEXT, relief="flat", borderwidth=0, padx=12, pady=7).pack(side="right")
    searchbar = tk.Frame(body, bg=CARD, padx=12, pady=9)
    searchbar.pack(fill="x", pady=15)
    label(searchbar, "Поиск", 10, MINT).pack(side="left", padx=(0, 10))
    panel.search = tk.StringVar()
    entry = tk.Entry(searchbar, textvariable=panel.search, bg=CARD, fg=TEXT,
                     insertbackground=TEXT, relief="flat", font=("Segoe UI", 11))
    entry.pack(side="left", fill="x", expand=True)
    entry.bind("<Return>", panel.launch)
    root.bind("<Control-f>", lambda _: entry.focus_set())
    root.bind("<Escape>", lambda _: panel.search.set(""))
    panel.search.trace_add("write", panel.filter)
    entry.focus_set()
    scroll = ttk.Scrollbar(body)
    scroll.pack(side="right", fill="y")
    canvas = panel.canvas = tk.Canvas(body, bg=BG, highlightthickness=0, yscrollcommand=scroll.set)
    canvas.pack(fill="both", expand=True)
    scroll.configure(command=canvas.yview)
    canvas.bind("<Configure>", lambda _: draw(panel))
    canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
    canvas.bind("<Button-4>", lambda _: canvas.yview_scroll(-1, "units"))
    canvas.bind("<Button-5>", lambda _: canvas.yview_scroll(1, "units"))
    panel.caption = font.Font(family="Segoe UI", size=10, weight="bold")


def draw(panel):
    c = panel.canvas
    c.delete("all")
    width = max(1, c.winfo_width())
    cols = max(1, width // 150)
    step = width / cols
    height = 128
    panel.count.configure(text=str(len(panel.visible)))
    c.configure(scrollregion=(0, 0, width, ((len(panel.visible)+cols-1)//cols)*height))
    if not panel.visible:
        text = "Нет совпадений" if panel.search.get() else "Нажмите ☆ на плитке" if panel.only_favorites.get() else "Подключите телефон по USB и обновите список"
        c.create_text(width/2, 70, text=text, fill=DIM, width=width, justify="center")
    for i, (name, pkg) in enumerate(panel.visible):
        x, y = (i % cols)*step, (i // cols)*height
        mid = x + step/2 - 4
        tag = f"tile{i}"
        rect = c.create_rectangle(x, y, x+step-9, y+height-9, fill=CARD, outline="", tags=tag)
        color = COLORS[sum(pkg.encode()) % len(COLORS)]
        c.create_oval(mid-26, y+17, mid+26, y+69, fill=color, outline="", tags=tag)
        c.create_text(mid, y+42, text=name[:1].upper(), font=("Segoe UI", 18, "bold"), fill=TEXT, tags=tag)
        title = name
        while title and panel.caption.measure(title+"…") > step-22:
            title = title[:-1]
        c.create_text(mid, y+92, text=title if title == name else title+"…",
                      font=panel.caption, fill=TEXT, tags=tag)
        c.tag_bind(tag, "<Button-1>", lambda _, p=pkg: panel.open_package(p))
        c.tag_bind(tag, "<Enter>", lambda _, r=rect: c.itemconfigure(r, fill="#314159"))
        c.tag_bind(tag, "<Leave>", lambda _, r=rect: c.itemconfigure(r, fill=CARD))
        fav = pkg in panel.favorites
        star = c.create_text(x+step-27, y+18, text="★" if fav else "☆",
                             fill="#ffda83" if fav else DIM, font=("Segoe UI", 15))
        c.tag_bind(star, "<Button-1>", lambda _, p=pkg: panel.favorite(p))
