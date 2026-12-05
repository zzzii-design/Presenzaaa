from __future__ import annotations

from datetime import datetime
from io import BytesIO

import pandas as pd
import streamlit as st

import dashboard as core


def _render_history() -> None:
    attendance = core.load_attendance()
    st.subheader("Riwayat absensi")

    if st.button("Reset filter", key="reset_filters"):
        for key in (
            "filter_start",
            "filter_end",
            "filter_month",
            "filter_year",
            "filter_course",
            "filter_status",
            "filter_method",
            "filter_search",
        ):
            st.session_state.pop(key, None)
        st.rerun()

    known_courses = sorted(set(attendance["Mata Kuliah"].astype(str)) - {""})
    known_statuses = sorted(set(attendance["Status Kehadiran"].astype(str)) - {""})
    known_methods = sorted(set(attendance["Metode Absensi"].astype(str)) - {""})
    months = ["Semua"] + core.MONTHS
    years = ["Semua"] + sorted(
        set(attendance["Tanggal"].astype(str).str.slice(0, 4)) - {""},
        reverse=True,
    )
    date_col, month_col, year_col = st.columns(3)
    start_date = date_col.date_input("Tanggal awal", value=None, key="filter_start")
    end_date = month_col.date_input("Tanggal akhir", value=None, key="filter_end")
    month = year_col.selectbox("Bulan", months, key="filter_month")

    year_col, course_col, status_col, method_col = st.columns(4)
    year = year_col.selectbox("Tahun", years, key="filter_year")
    course = course_col.selectbox("Mata Kuliah", ["Semua"] + known_courses, key="filter_course")
    status = status_col.selectbox("Status", ["Semua"] + known_statuses, key="filter_status")
    method = method_col.selectbox("Metode", ["Semua"] + known_methods, key="filter_method")
    search = st.text_input("Cari berdasarkan nama atau NIM", key="filter_search").strip().casefold()

    filtered = attendance.copy()
    parsed_dates = pd.to_datetime(filtered["Tanggal"], format="%Y-%m-%d", errors="coerce")
    if start_date is not None:
        filtered = filtered[parsed_dates.loc[filtered.index] >= pd.Timestamp(start_date)]
    if end_date is not None:
        parsed_dates = pd.to_datetime(filtered["Tanggal"], format="%Y-%m-%d", errors="coerce")
        filtered = filtered[parsed_dates <= pd.Timestamp(end_date)]
    if month != "Semua":
        month_number = core.MONTHS.index(month) + 1
        parsed_dates = pd.to_datetime(filtered["Tanggal"], format="%Y-%m-%d", errors="coerce")
        filtered = filtered[parsed_dates.dt.month == month_number]
    if year != "Semua":
        filtered = filtered[filtered["Tanggal"].astype(str).str.startswith(year)]
    if course != "Semua":
        filtered = filtered[filtered["Mata Kuliah"] == course]
    if status != "Semua":
        filtered = filtered[filtered["Status Kehadiran"] == status]
    if method != "Semua":
        filtered = filtered[filtered["Metode Absensi"] == method]
    if search:
        name_match = filtered["Nama Mahasiswa"].astype(str).str.casefold().str.contains(search, regex=False)
        nim_match = filtered["NIM"].astype(str).str.casefold().str.contains(search, regex=False)
        filtered = filtered[name_match | nim_match]

    total = len(filtered)
    hadir = int((filtered["Status Kehadiran"] == "Hadir").sum())
    izin = int((filtered["Status Kehadiran"] == "Izin").sum())
    sakit = int((filtered["Status Kehadiran"] == "Sakit").sum())
    absent = int(filtered["Status Kehadiran"].isin(["Alpa", "Tidak Hadir"]).sum())
    percent = (hadir / total * 100) if total else 0
    metrics = st.columns(5)
    for column, label, value in zip(
        metrics,
        ["Total Kehadiran", "Hadir", "Izin", "Sakit", "Tidak Hadir"],
        [total, hadir, izin, sakit, absent],
    ):
        column.metric(label, value)
    st.metric("Persentase kehadiran pada hasil filter", f"{percent:.1f}%")

    if filtered.empty:
        st.info("Tidak ada riwayat yang sesuai dengan filter.")
    else:
        display = filtered.copy()
        display.insert(0, "No.", range(1, len(display) + 1))
        st.dataframe(
            display[
                [
                    "No.",
                    "Nama Mahasiswa",
                    "NIM",
                    "Mata Kuliah",
                    "Hari",
                    "Tanggal",
                    "Jam",
                    "Metode Absensi",
                    "Status Kehadiran",
                ]
            ],
            hide_index=True,
            width="stretch",
        )
        csv_data = display.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Download rekap CSV",
            data=csv_data,
            file_name="presenza_rekap.csv",
            mime="text/csv",
        )
        try:
            excel_buffer = BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                display.to_excel(writer, index=False, sheet_name="Rekap Absensi")
            st.download_button(
                "Download rekap Excel",
                data=excel_buffer.getvalue(),
                file_name="presenza_rekap.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        except ImportError:
            st.caption("Ekspor Excel tidak tersedia. Instal openpyxl untuk mengaktifkannya.")

    st.markdown('<div class="section-heading">Persentase kehadiran per mata kuliah</div>', unsafe_allow_html=True)
    if filtered.empty:
        st.info("Grafik akan tampil setelah ada data absensi.")
    else:
        chart_source = filtered.assign(
            Hadir=filtered["Status Kehadiran"].eq("Hadir").astype(int)
        )
        chart_data = (
            chart_source.groupby("Mata Kuliah")["Hadir"]
            .mean()
            .mul(100)
            .round(1)
            .rename("Kehadiran (%)")
        )
        st.bar_chart(chart_data)


def _render_classes() -> None:
    st.subheader("Data Kelas")
    classes = core.load_classes()
    edited = st.data_editor(
        classes,
        num_rows="dynamic",
        width="stretch",
        hide_index=True,
        column_config={
            "Nama Mata Kuliah": st.column_config.TextColumn("Nama Mata Kuliah", required=True),
            "Hari": st.column_config.SelectboxColumn("Hari", options=core.WEEKDAYS, required=True),
            "Jam Mulai": st.column_config.TextColumn("Jam Mulai (opsional)", help="Format 24 jam: HH:MM"),
            "Jam Selesai": st.column_config.TextColumn("Jam Selesai (opsional)", help="Format 24 jam: HH:MM"),
            "Nama Dosen": st.column_config.TextColumn("Nama Dosen (opsional)"),
            "Ruang Kelas": st.column_config.TextColumn("Ruang Kelas (opsional)"),
            "Keterangan": st.column_config.TextColumn("Keterangan (opsional)"),
        },
        key="class_editor",
    )
    if st.button("Simpan Perubahan Data Kelas", key="save_classes"):
        cleaned = edited.reindex(columns=core.CLASS_COLUMNS).fillna("")
        cleaned["Nama Mata Kuliah"] = cleaned["Nama Mata Kuliah"].astype(str).str.strip()
        cleaned["Hari"] = cleaned["Hari"].astype(str).str.strip()
        cleaned = cleaned[cleaned["Nama Mata Kuliah"] != ""]
        if cleaned["Nama Mata Kuliah"].str.contains("|", regex=False).any():
            st.error("Nama mata kuliah tidak boleh menggunakan karakter |.")
        elif cleaned["Nama Mata Kuliah"].duplicated().any():
            st.error("Nama mata kuliah harus unik.")
        elif not cleaned["Hari"].isin(core.WEEKDAYS).all():
            st.error("Pilih hari perkuliahan yang valid untuk setiap mata kuliah.")
        else:
            invalid_time = False
            for column in ("Jam Mulai", "Jam Selesai"):
                cleaned[column] = cleaned[column].astype(str).str.strip()
                for value in cleaned[column]:
                    if value:
                        try:
                            datetime.strptime(value, "%H:%M")
                        except ValueError:
                            invalid_time = True
                            break
                if invalid_time:
                    break
            if invalid_time:
                st.error("Format jam tidak valid. Gunakan format 24 jam HH:MM, misalnya 08:30.")
            else:
                core.save_classes(cleaned)
                st.success("Data kelas berhasil disimpan.")
                st.rerun()
    st.caption("Jam, dosen, ruang, dan keterangan sengaja dikosongkan sampai Anda mengisinya.")


def render_recap() -> None:
    core.render_page_header()
    st.title("REKAP")
    st.caption("Riwayat, statistik kehadiran, dan pengelolaan data kelas.")
    history_tab, classes_tab = st.tabs(["Rekap & Riwayat", "Data Kelas"])
    with history_tab:
        _render_history()
    with classes_tab:
        _render_classes()


render_recap()
