# -*- coding: utf-8 -*-
"""
繁简转换器 · 批量版

批量导入 TXT（可拖入多个文件或文件夹），自动转换；
右侧只显示转换后的文件名称和状态，不显示正文；
点击“保存并覆盖原文件”并确认后，才会原地覆盖原文件。
"""

from __future__ import annotations

import codecs
import ctypes
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

APP_NAME = "繁简转换器"
APP_VERSION = "1.1"

BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from opencc import OpenCC
except Exception:  # pragma: no cover
    OpenCC = None

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:
    DND_FILES = None
    TkinterDnD = None

MODES = {
    "繁体 → 简体（推荐）": "tw2s",
    "繁体 → 简体（标准）": "t2s",
    "香港繁体 → 简体": "hk2s",
}
MODE_CODES = tuple(MODES.values())

_converters: dict[str, "OpenCC"] = {}
_converter_lock = threading.RLock()


def get_converter(mode: str):
    with _converter_lock:
        if mode not in _converters:
            _converters[mode] = OpenCC(mode)
        return _converters[mode]


# ---------------------------------------------------------------- 编码与文件

COMMON_CHARS = set(
    "的一是了我不人在他有这个们中上大来为和国地到以说时要就出会可也你对生能而子那得于着下自之年过发后作里用道行所然家种事成方多经么去法学如都同现当没动面起看定天分还进好小部其些主样理心她本前开但因只从想实日军者意无力它与长把机十民第公此已工使情明性知全三又关点正业外将两高间由问很最重并物手应战向头文体政美相见被利什二等产或新己制身果加西斯月话合回特代内信表化老给世位次度门任常先海通教儿原东声提立及比员解水名真论处走义各入几口认条平系气题活尔更别打女变四神总何电数安少报才结反受目太量再感建务做接必场件计管期市直德资命山金指克许统区保至队形社便空决治展马科司五基眼书非则听白却界达光放强即像难且权思王象完设式色路记南品住告类求据程北边死张该交规万取拉格望觉术领共确传师观清今切院让识候带导争运笑飞风步改收根干造言联持组每济车亲极林服快办议往元英士证近失转夫令准布始怎呢存未远叫台单影具罗字爱击流备兵连调深商算质团集百需价花党华城石级整府离况亚请技际约示复病息究线似官火断精满支视消越器容照须九增研写称企八功吗包片史委乎查轻易早曾除农找装广显吧阿李标谈吃图念六引历首医局突专费号尽另周较注语仅考落青随选列武红响虽推势参希古众构房半节土投某案黑维革划敌致陈律足态护七兴派孩验责营星够章音跟志底站严巴例防族供效续施留讲型料终答紧黄绝奇察母京段依批群项故按河米围江织害斗双境客纪采举杀攻父苏密低朝友诉止细愿千值仍男钱破网热助倒育属坐帝限船脸职速刻乐否刚威毛状率甚独球般普怕弹校苦创假久错承印晚兰试股拿脑预谁益阳若哪微尼继送急血惊伤素药适波夜省初喜卫源食险待述陆习置居劳财环排福纳欢雷警获模充负云停木游龙树疑层冷洲冲射略范竟句室异激汉村哈策演简卡罪判担州静退既衣您宗积余痛检差富灵协角占配征修皮挥胜降阶审沉坚善妈刘读啊超免压银买皇养伊怀执副乱抗犯追帮宣佛岁航优怪香田铁控税左右份穿艺背阵草脚概恶块顿敢守酒岛托央户烈洋哥索胡款靠评版宝座释景顾弟登货互付伯慢欧换闻危忙核暗姐介坏讨丽良序升监临亮露永呼味野架域沙掉括舰鱼杂误湾吉减编楚肯测败屋跑梦散温困剑渐封救贵枪缺楼县尚毫移娘朋画班智亦耳恩短掌恐遗固席松秘谢鲁遇康虑幸均销钟诗藏赶剧票损忽巨炮旧端探湖录叶春乡附吸予礼港雨板庭妇归睛饭额含顺输摇招婚脱补谓督毒油疗旅泽材灭逐莫笔亡鲜词圣择寻厂睡博勒烟授诺伦岸奥唐卖俄炸载洛健堂旁宫喝借君禁阴园谋宋避抓荣姑孙逃牙束跳顶玉镇雪午练迫爷篇肉嘴馆遍凡础洞卷坦牛宁纸诸训私庄祖丝翻暴森塔默握戏隐熟骨访弱蒙歌店鬼软典欲萨伙蓄粉寻"
    "這個們這說時會來為國學發體裡麼開關對還沒現實進過樣種應該讓覺與從無數間問題頭愛擊備連調質團價黨華離況請際約復線斷滿視須寫稱嗎農廣顯標談圖歷醫專費號盡較註語僅隨選響雖勢參眾構節敵陳態護興責營夠誌嚴範異漢簡擔靜積餘檢靈協佔徵揮勝階審堅媽劉讀壓銀買養懷執亂幫歲優鐵稅藝陣腳概惡塊頓島戶歐換聞壞討麗監臨魚雜誤灣減編測敗夢溫劍漸槍樓縣畫遺謝魯慮鐘詩藏趕劇損舊錄葉鄉禮婦歸飯額順輸搖補謂療澤滅筆詞聖擇尋廠煙諾倫奧賣載宮陰園謀榮孫頂鎮練爺館礎諸訓莊絲戲隱訪軟薩夥尋"
    "，。！？；：「」『』（）《》、…—·“”‘’ \n\r\t0123456789"
)

_BOMS = (
    (codecs.BOM_UTF8, "utf-8", "UTF-8 BOM"),
    (codecs.BOM_UTF32_LE, "utf-32-le", "UTF-32 LE"),
    (codecs.BOM_UTF32_BE, "utf-32-be", "UTF-32 BE"),
    (codecs.BOM_UTF16_LE, "utf-16-le", "UTF-16 LE"),
    (codecs.BOM_UTF16_BE, "utf-16-be", "UTF-16 BE"),
)


def _text_score(text: str) -> float:
    if not text:
        return -1e9
    total = len(text)
    common = 0
    cjk = 0
    bad = 0
    for ch in text:
        cp = ord(ch)
        if ch in COMMON_CHARS:
            common += 1
        if 0x4E00 <= cp <= 0x9FFF:
            cjk += 1
        elif (
            cp == 0xFFFD
            or 0xE000 <= cp <= 0xF8FF
            or 0x3400 <= cp <= 0x4DBF
            or (cp < 32 and ch not in "\n\r\t")
        ):
            bad += 1
    return (common * 4.0 + cjk * 0.6 - bad * 18.0) / total


@dataclass
class DecodedDocument:
    text: str
    label: str
    codec: str
    bom: bytes


def decode_document(raw: bytes) -> DecodedDocument:
    for bom, codec, label in _BOMS:
        if raw.startswith(bom):
            try:
                return DecodedDocument(raw[len(bom):].decode(codec), label, codec, bom)
            except UnicodeDecodeError:
                pass

    if raw:
        nul = raw.count(0)
        if nul > len(raw) * 0.15:
            candidates = []
            for codec, label in (("utf-16-le", "UTF-16 LE"), ("utf-16-be", "UTF-16 BE")):
                try:
                    text = raw.decode(codec)
                except UnicodeDecodeError:
                    continue
                candidates.append((_text_score(text), text, codec, label))
            if candidates:
                _, text, codec, label = max(candidates)
                return DecodedDocument(text, label, codec, b"")

    try:
        return DecodedDocument(raw.decode("utf-8"), "UTF-8", "utf-8", b"")
    except UnicodeDecodeError:
        pass

    candidates = []
    for codec, label in (
        ("gb18030", "GB18030"),
        ("big5", "Big5"),
        ("big5hkscs", "Big5-HKSCS"),
    ):
        try:
            text = raw.decode(codec)
        except UnicodeDecodeError:
            continue
        candidates.append((_text_score(text), text, codec, label))

    if candidates:
        candidates.sort(key=lambda item: item[0], reverse=True)
        _, text, codec, label = candidates[0]
        return DecodedDocument(text, label, codec, b"")

    return DecodedDocument(raw.decode("utf-8", errors="replace"), "UTF-8 (容错)", "utf-8", b"")


def encode_document(text: str, doc: DecodedDocument) -> tuple[bytes, str]:
    """优先沿用原编码；原编码无法表示简体字时退回 UTF-8。"""
    try:
        body = text.encode(doc.codec)
    except (UnicodeEncodeError, LookupError):
        return text.encode("utf-8"), "UTF-8"
    return doc.bom + body, doc.label


def create_cache_dir() -> Path:
    """选一个真正可写的位置存临时转换结果（优先系统临时目录）。"""
    stamp = f"繁简转换器_{os.getpid()}_{time.time_ns()}"
    candidates: list[Path] = []
    try:
        candidates.append(Path(tempfile.gettempdir()) / stamp)
    except OSError:
        pass
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "繁简转换器" / "cache" / stamp)
    try:
        candidates.append(Path.home() / ".繁简转换器_cache" / stamp)
    except OSError:
        pass
    candidates.append(BASE_DIR / ".cache" / stamp)

    for base in candidates:
        try:
            base.mkdir(parents=True, exist_ok=False)
            probe = base / "probe.tmp"
            probe.write_bytes(b"ok")
            probe.unlink()
            return base
        except OSError:
            continue

    fallback = Path.cwd() / f".cache_{stamp}"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def atomic_write(path: Path, data: bytes) -> None:
    """先写同目录临时文件，再原子替换，避免写一半损坏原文件。"""
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def human_size(num: int) -> str:
    if num < 1024:
        return f"{num} B"
    if num < 1024 * 1024:
        return f"{num / 1024:.1f} KB"
    return f"{num / 1024 / 1024:.1f} MB"


def short_name(name: str, limit: int = 48) -> str:
    if len(name) <= limit:
        return name
    head = limit // 2 - 1
    return name[:head] + "…" + name[-head:]


@dataclass
class Job:
    iid: str
    path: Path
    size: int
    key: str
    status: str = "pending"
    detail: str = ""
    save_error: str = ""
    cache: Path | None = None


@dataclass
class Prepared:
    status: str  # ready / unchanged / empty
    detail: str
    data: bytes | None = None


def prepare_file(path: Path, converter) -> Prepared:
    raw = path.read_bytes()
    if not raw:
        return Prepared("empty", "0 字节")
    doc = decode_document(raw)
    if not doc.text.strip():
        return Prepared("empty", "没有可转换的文字")
    converted = converter.convert(doc.text)
    if converted == doc.text:
        return Prepared("unchanged", f"{doc.label} · 未改动")
    out_bytes, out_label = encode_document(converted, doc)
    detail = f"{out_label} · {len(converted):,} 字"
    if out_label != doc.label:
        detail = f"{out_label}（原 {doc.label}）· {len(converted):,} 字"
    return Prepared("ready", detail, out_bytes)


# ---------------------------------------------------------------- 配色


BG = "#F3F5F9"
CARD = "#FFFFFF"
TEXT = "#1F2937"
MUTED = "#6B7280"
FAINT = "#9CA3AF"
BORDER = "#E5E7EB"
ACCENT = "#2563EB"
ACCENT_DARK = "#1D4ED8"
ACCENT_SOFT = "#EFF6FF"
SUCCESS = "#059669"
DANGER = "#DC2626"
WARN = "#B45309"
FONT_FAMILY = "Microsoft YaHei UI"


def ui_font(size: int, weight: str = "normal") -> tuple:
    return (FONT_FAMILY, size, weight)


# ---------------------------------------------------------------- 界面


class BatchConverterApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.jobs: dict[str, Job] = {}
        self.path_keys: set[str] = set()
        self.job_seq = 0
        self.common_parent: Path | None = None
        self.operation: str | None = None  # converting / saving
        self.token = 0
        self.cancel_event = threading.Event()
        self.queue: queue.Queue = queue.Queue()
        self.poll_job: str | None = None
        self._status_kind = "info"
        self._drop_highlight = False
        self._status_before_drop: tuple[str, str] | None = None
        self.cache_dir = create_cache_dir()

        self.root.title(APP_NAME)
        self.root.configure(bg=BG)
        self.root.minsize(1000, 650)
        self._place_window()
        self._set_window_icon()
        self._setup_style()
        self._build_ui()
        self._setup_shortcuts()
        self._show_placeholders()
        self.root.after(150, self._setup_drag_drop)
        self.root.after(120, self._ensure_on_screen)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._update_input_ui()

    # ------------------------------------------------------------ 窗口

    def _place_window(self) -> None:
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        width = max(min(1480, int(sw * 0.88)), 1000)
        height = max(min(920, int(sh * 0.88)), 650)
        x = max((sw - width) // 2, 0)
        y = max((sh - height) // 2 - 24, 0)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _ensure_on_screen(self) -> None:
        try:
            self.root.update_idletasks()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            x, y = self.root.winfo_x(), self.root.winfo_y()
            w, h = self.root.winfo_width(), self.root.winfo_height()
            if x < -20 or y < -20 or x + w > sw + 20 or y + h > sh + 20:
                self._place_window()
        except tk.TclError:
            pass

    def _set_window_icon(self) -> None:
        icon = BASE_DIR / "app.ico"
        if icon.is_file():
            try:
                self.root.iconbitmap(default=str(icon))
            except tk.TclError:
                pass

    def _setup_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "TCombobox",
            fieldbackground=CARD,
            background=CARD,
            foreground=TEXT,
            arrowcolor=MUTED,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            padding=6,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", CARD), ("disabled", BG)],
            selectbackground=[("readonly", CARD)],
            selectforeground=[("readonly", TEXT)],
            bordercolor=[("focus", ACCENT), ("hover", "#CBD5E1")],
        )
        style.configure(
            "Card.Vertical.TScrollbar",
            background="#CBD5E1",
            troughcolor=CARD,
            bordercolor=CARD,
            arrowcolor=MUTED,
            width=10,
        )
        style.map("Card.Vertical.TScrollbar", background=[("active", "#94A3B8")])
        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor="#E2E8F0",
            background=ACCENT,
            bordercolor=CARD,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=6,
        )
        style.configure(
            "Files.Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=TEXT,
            rowheight=34,
            borderwidth=0,
            font=ui_font(10),
        )
        style.map(
            "Files.Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", TEXT)],
        )
        style.configure(
            "Files.Treeview.Heading",
            background="#F8FAFC",
            foreground=MUTED,
            font=ui_font(9, "bold"),
            relief="flat",
            padding=(8, 7),
        )
        style.map("Files.Treeview.Heading", background=[("active", "#F1F5F9")])
        style.layout(
            "Files.Treeview",
            [("Files.Treeview.treearea", {"sticky": "nswe"})],
        )

    # ------------------------------------------------------------ 构建

    def _build_ui(self) -> None:
        self._build_header()

        self.paned = tk.PanedWindow(
            self.root,
            orient="horizontal",
            bg=BG,
            bd=0,
            sashwidth=12,
            sashrelief="flat",
            showhandle=False,
            opaqueresize=True,
        )
        self.paned.pack(fill="both", expand=True, padx=24, pady=(0, 10))

        self._build_left_card()
        self._build_right_card()
        self.paned.add(self.left_card, minsize=380, stretch="always")
        self.paned.add(self.right_card, minsize=380, stretch="always")

        self._build_action_bar()
        self._build_footer()

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=24, pady=(18, 14))

        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left")
        title_row = tk.Frame(title_box, bg=BG)
        title_row.pack(anchor="w")
        tk.Label(
            title_row, text=APP_NAME, bg=BG, fg=TEXT, font=ui_font(20, "bold")
        ).pack(side="left")
        tk.Label(
            title_row,
            text=f"v{APP_VERSION}",
            bg=ACCENT_SOFT,
            fg=ACCENT,
            font=ui_font(8),
            padx=6,
            pady=2,
        ).pack(side="left", padx=(8, 0), pady=(6, 0))
        tk.Label(
            title_box,
            text="批量转换 · 保存时直接覆盖原文件 · 全程离线",
            bg=BG,
            fg=MUTED,
            font=ui_font(9),
        ).pack(anchor="w", pady=(3, 0))

        actions = tk.Frame(header, bg=BG)
        actions.pack(side="right")
        tk.Label(actions, text="转换模式", bg=BG, fg=MUTED, font=ui_font(9)).pack(
            side="left", padx=(0, 6)
        )
        self.mode_var = tk.StringVar(value=next(iter(MODES)))
        self.mode_box = ttk.Combobox(
            actions,
            textvariable=self.mode_var,
            values=list(MODES.keys()),
            state="readonly",
            width=20,
            font=ui_font(9),
        )
        self.mode_box.pack(side="left", ipady=1)
        self.mode_box.bind("<<ComboboxSelected>>", self._on_mode_changed)

        self.add_folder_btn = self._make_button(
            actions, "添加文件夹", self.choose_folder
        )
        self.add_folder_btn.pack(side="left", padx=(10, 0))
        self.add_file_btn = self._make_button(
            actions, "添加文件", self.choose_files, primary=True
        )
        self.add_file_btn.pack(side="left", padx=(8, 0))

    def _make_card(self, title: str, badge: str, badge_bg: str, badge_fg: str,
                   meta: str, dot_color: str, in_paned: bool = True):
        parent = self.paned if in_paned else self.root
        card = tk.Frame(
            parent,
            bg=CARD,
            bd=0,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        head = tk.Frame(card, bg=CARD)
        head.pack(fill="x", padx=18, pady=(14, 0))

        title_row = tk.Frame(head, bg=CARD)
        title_row.pack(side="left")
        dot = tk.Canvas(
            title_row, width=9, height=9, bg=CARD, highlightthickness=0, bd=0
        )
        dot.create_oval(1, 1, 8, 8, fill=dot_color, outline=dot_color)
        dot.pack(side="left", padx=(0, 7), pady=(2, 0))
        tk.Label(
            title_row, text=title, bg=CARD, fg=TEXT, font=ui_font(12, "bold")
        ).pack(side="left")
        tk.Label(
            title_row,
            text=badge,
            bg=badge_bg,
            fg=badge_fg,
            font=ui_font(8),
            padx=6,
            pady=1,
        ).pack(side="left", padx=(8, 0))

        action_row = tk.Frame(head, bg=CARD)
        action_row.pack(side="right")

        meta_label = tk.Label(
            card,
            text=meta,
            bg=CARD,
            fg=MUTED,
            font=ui_font(9),
            anchor="w",
            justify="left",
        )
        meta_label.pack(fill="x", padx=18, pady=(6, 10))
        tk.Frame(card, bg=BORDER, height=1).pack(fill="x")

        body = tk.Frame(card, bg=CARD)
        body.pack(fill="both", expand=True)
        return card, body, meta_label, action_row

    def _build_left_card(self) -> None:
        self.left_card, self.left_body, self.left_meta, actions = self._make_card(
            "待转换文件",
            "TXT",
            ACCENT_SOFT,
            ACCENT,
            "尚未添加文件",
            ACCENT,
        )
        self.left_clear = self._link_label(actions, "清空列表", self.clear_files)
        self.left_clear.pack(side="right")
        self.left_remove = self._link_label(
            actions, "移除选中", self.remove_selected
        )
        self.left_remove.pack(side="right", padx=(0, 4))

        self.left_tree, _ = self._make_tree(
            self.left_body,
            [
                ("name", "文件名", 230, "w"),
                ("folder", "所在文件夹", 190, "w"),
                ("size", "大小", 78, "e"),
                ("status", "状态", 88, "center"),
            ],
            selectmode="extended",
        )
        self.left_tree.bind("<Delete>", self._on_delete_key)
        self.left_tree.bind("<Double-1>", self._on_tree_double_click)

        self.left_placeholder = tk.Label(
            self.left_body,
            text="把多个 TXT 文件或文件夹拖到这里\n或点击右上角「添加文件」",
            bg=CARD,
            fg=FAINT,
            font=ui_font(12),
            justify="center",
            cursor="hand2",
        )
        self.left_placeholder.place(relx=0.5, rely=0.46, anchor="center")
        self.left_placeholder.bind("<Button-1>", lambda _e: self.choose_files())

    def _build_right_card(self) -> None:
        self.right_card, self.right_body, self.right_meta, actions = self._make_card(
            "转换结果",
            "覆盖原文件",
            "#ECFDF5",
            SUCCESS,
            "转换完成后在这里显示文件名称",
            SUCCESS,
        )
        self.right_open = self._link_label(
            actions, "打开所在文件夹", self.open_selected_folder, color=ACCENT
        )
        self.right_open.pack(side="right")

        self.right_tree, _ = self._make_tree(
            self.right_body,
            [
                ("name", "转换后文件", 300, "w"),
                ("status", "状态", 96, "center"),
                ("detail", "编码 / 说明", 220, "w"),
            ],
            selectmode="browse",
        )
        self.right_tree.bind("<Double-1>", self._on_tree_double_click)

        self.right_placeholder = tk.Label(
            self.right_body,
            text="转换完成后\n这里会列出已转换的文件名称",
            bg=CARD,
            fg=FAINT,
            font=ui_font(12),
            justify="center",
        )
        self.right_placeholder.place(relx=0.5, rely=0.46, anchor="center")

    def _make_tree(self, parent, columns, selectmode="browse"):
        wrap = tk.Frame(parent, bg=CARD)
        wrap.pack(fill="both", expand=True, padx=(12, 0), pady=(8, 12))

        tree = ttk.Treeview(
            wrap,
            columns=[c[0] for c in columns],
            show="headings",
            style="Files.Treeview",
            selectmode=selectmode,
        )
        for key, label, width, anchor in columns:
            tree.heading(key, text=label)
            tree.column(
                key,
                width=width,
                minwidth=70,
                anchor=anchor,
                stretch=(key in ("name", "folder", "detail")),
            )

        scroll = ttk.Scrollbar(
            wrap,
            orient="vertical",
            command=tree.yview,
            style="Card.Vertical.TScrollbar",
        )
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y", padx=(0, 10), pady=2)

        tree.tag_configure("pending", foreground=MUTED)
        tree.tag_configure("running", foreground=ACCENT)
        tree.tag_configure("ready", foreground=ACCENT_DARK)
        tree.tag_configure("ok", foreground=SUCCESS)
        tree.tag_configure("skip", foreground=WARN)
        tree.tag_configure("fail", foreground=DANGER)
        return tree, wrap

    def _build_action_bar(self) -> None:
        bar = tk.Frame(
            self.root,
            bg=CARD,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        bar.pack(fill="x", padx=24, pady=(0, 10))

        left = tk.Frame(bar, bg=CARD)
        left.pack(side="left", padx=18, pady=12)
        self.summary_label = tk.Label(
            left,
            text="尚未添加文件",
            bg=CARD,
            fg=TEXT,
            font=ui_font(10, "bold"),
            anchor="w",
        )
        self.summary_label.pack(anchor="w")
        tk.Label(
            left,
            text="导入后自动转换；只有点击右侧“保存”并确认，才会覆盖原文件",
            bg=CARD,
            fg=WARN,
            font=ui_font(9),
            anchor="w",
        ).pack(anchor="w", pady=(3, 0))

        right = tk.Frame(bar, bg=CARD)
        right.pack(side="right", padx=18, pady=12)

        self.save_btn = self._make_button(
            right, "保存并覆盖原文件", self.save_and_overwrite, primary=True
        )
        self.save_btn.pack(side="right")

        self.progress_box = tk.Frame(right, bg=CARD)
        self.progress = ttk.Progressbar(
            self.progress_box,
            mode="determinate",
            length=180,
            style="Accent.Horizontal.TProgressbar",
        )
        self.progress.pack(side="left")
        self.progress_label = tk.Label(
            self.progress_box,
            text="0/0",
            bg=CARD,
            fg=MUTED,
            font=ui_font(9),
            width=7,
            anchor="e",
        )
        self.progress_label.pack(side="left", padx=(8, 0))

    def _build_footer(self) -> None:
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(side="bottom", fill="x", padx=26, pady=(0, 12))

        self.status_dot = tk.Canvas(
            footer, width=8, height=8, bg=BG, highlightthickness=0, bd=0
        )
        self.status_dot.create_oval(1, 1, 7, 7, fill=SUCCESS, outline=SUCCESS)
        self.status_dot.pack(side="left", padx=(0, 6))

        self.status_var = tk.StringVar(value="就绪 · 添加文件或文件夹开始")
        self.status_label = tk.Label(
            footer,
            textvariable=self.status_var,
            bg=BG,
            fg=MUTED,
            font=ui_font(9),
            anchor="w",
        )
        self.status_label.pack(side="left")

        tk.Label(
            footer,
            text="支持 UTF-8 / GB18030 / Big5 · 可拖入文件夹 · Ctrl+O 添加文件",
            bg=BG,
            fg=FAINT,
            font=ui_font(9),
        ).pack(side="right")

    # ------------------------------------------------------------ 小部件

    def _link_label(self, parent, text: str, command, color=MUTED):
        label = tk.Label(
            parent,
            text=text,
            bg=CARD,
            fg=color,
            font=ui_font(9),
            cursor="hand2",
            padx=6,
            pady=3,
        )
        label.bind("<Button-1>", lambda _e: command())
        label.bind("<Enter>", lambda _e: label.configure(fg=ACCENT))
        label.bind("<Leave>", lambda _e: label.configure(fg=color))
        return label

    def _make_button(self, parent, text, command, primary=False):
        bg = ACCENT if primary else CARD
        fg = "#FFFFFF" if primary else TEXT
        active_bg = ACCENT_DARK if primary else "#F1F5F9"
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active_bg,
            activeforeground=fg,
            disabledforeground=FAINT,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=ui_font(9, "bold" if primary else "normal"),
            padx=16,
            pady=7,
            cursor="hand2",
        )
        if not primary:
            button.configure(highlightbackground=BORDER, highlightthickness=1)
        if primary:
            def on_enter(_event):
                if str(button.cget("state")) == "normal":
                    button.configure(bg=ACCENT_DARK)

            def on_leave(_event):
                if str(button.cget("state")) == "normal":
                    button.configure(bg=ACCENT)

            button.bind("<Enter>", on_enter)
            button.bind("<Leave>", on_leave)
        return button

    # ------------------------------------------------------------ 状态

    def _set_status(self, text: str, kind: str = "info") -> None:
        self.status_var.set(text)
        self._status_kind = kind
        colors = {"info": MUTED, "ok": SUCCESS, "busy": ACCENT, "error": DANGER}
        color = colors.get(kind, MUTED)
        self.status_label.configure(fg=color)
        self.status_dot.delete("all")
        self.status_dot.create_oval(1, 1, 7, 7, fill=color, outline=color)

    def _show_placeholders(self) -> None:
        self.left_placeholder.lift()
        self.right_placeholder.lift()

    def _hide_left_placeholder(self) -> None:
        self.left_placeholder.place_forget()

    def _show_left_placeholder(self) -> None:
        self.left_placeholder.place(relx=0.5, rely=0.46, anchor="center")
        self.left_placeholder.lift()

    def _hide_right_placeholder(self) -> None:
        self.right_placeholder.place_forget()

    def _show_right_placeholder(self, text="转换完成后\n这里会列出已转换的文件名称") -> None:
        self.right_placeholder.configure(text=text)
        self.right_placeholder.place(relx=0.5, rely=0.46, anchor="center")
        self.right_placeholder.lift()

    # ------------------------------------------------------------ 文件列表

    def _display_left_status(self, status: str) -> str:
        return {
            "pending": "待转换",
            "converting": "转换中",
            "ready": "待保存",
            "saved": "已覆盖",
            "unchanged": "无需修改",
            "empty": "空文件",
            "failed": "失败",
        }.get(status, status)

    def _display_right_status(self, status: str) -> str:
        return {
            "converting": "转换中…",
            "ready": "待保存",
            "saved": "已覆盖",
            "unchanged": "无需修改",
            "empty": "空文件",
            "failed": "转换失败",
        }.get(status, status)

    def _status_tag(self, status: str) -> str:
        return {
            "pending": "pending",
            "converting": "running",
            "ready": "ready",
            "saved": "ok",
            "unchanged": "pending",
            "empty": "skip",
            "failed": "fail",
        }.get(status, "pending")

    def _common_parent(self) -> Path | None:
        if not self.jobs:
            return None
        try:
            return Path(
                os.path.commonpath([str(job.path.parent) for job in self.jobs.values()])
            )
        except ValueError:
            return None

    def _folder_label(self, path: Path) -> str:
        common = self.common_parent
        if common is not None:
            try:
                relative = path.parent.relative_to(common)
                if str(relative) == ".":
                    return common.name or str(common)
                return short_name(str(relative), 38)
            except ValueError:
                pass
        return short_name(path.parent.name or str(path.parent), 38)

    def _update_left_row(self, job: Job) -> None:
        self.left_tree.item(
            job.iid,
            values=(
                short_name(job.path.name, 46),
                self._folder_label(job.path),
                human_size(job.size),
                self._display_left_status(job.status),
            ),
            tags=(self._status_tag(job.status),),
        )

    def _add_right_row(self, job: Job, status: str, detail: str) -> None:
        values = (
            short_name(job.path.name, 50),
            status,
            short_name(detail, 54),
        )
        tag = self._status_tag(
            "failed" if status == "转换失败" else
            "saved" if status == "已覆盖" else
            "ready" if status == "待保存" else
            "unchanged" if status == "无需修改" else
            "empty" if status == "空文件" else
            "converting"
        )
        if job.save_error and job.status == "ready":
            tag = "fail"
        if self.right_tree.exists(job.iid):
            self.right_tree.item(job.iid, values=values, tags=(tag,))
        else:
            self.right_tree.insert("", "end", iid=job.iid, values=values, tags=(tag,))

    def _update_right_row(self, job: Job) -> None:
        detail = job.detail or ""
        if job.status == "ready" and job.save_error:
            detail = job.save_error
        self._add_right_row(job, self._display_right_status(job.status), detail)

    def _update_input_ui(self) -> None:
        count = len(self.jobs)
        total = sum(job.size for job in self.jobs.values())
        if count:
            text = f"共 {count} 个文件 · {human_size(total)}"
            self.summary_label.configure(text=f"已选择 {count} 个文件 · {human_size(total)}")
            self.root.title(f"{APP_NAME} · {count} 个文件")
            self._hide_left_placeholder()
        else:
            text = "尚未添加文件"
            self.summary_label.configure(text="尚未添加文件")
            self.root.title(APP_NAME)
            self._show_left_placeholder()
        self.left_meta.configure(text=text)
        self.common_parent = self._common_parent()
        for job in self.jobs.values():
            self._update_left_row(job)
        self._refresh_save_button()

    def _refresh_save_button(self) -> None:
        ready = sum(1 for job in self.jobs.values() if job.status == "ready")
        if self.operation == "converting":
            self.save_btn.configure(
                state="disabled",
                text="正在转换…",
                bg="#E2E8F0",
                fg="#94A3B8",
            )
        elif self.operation == "saving":
            self.save_btn.configure(
                state="disabled",
                text="正在保存…",
                bg="#E2E8F0",
                fg="#94A3B8",
            )
        elif ready:
            self.save_btn.configure(
                state="normal",
                text=f"保存并覆盖原文件（{ready}）",
                bg=ACCENT,
                fg="#FFFFFF",
                activebackground=ACCENT_DARK,
            )
        else:
            self.save_btn.configure(
                state="disabled",
                text="保存并覆盖原文件",
                bg="#E2E8F0",
                fg="#94A3B8",
            )

    def _set_busy(self, operation: str | None) -> None:
        self.operation = operation
        busy = operation is not None
        state = "disabled" if busy else "normal"
        for button in (self.add_file_btn, self.add_folder_btn):
            button.configure(state=state)
        self.mode_box.configure(state="disabled" if busy else "readonly")
        if busy:
            self.left_remove.configure(fg=FAINT)
            self.left_clear.configure(fg=FAINT)
        else:
            self.left_remove.configure(fg=MUTED)
            self.left_clear.configure(fg=MUTED)
        self._refresh_save_button()

    def _show_progress(self, maximum: int, value: int, label: str) -> None:
        self.progress.configure(maximum=max(maximum, 1), value=value)
        self.progress_label.configure(text=label)
        if not self.progress_box.winfo_ismapped():
            self.progress_box.pack(side="right", padx=(0, 14))

    def _hide_progress(self) -> None:
        if self.progress_box.winfo_ismapped():
            self.progress_box.pack_forget()

    # ------------------------------------------------------------ 导入

    def choose_files(self) -> None:
        if self.operation:
            self._set_status("正在处理，请稍候…", "busy")
            return
        paths = filedialog.askopenfilenames(
            parent=self.root,
            title="选择 TXT 文件（可多选）",
            filetypes=[("TXT 文本文件", "*.txt"), ("所有文件", "*.*")],
        )
        if paths:
            self.add_paths(paths)

    def choose_folder(self) -> None:
        if self.operation:
            self._set_status("正在处理，请稍候…", "busy")
            return
        folder = filedialog.askdirectory(parent=self.root, title="选择包含 TXT 的文件夹")
        if folder:
            self.add_paths([folder])

    def add_paths(self, raw_paths) -> None:
        if self.operation:
            self._set_status("正在处理，请稍候…", "busy")
            return

        files: list[Path] = []
        ignored = 0
        for raw in raw_paths:
            path = Path(raw)
            try:
                if path.is_dir():
                    found = sorted(
                        (
                            child
                            for child in path.rglob("*")
                            if child.is_file() and child.suffix.lower() == ".txt"
                        ),
                        key=lambda item: str(item).lower(),
                    )
                    files.extend(found)
                elif path.is_file() and path.suffix.lower() == ".txt":
                    files.append(path)
                else:
                    ignored += 1
            except OSError:
                ignored += 1

        added = 0
        duplicates = 0
        for path in files:
            try:
                key = os.path.normcase(str(path.resolve()))
            except OSError:
                key = os.path.normcase(str(path))
            if key in self.path_keys:
                duplicates += 1
                continue
            try:
                size = path.stat().st_size
            except OSError:
                size = 0
            self.job_seq += 1
            iid = f"job{self.job_seq}"
            job = Job(iid=iid, path=path, size=size, key=key)
            self.jobs[iid] = job
            self.path_keys.add(key)
            self.left_tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    short_name(path.name, 46),
                    self._folder_label(path),
                    human_size(size),
                    "待转换",
                ),
                tags=("pending",),
            )
            added += 1

        if not added:
            if duplicates:
                self._set_status("这些文件已经在列表中了", "info")
            else:
                self._set_status("没有找到新的 .txt 文件", "error")
            return

        self._update_input_ui()
        self._hide_left_placeholder()
        parts = [f"已添加 {added} 个文件"]
        if duplicates:
            parts.append(f"忽略 {duplicates} 个重复项")
        if ignored:
            parts.append(f"忽略 {ignored} 个非 TXT 项")
        self._set_status(" · ".join(parts) + "，自动转换中…", "busy")

        if OpenCC is None:
            self._hide_right_placeholder()
            for job in self.jobs.values():
                if job.status == "pending":
                    job.status = "failed"
                    job.detail = "缺少 opencc 组件"
                    self._update_left_row(job)
                    self._update_right_row(job)
            self._set_status("缺少 opencc 转换组件，无法转换", "error")
            return

        self._start_conversion()

    def remove_selected(self) -> None:
        if self.operation:
            self._set_status("正在处理，请稍候…", "busy")
            return
        selected = list(self.left_tree.selection())
        if not selected:
            self._set_status("请先在左侧选择要移除的文件", "info")
            return
        for iid in selected:
            job = self.jobs.pop(iid, None)
            if job is None:
                continue
            self.path_keys.discard(job.key)
            self._discard_cache(job)
            self.left_tree.delete(iid)
            if self.right_tree.exists(iid):
                self.right_tree.delete(iid)
        self._update_input_ui()
        if not self.jobs:
            self._show_right_placeholder()
            self.right_meta.configure(text="转换完成后在这里显示文件名称")
        self._refresh_right_meta()
        self._set_status(f"已移除 {len(selected)} 个文件", "info")

    def clear_files(self) -> None:
        if self.operation:
            self._set_status("正在处理，请稍候…", "busy")
            return
        if not self.jobs:
            return
        ready = sum(1 for job in self.jobs.values() if job.status == "ready")
        if ready and not messagebox.askyesno(
            APP_NAME,
            f"还有 {ready} 个文件已转换但未保存，清空后结果将丢失（原文件不会被修改）。\n\n确定清空？",
            icon="warning",
            default=messagebox.NO,
            parent=self.root,
        ):
            return
        for job in self.jobs.values():
            self._discard_cache(job)
        self.jobs.clear()
        self.path_keys.clear()
        left_children = self.left_tree.get_children()
        if left_children:
            self.left_tree.delete(*left_children)
        right_children = self.right_tree.get_children()
        if right_children:
            self.right_tree.delete(*right_children)
        self._update_input_ui()
        self._show_left_placeholder()
        self._show_right_placeholder()
        self.right_meta.configure(text="转换完成后在这里显示文件名称")
        self._set_status("已清空列表", "info")

    def _discard_cache(self, job: Job) -> None:
        if job.cache is not None:
            try:
                job.cache.unlink()
            except OSError:
                pass
            job.cache = None

    def _refresh_right_meta(self) -> None:
        if not self.jobs:
            return
        counts = {"ready": 0, "saved": 0, "unchanged": 0, "empty": 0, "failed": 0}
        for job in self.jobs.values():
            if job.status in counts:
                counts[job.status] += 1
        parts = []
        if counts["ready"]:
            parts.append(f"待保存 {counts['ready']}")
        if counts["saved"]:
            parts.append(f"已覆盖 {counts['saved']}")
        if counts["unchanged"]:
            parts.append(f"无需修改 {counts['unchanged']}")
        if counts["empty"]:
            parts.append(f"空文件 {counts['empty']}")
        if counts["failed"]:
            parts.append(f"失败 {counts['failed']}")
        self.right_meta.configure(text=" · ".join(parts) if parts else "正在处理…")

    # ------------------------------------------------------------ 转换

    def _start_conversion(self) -> None:
        if self.operation:
            return
        pending = [job for job in self.jobs.values() if job.status == "pending"]
        if not pending:
            self._refresh_save_button()
            self._refresh_right_meta()
            return
        if OpenCC is None:
            messagebox.showerror(
                APP_NAME,
                "转换组件 opencc 缺失，程序无法运行。\n请重新解压完整的程序文件夹。",
                parent=self.root,
            )
            return

        self.token += 1
        token = self.token
        self.cancel_event.clear()
        mode = MODES.get(self.mode_var.get(), "tw2s")
        self._hide_right_placeholder()
        self._set_busy("converting")
        self._show_progress(len(pending), 0, f"0/{len(pending)}")
        self.right_meta.configure(text=f"正在转换 0/{len(pending)}")
        self._set_status(f"正在转换 {len(pending)} 个文件…", "busy")

        items = []
        for job in pending:
            cache = self.cache_dir / f"{job.iid}.bin"
            items.append((job.iid, str(job.path), str(cache)))

        threading.Thread(
            target=self._conversion_worker,
            args=(token, items, mode),
            daemon=True,
        ).start()
        if self.poll_job is None:
            self.poll_job = self.root.after(80, self._poll_queue)

    def _conversion_worker(self, token: int, items, mode: str) -> None:
        total = len(items)
        ready = unchanged = empty = failed = 0
        try:
            converter = get_converter(mode)
        except Exception as exc:
            for idx, (iid, _path, _cache) in enumerate(items, 1):
                self.queue.put(
                    ("conv_done", token, iid, "failed", f"转换组件加载失败：{exc}", None, idx, total)
                )
            self.queue.put(
                ("conv_finished", token, 0, 0, 0, total, False)
            )
            return

        for idx, (iid, path_str, cache_str) in enumerate(items, 1):
            if self.cancel_event.is_set():
                self.queue.put(
                    ("conv_finished", token, ready, unchanged, empty, failed, True)
                )
                return
            self.queue.put(("conv_start", token, iid, idx, total))
            try:
                prepared = prepare_file(Path(path_str), converter)
                if prepared.status == "ready":
                    if prepared.data is None:
                        raise ValueError("转换结果为空")
                    Path(cache_str).write_bytes(prepared.data)
                    ready += 1
                    self.queue.put(
                        ("conv_done", token, iid, "ready", prepared.detail, cache_str, idx, total)
                    )
                elif prepared.status == "unchanged":
                    unchanged += 1
                    self.queue.put(
                        ("conv_done", token, iid, "unchanged", prepared.detail, None, idx, total)
                    )
                else:
                    empty += 1
                    self.queue.put(
                        ("conv_done", token, iid, "empty", prepared.detail, None, idx, total)
                    )
            except Exception as exc:
                failed += 1
                message = str(exc).replace("\n", " ")
                self.queue.put(
                    ("conv_done", token, iid, "failed", short_name(message, 90), None, idx, total)
                )

        self.queue.put(
            ("conv_finished", token, ready, unchanged, empty, failed, False)
        )

    def _on_conv_start(self, iid: str, idx: int, total: int) -> None:
        job = self.jobs.get(iid)
        if job is None:
            return
        job.status = "converting"
        job.detail = "正在转换"
        self._update_left_row(job)
        self._add_right_row(job, "转换中…", "正在转换")
        self.progress.configure(value=idx - 1)
        self.progress_label.configure(text=f"{idx - 1}/{total}")
        self.right_meta.configure(text=f"正在转换 {idx}/{total}")
        self._set_status(f"正在转换：{job.path.name}（{idx}/{total}）", "busy")
        try:
            self.left_tree.see(iid)
        except tk.TclError:
            pass

    def _on_conv_done(self, iid: str, status: str, detail: str,
                      cache: str | None, idx: int, total: int) -> None:
        job = self.jobs.get(iid)
        if job is None:
            return
        job.status = status
        job.detail = detail
        job.save_error = ""
        job.cache = Path(cache) if cache else None
        self._update_left_row(job)
        self._update_right_row(job)
        self.progress.configure(value=idx)
        self.progress_label.configure(text=f"{idx}/{total}")
        self._refresh_save_button()
        try:
            self.left_tree.see(iid)
            self.right_tree.see(iid)
        except tk.TclError:
            pass

    def _on_conv_finished(self, ready: int, unchanged: int, empty: int,
                          failed: int, cancelled: bool) -> None:
        self._set_busy(None)
        self._hide_progress()
        self._refresh_right_meta()
        self._refresh_save_button()

        if cancelled:
            self._set_status("转换已取消", "info")
            return
        parts = []
        if ready:
            parts.append(f"待保存 {ready}")
        if unchanged:
            parts.append(f"无需修改 {unchanged}")
        if empty:
            parts.append(f"空文件 {empty}")
        if failed:
            parts.append(f"失败 {failed}")
        summary = "转换完成 · " + " · ".join(parts) if parts else "转换完成"
        self._set_status(summary + ("，点击右侧“保存”覆盖原文件" if ready else ""),
                         "error" if failed else "ok")

    # ------------------------------------------------------------ 保存

    def save_and_overwrite(self) -> None:
        if self.operation:
            return
        ready = [job for job in self.jobs.values() if job.status == "ready"]
        if not ready:
            self._set_status("没有可保存的转换结果", "info")
            return

        names = "\n".join(f"  · {job.path.name}" for job in ready[:8])
        if len(ready) > 8:
            names += f"\n  … 以及另外 {len(ready) - 8} 个文件"
        message = (
            f"即将用转换后的简体内容覆盖 {len(ready)} 个原文件：\n\n"
            f"{names}\n\n"
            "此操作会直接修改原文件，且无法撤销。\n"
            "建议先备份重要文件。\n\n"
            "确定继续？"
        )
        if not messagebox.askyesno(
            "确认覆盖原文件",
            message,
            icon="warning",
            default=messagebox.NO,
            parent=self.root,
        ):
            self._set_status("已取消保存，原文件未被修改", "info")
            return

        self.token += 1
        token = self.token
        self.cancel_event.clear()
        self._set_busy("saving")
        self._show_progress(len(ready), 0, f"0/{len(ready)}")
        self._set_status(f"正在保存并覆盖 {len(ready)} 个文件…", "busy")

        items = [
            (job.iid, str(job.path), str(job.cache) if job.cache else "")
            for job in ready
        ]

        threading.Thread(
            target=self._save_worker,
            args=(token, items),
            daemon=True,
        ).start()
        if self.poll_job is None:
            self.poll_job = self.root.after(80, self._poll_queue)

    def _save_worker(self, token: int, items) -> None:
        total = len(items)
        saved = failed = 0
        for idx, (iid, path_str, cache_str) in enumerate(items, 1):
            if self.cancel_event.is_set():
                self.queue.put(("save_finished", token, saved, failed, True))
                return
            self.queue.put(("save_start", token, iid, idx, total))
            try:
                if not cache_str:
                    raise FileNotFoundError("转换缓存已丢失")
                cache_path = Path(cache_str)
                if not cache_path.is_file():
                    raise FileNotFoundError("转换缓存已丢失")
                data = cache_path.read_bytes()
                atomic_write(Path(path_str), data)
                try:
                    cache_path.unlink()
                except OSError:
                    pass
                saved += 1
                self.queue.put(("save_done", token, iid, True, "", idx, total))
            except Exception as exc:
                failed += 1
                message = str(exc).replace("\n", " ")
                self.queue.put(
                    ("save_done", token, iid, False, short_name(message, 90), idx, total)
                )
        self.queue.put(("save_finished", token, saved, failed, False))

    def _on_save_start(self, iid: str, idx: int, total: int) -> None:
        job = self.jobs.get(iid)
        if job is None:
            return
        job.save_error = ""
        self._add_right_row(job, "保存中…", "正在写入原文件")
        self.progress.configure(value=idx - 1)
        self.progress_label.configure(text=f"{idx - 1}/{total}")
        self._set_status(f"正在覆盖：{job.path.name}（{idx}/{total}）", "busy")

    def _on_save_done(self, iid: str, ok: bool, detail: str,
                      idx: int, total: int) -> None:
        job = self.jobs.get(iid)
        if job is None:
            return
        if ok:
            job.status = "saved"
            job.cache = None
            job.save_error = ""
        else:
            job.status = "ready"
            job.save_error = f"保存失败：{detail}"
        self._update_left_row(job)
        self._update_right_row(job)
        self.progress.configure(value=idx)
        self.progress_label.configure(text=f"{idx}/{total}")
        self._refresh_save_button()

    def _on_save_finished(self, saved: int, failed: int, cancelled: bool) -> None:
        self._set_busy(None)
        self._hide_progress()
        self._refresh_save_button()
        self._refresh_right_meta()
        if cancelled:
            self._set_status("保存已取消，部分文件可能已覆盖", "error")
            return
        if failed:
            self._set_status(
                f"保存完成：成功 {saved} 个，失败 {failed} 个；失败的文件仍可重试",
                "error",
            )
        else:
            self._set_status(f"保存完成：已覆盖 {saved} 个文件", "ok")

    # ------------------------------------------------------------ 队列轮询

    def _poll_queue(self) -> None:
        self.poll_job = None
        while True:
            try:
                event = self.queue.get_nowait()
            except queue.Empty:
                break
            kind = event[0]
            if len(event) < 2 or event[1] != self.token:
                continue
            if kind == "conv_start":
                _, _token, iid, idx, total = event
                self._on_conv_start(iid, idx, total)
            elif kind == "conv_done":
                _, _token, iid, status, detail, cache, idx, total = event
                self._on_conv_done(iid, status, detail, cache, idx, total)
            elif kind == "conv_finished":
                _, _token, ready, unchanged, empty, failed, cancelled = event
                self._on_conv_finished(ready, unchanged, empty, failed, cancelled)
            elif kind == "save_start":
                _, _token, iid, idx, total = event
                self._on_save_start(iid, idx, total)
            elif kind == "save_done":
                _, _token, iid, ok, detail, idx, total = event
                self._on_save_done(iid, ok, detail, idx, total)
            elif kind == "save_finished":
                _, _token, saved, failed, cancelled = event
                self._on_save_finished(saved, failed, cancelled)

        if self.operation is not None:
            self.poll_job = self.root.after(80, self._poll_queue)

    # ------------------------------------------------------------ 模式切换

    def _on_mode_changed(self, _event=None) -> None:
        if self.operation:
            return
        unsaved = [
            job for job in self.jobs.values() if job.status != "saved"
        ]
        if not unsaved:
            if self.jobs:
                self._set_status("转换模式已切换；已保存的文件不受影响", "info")
            else:
                self._set_status("转换模式已切换", "info")
            return

        for job in unsaved:
            self._discard_cache(job)
            job.status = "pending"
            job.detail = ""
            job.save_error = ""
            self._update_left_row(job)
            if self.right_tree.exists(job.iid):
                self.right_tree.delete(job.iid)
        if not self.right_tree.get_children():
            self._show_right_placeholder("正在按新模式重新转换…")
        self._set_status(f"已切换模式，正在重新转换 {len(unsaved)} 个文件…", "busy")
        self._start_conversion()

    # ------------------------------------------------------------ 操作

    def open_selected_folder(self) -> None:
        selection = self.right_tree.selection()
        if not selection:
            selection = self.left_tree.selection()
        if not selection:
            self._set_status("请先选择一个文件", "info")
            return
        self._open_job_folder(selection[0])

    def _open_job_folder(self, iid: str) -> None:
        job = self.jobs.get(iid)
        if job is None:
            return
        try:
            if os.name == "nt":
                subprocess.Popen(["explorer.exe", "/select,", str(job.path)])
            else:
                subprocess.Popen(["xdg-open", str(job.path.parent)])
        except Exception as exc:
            self._set_status(f"无法打开文件夹：{exc}", "error")
            return
        self._set_status(f"已打开：{job.path.parent}", "ok")

    def _on_tree_double_click(self, event):
        selection = event.widget.selection()
        if selection:
            self._open_job_folder(selection[0])
        return "break"

    def _on_delete_key(self, _event):
        self.remove_selected()
        return "break"

    def _setup_shortcuts(self) -> None:
        self.root.bind("<Control-o>", lambda _e: self.choose_files())
        self.root.bind("<Control-O>", lambda _e: self.choose_files())
        self.root.bind("<Control-s>", lambda _e: self.save_and_overwrite())
        self.root.bind("<Control-S>", lambda _e: self.save_and_overwrite())

    # ------------------------------------------------------------ 拖放

    def _setup_drag_drop(self) -> None:
        if DND_FILES is None or TkinterDnD is None:
            return
        try:
            for widget in (
                self.left_card,
                self.left_body,
                self.left_tree,
                self.left_placeholder,
            ):
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<DropEnter>>", self._on_drop_enter)
                widget.dnd_bind("<<DropLeave>>", self._on_drop_leave)
                widget.dnd_bind("<<Drop>>", self._on_drop_event)
        except Exception:
            pass

    def _set_drop_highlight(self, on: bool) -> None:
        was_on = self._drop_highlight
        self._drop_highlight = on
        try:
            self.left_card.configure(
                highlightbackground=ACCENT if on else BORDER,
                highlightcolor=ACCENT if on else BORDER,
            )
        except tk.TclError:
            return
        if on:
            if not was_on:
                self._status_before_drop = (self.status_var.get(), self._status_kind)
            self._set_status("松开鼠标即可添加这些文件", "busy")
        elif was_on:
            previous = self._status_before_drop
            self._status_before_drop = None
            if previous is not None:
                self._set_status(*previous)
            else:
                self._set_status("就绪 · 添加文件或文件夹开始", "info")

    def _on_drop_enter(self, _event):
        if not self.operation:
            self._set_drop_highlight(True)
        return "break"

    def _on_drop_leave(self, _event):
        self._set_drop_highlight(False)
        return "break"

    def _on_drop_event(self, event):
        self._set_drop_highlight(False)
        if self.operation:
            self._set_status("正在处理，请稍候…", "busy")
            return "break"
        raw = getattr(event, "data", "") or ""
        try:
            paths = list(self.root.tk.splitlist(raw))
        except tk.TclError:
            paths = [raw.strip("{}")]
        if not paths:
            return "break"
        self.add_paths(paths)
        return "break"

    # ------------------------------------------------------------ 关闭

    def _on_close(self) -> None:
        if self.operation:
            if self.operation == "saving":
                message = (
                    "当前正在保存并覆盖原文件。\n"
                    "退出后，可能只有部分文件被覆盖，其余文件保持原样。\n\n"
                    "确定退出？"
                )
            else:
                message = (
                    "当前正在转换文件，退出会中断转换。\n"
                    "原文件尚未被修改，转换结果会丢失。\n\n确定退出？"
                )
            if not messagebox.askyesno(
                APP_NAME,
                message,
                icon="warning",
                default=messagebox.NO,
                parent=self.root,
            ):
                return
            self.cancel_event.set()
        else:
            ready = sum(1 for job in self.jobs.values() if job.status == "ready")
            if ready and not messagebox.askyesno(
                APP_NAME,
                f"还有 {ready} 个文件已转换但尚未保存。\n退出后转换结果会丢失，原文件不会被修改。\n\n确定退出？",
                icon="warning",
                default=messagebox.NO,
                parent=self.root,
            ):
                return
        self.cancel_event.set()
        shutil.rmtree(self.cache_dir, ignore_errors=True)
        self.root.destroy()


# ---------------------------------------------------------------- 命令行


def run_cli(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog=f"{APP_NAME} --convert",
        description="命令行转换单个 TXT；默认直接覆盖原文件，输出编码优先沿用原编码。",
    )
    parser.add_argument("input", help="输入 TXT 路径")
    parser.add_argument("-o", "--output", help="另存到指定路径；省略则覆盖原文件")
    parser.add_argument(
        "-m",
        "--mode",
        choices=MODE_CODES,
        default="tw2s",
        help="tw2s=推荐, t2s=标准, hk2s=香港繁体",
    )
    parser.add_argument("--encoding", default="auto", help="输入编码，默认 auto")
    args = parser.parse_args(argv)

    src = Path(args.input)
    if not src.is_file():
        print(f"找不到输入文件：{src}", file=sys.stderr)
        return 2
    raw = src.read_bytes()
    if args.encoding == "auto":
        doc = decode_document(raw)
    else:
        doc = DecodedDocument(raw.decode(args.encoding), args.encoding, args.encoding, b"")
    if not doc.text.strip():
        print("文件为空，未处理。")
        return 0
    if OpenCC is None:
        print("缺少 opencc 组件，无法转换。", file=sys.stderr)
        return 3
    converter = get_converter(args.mode)
    result = converter.convert(doc.text)
    if result == doc.text:
        print("内容无需修改。")
        return 0

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
        print(f"已转换：{src} -> {args.output}")
    else:
        out_bytes, out_label = encode_document(result, doc)
        atomic_write(src, out_bytes)
        print(f"已覆盖：{src}（{out_label}）")
    return 0


# ---------------------------------------------------------------- 入口


def enable_dpi_awareness() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--convert":
        return run_cli(sys.argv[2:])

    enable_dpi_awareness()
    root = None
    if TkinterDnD is not None:
        try:
            root = TkinterDnD.Tk()
        except Exception:
            root = None
    if root is None:
        root = tk.Tk()
    try:
        dpi = ctypes.windll.user32.GetDpiForWindow(root.winfo_id())
        if dpi:
            root.tk.call("tk", "scaling", dpi / 72.0)
    except Exception:
        pass
    app = BatchConverterApp(root)
    if OpenCC is None:
        root.after(
            200,
            lambda: messagebox.showerror(
                APP_NAME,
                "转换组件 opencc 缺失，程序无法运行。\n"
                "请确认 opencc 文件夹与程序放在一起，或重新解压完整的程序包。",
                parent=root,
            ),
        )
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
