from __future__ import annotations

import hashlib
import hmac
import importlib
import os
from datetime import date
import pandas as pd
import streamlit as st

import dashboard as core


def _secret_key() -> str:
    try:
        configured = st.secrets.get("PRESENZA_QR_SECRET", "")
    except (FileNotFoundError, AttributeError):
        configured = ""
    return str(configured or os.environ.get("PRESENZA_QR_SECRET", ""))


def create_meeting_token(course: str, meeting_date: date, secret: str) -> str:
    payload = f"{course}|{meeting_date.isoformat()}"
    signature = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"PRESENZA|{payload}|{signature}"


def validate_meeting_token(token: str, classes: pd.DataFrame, secret: str) -> tuple[str, str] | None:
    parts = token.strip().split("|")
    if len(parts) != 4 or parts[0] != "PRESENZA":
        return None
    _, course, date_text, _ = parts
    try:
        meeting_date = date.fromisoformat(date_text)
    except ValueError:
        return None
    matching = classes[classes["Nama Mata Kuliah"] == course]
    if matching.empty:
        return None
    if str(matching.iloc[0]["Hari"]) != core.weekday_name(meeting_date):
        return None
    expected = create_meeting_token(course, meeting_date, secret)
    if not hmac.compare_digest(token.strip(), expected):
        return None
    return course, date_text


def _attendance_record(
    profile: dict[str, str],
    course: str,
    meeting_date: str,
    status: str,
    method: str,
) -> dict[str, str]:
    current = core.now_wib()
    parsed_date = date.fromisoformat(meeting_date)
    return {
        "Nama Mahasiswa": profile["Nama Lengkap"],
        "NIM": profile["NIM"],
        "Mata Kuliah": course,
        "Hari": core.weekday_name(parsed_date),
        "Tanggal": meeting_date,
        "Jam": current.strftime("%H:%M:%S"),
        "Timestamp": current.strftime("%Y-%m-%d %H:%M:%S WIB"),
        "Metode Absensi": method,
        "Status Kehadiran": status,
    }


def _save_attendance(
    profile: dict[str, str],
    course: str,
    meeting_date: str,
    status: str,
    method: str,
) -> None:
    record = _attendance_record(profile, course, meeting_date, status, method)
    success, message = core.save_attendance(record)
    if success:
        st.success(message)
    else:
        st.error(message)


def _render_manual(profile: dict[str, str], classes: pd.DataFrame) -> None:
    st.subheader("Absensi manual")
    if not profile["NIM"] or not profile["Nama Lengkap"]:
        st.warning("Lengkapi Nama Lengkap dan NIM di Profil Mahasiswa sebelum melakukan absensi.")
        return
    if classes.empty:
        st.warning("Belum ada mata kuliah. Tambahkan data pada menu Rekap > Data Kelas.")
        return

    courses = classes["Nama Mata Kuliah"].astype(str).tolist()
    selected_default = st.session_state.get("selected_course", courses[0])
    selected_index = courses.index(selected_default) if selected_default in courses else 0
    with st.form("manual_attendance_form"):
        st.text_input("Nama Mahasiswa", value=profile["Nama Lengkap"], disabled=True)
        st.text_input("NIM", value=profile["NIM"], disabled=True)
        course = st.selectbox("Mata Kuliah", courses, index=selected_index)
        meeting_date = st.date_input("Tanggal perkuliahan", value=core.now_wib().date())
        st.text_input("Hari", value=core.weekday_name(meeting_date), disabled=True)
        status = st.selectbox("Status Kehadiran", ["Hadir", "Izin", "Sakit"])
        submitted = st.form_submit_button("Simpan Absensi", width="stretch")

    if submitted:
        row = classes[classes["Nama Mata Kuliah"] == course]
        if row.empty:
            st.error("Mata kuliah tidak ditemukan pada Data Kelas.")
        elif str(row.iloc[0]["Hari"]) != core.weekday_name(meeting_date):
            st.error(
                f"Jadwal {course} adalah hari {row.iloc[0]['Hari']}. "
                f"Tanggal yang dipilih jatuh pada hari {core.weekday_name(meeting_date)}."
            )
        elif not profile["Nama Lengkap"].strip() or not profile["NIM"].strip():
            st.error("Profil mahasiswa belum lengkap.")
        else:
            _save_attendance(
                profile,
                course,
                meeting_date.isoformat(),
                status,
                "Manual",
            )


def _render_qr(profile: dict[str, str], classes: pd.DataFrame) -> None:
    st.subheader("Absensi QR Code")
    st.write("Pindai token sesi menggunakan kamera atau masukkan token dari pengajar.")
    if not profile["NIM"] or not profile["Nama Lengkap"]:
        st.warning("Lengkapi Nama Lengkap dan NIM di Profil Mahasiswa sebelum melakukan absensi.")
        return

    secret = _secret_key()
    if not secret:
        st.error(
            "Validasi QR belum dikonfigurasi. Atur secret PRESENZA_QR_SECRET pada "
            "environment atau Streamlit Secrets sebelum menerima token sesi."
        )
        return
    if classes.empty:
        st.warning("Data kelas belum tersedia.")
        return

    with st.expander("Buat token sesi untuk pengajar/pengelola"):
        course_options = classes["Nama Mata Kuliah"].astype(str).tolist()
        issue_course = st.selectbox("Mata kuliah sesi", course_options, key="issue_course")
        issue_date = st.date_input(
            "Tanggal sesi",
            value=core.now_wib().date(),
            key="issue_date",
        )
        if st.button("Buat token QR sesi", key="issue_token"):
            st.session_state.pop("generated_meeting_token", None)
            class_row = classes[classes["Nama Mata Kuliah"] == issue_course]
            if str(class_row.iloc[0]["Hari"]) != core.weekday_name(issue_date):
                st.error(f"Jadwal {issue_course} adalah hari {class_row.iloc[0]['Hari']}.")
            else:
                st.session_state["generated_meeting_token"] = create_meeting_token(
                    issue_course, issue_date, secret
                )
        generated = st.session_state.get("generated_meeting_token")
        if generated:
            st.code(generated, language=None)
            try:
                qrcode = importlib.import_module("qrcode")
                st.image(qrcode.make(generated), caption="QR sesi yang dapat dipindai mahasiswa")
            except ImportError:
                st.caption("Untuk menampilkan QR, instal paket qrcode[pil]. Token di atas tetap dapat digunakan.")

    token = st.text_input("Kode/token pertemuan")
    camera = st.camera_input("Pindai QR Code dengan kamera")
    if camera is not None:
        try:
            cv2 = importlib.import_module("cv2")
            np = importlib.import_module("numpy")
            image = cv2.imdecode(np.frombuffer(camera.getvalue(), dtype=np.uint8), cv2.IMREAD_COLOR)
            decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(image)
            if decoded:
                token = decoded
                st.success("QR Code berhasil dibaca.")
            else:
                st.warning("QR tidak terbaca. Coba atur posisi kamera atau masukkan token secara manual.")
        except ImportError:
            st.info("Pemindai QR memerlukan opencv-python-headless. Gunakan input token manual.")

    if st.button("Validasi & Simpan Absensi QR", width="stretch"):
        if not token.strip():
            st.error("Pindai QR atau masukkan token terlebih dahulu.")
            return
        validated = validate_meeting_token(token, classes, secret)
        if validated is None:
            st.error("Token tidak valid, tanda tangan salah, mata kuliah tidak terdaftar, atau jadwal tidak cocok.")
            return
        course, meeting_date = validated
        _save_attendance(profile, course, meeting_date, "Hadir", "QR Code")


def render_attendance() -> None:
    core.render_page_header()
    st.title("ABSENSI")
    st.caption("Catat kehadiran sesuai jadwal kelas dan metode yang tersedia.")
    profile = core.load_profile()
    classes = core.load_classes()
    manual_tab, qr_tab = st.tabs(["Absensi Manual", "Scan Barcode / QR Code"])
    with manual_tab:
        _render_manual(profile, classes)
    with qr_tab:
        _render_qr(profile, classes)


render_attendance()
