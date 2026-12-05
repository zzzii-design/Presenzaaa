from __future__ import annotations

import html
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st


APP_NAME = "PRESENZA"
TAGLINE = "Your Presence, Your Progress."
WIB = ZoneInfo("Asia/Jakarta")
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PROFILE_PATH = DATA_DIR / "profile.csv"
ATTENDANCE_PATH = DATA_DIR / "attendance.csv"
CLASSES_PATH = DATA_DIR / "classes.csv"

PROFILE_COLUMNS = [
    "Nama Lengkap",
    "NIM",
    "Asal",
    "Program Studi",
    "Angkatan",
    "Email",
    "Status Mahasiswa",
    "Foto Profil",
]
ATTENDANCE_COLUMNS = [
    "Nama Mahasiswa",
    "NIM",
    "Mata Kuliah",
    "Hari",
    "Tanggal",
    "Jam",
    "Timestamp",
    "Metode Absensi",
    "Status Kehadiran",
]
CLASS_COLUMNS = [
    "Nama Mata Kuliah",
    "Hari",
    "Jam Mulai",
    "Jam Selesai",
    "Nama Dosen",
    "Ruang Kelas",
    "Keterangan",
]
WEEKDAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
MONTHS = [
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]
INITIAL_CLASSES = [
    ("Pembentukan Karakter", "Senin"),
    ("Literasi Digital", "Senin"),
    ("Dasar-Dasar Pemrograman", "Selasa"),
    ("Matematika Komputer", "Selasa"),
    ("Sistem Operasi", "Rabu"),
    ("Pemrograman Web 1", "Rabu"),
    ("Pengantar Sistem Informasi", "Jumat"),
    ("Bahasa Indonesia", "Jumat"),
]


def ensure_data_files() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PROFILE_PATH.exists() or PROFILE_PATH.stat().st_size == 0:
        pd.DataFrame(columns=PROFILE_COLUMNS).to_csv(PROFILE_PATH, index=False)
    if not ATTENDANCE_PATH.exists() or ATTENDANCE_PATH.stat().st_size == 0:
        pd.DataFrame(columns=ATTENDANCE_COLUMNS).to_csv(ATTENDANCE_PATH, index=False)
    if not CLASSES_PATH.exists() or CLASSES_PATH.stat().st_size == 0:
        initial = [
            {
                column: value
                for column, value in zip(
                    CLASS_COLUMNS, [name, day, "", "", "", "", ""]
                )
            }
            for name, day in INITIAL_CLASSES
        ]
        pd.DataFrame(initial, columns=CLASS_COLUMNS).to_csv(
            CLASSES_PATH, index=False
        )


def _read_csv(path: Path, columns: list[str], dtype: dict | None = None) -> pd.DataFrame:
    ensure_data_files()
    try:
        frame = pd.read_csv(path, dtype=dtype)
    except pd.errors.EmptyDataError:
        frame = pd.DataFrame(columns=columns)
    for column in columns:
        if column not in frame.columns:
            frame[column] = ""
    return frame[columns].astype("string").fillna("")


def load_profile() -> dict[str, str]:
    frame = _read_csv(PROFILE_PATH, PROFILE_COLUMNS, dtype={"NIM": "string"})
    if frame.empty:
        return {column: "" for column in PROFILE_COLUMNS}
    row = frame.iloc[0].to_dict()
    return {key: "" if pd.isna(value) else str(value) for key, value in row.items()}


def save_profile(profile: dict[str, str]) -> None:
    ensure_data_files()
    pd.DataFrame([{key: profile.get(key, "") for key in PROFILE_COLUMNS}]).to_csv(
        PROFILE_PATH, index=False
    )


def load_classes() -> pd.DataFrame:
    return _read_csv(CLASSES_PATH, CLASS_COLUMNS)


def save_classes(classes: pd.DataFrame) -> None:
    ensure_data_files()
    classes.reindex(columns=CLASS_COLUMNS).fillna("").to_csv(CLASSES_PATH, index=False)


def load_attendance() -> pd.DataFrame:
    return _read_csv(ATTENDANCE_PATH, ATTENDANCE_COLUMNS, dtype={"NIM": "string"})


def save_attendance(record: dict[str, str]) -> tuple[bool, str]:
    attendance = load_attendance()
    duplicate = attendance[
        (attendance["NIM"].astype(str) == str(record["NIM"]))
        & (attendance["Mata Kuliah"] == record["Mata Kuliah"])
        & (attendance["Tanggal"] == record["Tanggal"])
    ]
    if not duplicate.empty:
        return False, "Absensi untuk mata kuliah dan tanggal tersebut sudah tercatat."
    updated = pd.concat(
        [attendance, pd.DataFrame([record], columns=ATTENDANCE_COLUMNS)],
        ignore_index=True,
    )
    updated.to_csv(ATTENDANCE_PATH, index=False)
    return True, "Absensi berhasil disimpan."


def now_wib() -> datetime:
    return datetime.now(WIB)


def weekday_name(value: date) -> str:
    return WEEKDAYS[value.weekday()]


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            color-scheme: light;
            --pink: #F8DCE8;
            --burgundy: #800F35;
            --ice: #DDF4FA;
            --gold: #D4AF37;
            --background: #FFF9FC;
            --dark: #171717;
            --secondary: #292929;
            --muted: #555555;
        }
        html, body, [data-testid="stAppViewContainer"] {
            background: #FFF9FC;
            color: #171717;
        }
        [data-testid="stAppViewContainer"] *:not(svg):not(path) {
            color: #171717;
        }
        [data-testid="stHeader"] { background: rgba(255, 249, 252, 0.96); }
        [data-testid="stSidebar"] {
            background: #800F35;
            border-right: 1px solid rgba(212, 175, 55, 0.35);
        }
        [data-testid="stSidebar"] *:not(svg):not(path) { color: #FFFFFF !important; }
        [data-testid="stSidebar"] button { border-color: rgba(255,255,255,.25); }
        [data-testid="stSidebar"] [aria-current="page"] {
            background: rgba(255,255,255,.15);
            border-radius: 10px;
        }
        [data-testid="stMain"] { background: #FFF9FC; }
        h1, h2, h3, h4, p, label, small, li, span, div {
            color: #171717;
        }
        h1, h2, h3 { letter-spacing: -0.035em; }
        .stButton > button, .stDownloadButton > button {
            border-radius: 12px;
            border: 1px solid #800F35;
            background: #800F35;
            color: #FFFFFF !important;
            font-weight: 650;
            min-height: 2.7rem;
            transition: transform .15s ease, box-shadow .15s ease;
        }
        .stButton > button *, .stDownloadButton > button * { color: #FFFFFF !important; }
        .stButton > button:hover, .stDownloadButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 7px 18px rgba(74,16,37,.16);
            border-color: #4A1025;
            background: #4A1025;
        }
        [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input, [data-testid="stSelectbox"] div[data-baseweb],
        [data-testid="stTextArea"] textarea {
            color: #171717;
        }
        [data-testid="stDataFrame"], [data-testid="stTable"] {
            border: 1px solid #EAD9E1;
            border-radius: 14px;
            overflow: hidden;
        }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #EAD9E1;
            border-radius: 14px;
            padding: 14px 16px;
            box-shadow: 0 4px 14px rgba(74,16,37,.045);
        }
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"],
        [data-testid="stMetricDelta"] { color: #171717 !important; }
        .brand-lockup {
            padding: 8px 2px 20px;
            margin-bottom: 12px;
            border-bottom: 1px solid rgba(255,255,255,.25);
        }
        .brand-name {
            color: #FFFFFF;
            font-size: 1.62rem;
            font-weight: 800;
            letter-spacing: .19em;
        }
        .brand-tagline {
            color: #FFFFFF;
            opacity: .9;
            font-size: .73rem;
            letter-spacing: .02em;
            margin-top: 3px;
        }
        .topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            padding: 11px 16px;
            margin: 0 0 22px;
            border: 1px solid #EAD9E1;
            border-radius: 14px;
            background: rgba(255,255,255,.82);
        }
        .topbar-brand { font-size: .83rem; font-weight: 750; letter-spacing: .15em; }
        .topbar-tagline { color: #555555 !important; font-size: .75rem; margin-top: 2px; }
        .system-status { color: #292929 !important; font-size: .78rem; white-space: nowrap; }
        .clock-panel {
            padding: 13px 15px;
            border-radius: 12px;
            text-align: right;
            background: #F8DCE8;
            border: 1px solid rgba(128,15,53,.13);
            min-width: 190px;
        }
        .clock-date { font-size: .72rem; font-weight: 700; letter-spacing: .06em; }
        .clock-time { font-size: 1.13rem; font-weight: 800; letter-spacing: .07em; margin-top: 2px; }
        .hero-card {
            padding: clamp(22px, 4vw, 38px);
            margin-bottom: 20px;
            border-radius: 18px;
            background: #F8DCE8;
            border: 1px solid rgba(128,15,53,.12);
            box-shadow: 0 9px 24px rgba(74,16,37,.06);
        }
        .hero-kicker {
            font-size: .72rem;
            font-weight: 750;
            letter-spacing: .19em;
            text-transform: uppercase;
            margin-bottom: 11px;
        }
        .hero-title { font-size: clamp(1.7rem, 3.2vw, 2.7rem); font-weight: 800; margin: 0; }
        .hero-copy { color: #292929 !important; font-size: 1rem; margin: 8px 0 0; }
        .section-heading {
            margin: 26px 0 12px;
            font-size: 1.15rem;
            font-weight: 750;
        }
        .course-card {
            height: 100%;
            padding: 18px;
            border: 1px solid #E9D7E0;
            border-radius: 16px;
            background: #FFFFFF;
            box-shadow: 0 7px 22px rgba(74,16,37,.055);
        }
        .course-card:nth-child(even) { background: #DDF4FA; }
        .course-title { font-size: 1rem; font-weight: 750; margin-bottom: 8px; }
        .course-meta { font-size: .82rem; color: #292929 !important; margin: 3px 0; }
        .status-pill {
            display: inline-block;
            padding: 5px 10px;
            margin: 10px 0 2px;
            border-radius: 99px;
            background: #F8DCE8;
            color: #171717 !important;
            font-size: .74rem;
            font-weight: 700;
        }
        .gold-rule { width: 44px; height: 2px; background: #D4AF37; margin: 13px 0; }
        .profile-card {
            padding: 24px;
            background: #FFFFFF;
            border: 1px solid #E9D7E0;
            border-radius: 18px;
            box-shadow: 0 8px 25px rgba(74,16,37,.06);
        }
        .profile-label { color: #555555 !important; font-size: .76rem; margin-top: 12px; }
        .profile-value { color: #171717 !important; font-size: .98rem; font-weight: 650; }
        @media (max-width: 700px) {
            .topbar { align-items: flex-start; flex-direction: column; }
            .clock-panel { text-align: left; width: 100%; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    st.sidebar.markdown(
        f"""
        <div class="brand-lockup">
            <div class="brand-name">{APP_NAME}</div>
            <div class="brand-tagline">{TAGLINE}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_live_clock() -> None:
    @st.fragment(run_every="1s")
    def clock() -> None:
        current = now_wib()
        day = weekday_name(current.date()).upper()
        month = MONTHS[current.month - 1].upper()
        date_text = f"{day}, {current.day:02d} {month} {current.year}"
        time_text = current.strftime("%H:%M:%S WIB")
        st.markdown(
            f"""
            <div class="clock-panel">
                <div class="clock-date">{date_text}</div>
                <div class="clock-time">{time_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    clock()


def render_page_header() -> None:
    ensure_data_files()
    inject_styles()
    render_sidebar_brand()
    left, right = st.columns([1.5, 1])
    with left:
        st.markdown(
            f"""
            <div class="topbar">
                <div>
                    <div class="topbar-brand">{APP_NAME}</div>
                    <div class="topbar-tagline">{TAGLINE}</div>
                    <div class="system-status">System status &nbsp;·&nbsp; ONLINE</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        render_live_clock()


def render_dashboard() -> None:
    render_page_header()
    st.markdown(
        """
        <section class="hero-card">
            <div class="hero-kicker">Academic attendance, refined</div>
            <h1 class="hero-title">Welcome to PRESENZA.</h1>
            <p class="hero-copy">Manage your academic attendance with elegance.</p>
            <div class="gold-rule"></div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    classes = load_classes()
    attendance = load_attendance()
    total_courses = len(classes)
    total_meetings = len(attendance)
    present = int((attendance["Status Kehadiran"] == "Hadir").sum())
    not_present = int(
        attendance["Status Kehadiran"].isin(["Izin", "Sakit", "Alpa", "Tidak Hadir"]).sum()
    )
    percentage = (present / total_meetings * 100) if total_meetings else 0
    st.markdown('<div class="section-heading">Attendance overview</div>', unsafe_allow_html=True)
    metrics = st.columns(5)
    values = [
        ("Total Mata Kuliah", total_courses),
        ("Total Pertemuan", total_meetings),
        ("Hadir", present),
        ("Tidak Hadir", not_present),
        ("Kehadiran", f"{percentage:.1f}%"),
    ]
    for column, (label, value) in zip(metrics, values):
        column.metric(label, value)

    st.markdown('<div class="section-heading">Jadwal mata kuliah</div>', unsafe_allow_html=True)
    if classes.empty:
        st.info("Belum ada data mata kuliah. Tambahkan melalui menu Rekap > Data Kelas.")
    else:
        current = now_wib().date()
        todays_records = attendance[attendance["Tanggal"] == current.isoformat()]
        grid = st.columns(2)
        for index, row in classes.reset_index(drop=True).iterrows():
            course = str(row["Nama Mata Kuliah"])
            day = str(row["Hari"])
            match = todays_records[todays_records["Mata Kuliah"] == course]
            status = str(match.iloc[-1]["Status Kehadiran"]) if not match.empty else "Belum Absen"
            target = grid[index % 2]
            with target:
                st.markdown(
                    f"""
                    <div class="course-card">
                        <div class="course-title">{html.escape(course)}</div>
                        <div class="course-meta">Hari perkuliahan: {html.escape(day)}</div>
                        <span class="status-pill">{html.escape(status)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("Menuju Absensi", key=f"attend_{index}", width="stretch"):
                    st.session_state["selected_course"] = course
                    st.switch_page("absen.py")

    st.markdown('<div class="section-heading">Aktivitas absensi terbaru</div>', unsafe_allow_html=True)
    if attendance.empty:
        st.info("Belum ada aktivitas absensi. Riwayat yang tersimpan akan tampil di sini.")
    else:
        recent = attendance.sort_values(
            ["Tanggal", "Jam"], ascending=False, kind="stable"
        ).head(5)
        st.dataframe(
            recent[["Mata Kuliah", "Tanggal", "Jam", "Metode Absensi", "Status Kehadiran"]],
            hide_index=True,
            width="stretch",
        )


def run_app() -> None:
    st.set_page_config(
        page_title="PRESENZA | Your Presence, Your Progress",
        page_icon="✦",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    pages = [
        st.Page(render_dashboard, title="Dashboard", icon="🏠", default=True),
        st.Page("profile.py", title="Profil Mahasiswa", icon="👤"),
        st.Page("absen.py", title="Absensi", icon="✅"),
        st.Page("rekap.py", title="Rekap & Data Kelas", icon="📊"),
    ]
    st.navigation(pages).run()


if __name__ == "__main__":
    run_app()
