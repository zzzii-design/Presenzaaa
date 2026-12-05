from __future__ import annotations

import html
from pathlib import Path

import streamlit as st

import dashboard as core


def render_profile() -> None:
    core.render_page_header()
    st.title("PROFIL MAHASISWA")
    st.caption("Kelola informasi akademik dan identitas profil Anda.")

    profile = core.load_profile()
    if "profile_editing" not in st.session_state:
        st.session_state["profile_editing"] = not bool(profile["NIM"])

    if st.session_state["profile_editing"]:
        with st.form("profile_form"):
            full_name = st.text_input("Nama Lengkap *", value=profile["Nama Lengkap"])
            nim = st.text_input("NIM *", value=profile["NIM"])
            origin = st.text_input("Asal *", value=profile["Asal"])
            program = st.text_input("Program Studi *", value=profile["Program Studi"])
            cohort = st.text_input("Angkatan *", value=profile["Angkatan"])
            email = st.text_input("Email (opsional)", value=profile["Email"])
            statuses = ["Aktif", "Cuti", "Lulus"]
            status_index = statuses.index(profile["Status Mahasiswa"]) if profile["Status Mahasiswa"] in statuses else 0
            status = st.selectbox("Status Mahasiswa", statuses, index=status_index)
            photo = st.file_uploader(
                "Foto profil (opsional)",
                type=["png", "jpg", "jpeg", "webp"],
                help="Foto disimpan lokal di folder data aplikasi.",
            )
            submitted = st.form_submit_button("Simpan Perubahan", width="stretch")

        if submitted:
            required = {
                "Nama Lengkap": full_name.strip(),
                "NIM": nim.strip(),
                "Asal": origin.strip(),
                "Program Studi": program.strip(),
                "Angkatan": cohort.strip(),
            }
            missing = [label for label, value in required.items() if not value]
            if missing:
                st.error("Lengkapi kolom wajib: " + ", ".join(missing))
            elif email.strip() and ("@" not in email.strip() or "." not in email.strip().split("@")[-1]):
                st.error("Format email belum valid.")
            else:
                photo_path = profile["Foto Profil"]
                if photo is not None:
                    suffix = Path(photo.name).suffix.lower()
                    if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
                        st.error("Format foto harus PNG, JPG, atau WEBP.")
                        st.stop()
                    core.DATA_DIR.mkdir(parents=True, exist_ok=True)
                    photo_path = str(core.DATA_DIR / f"profile_photo{suffix}")
                    with open(photo_path, "wb") as image_file:
                        image_file.write(photo.getvalue())
                updated = {
                    **required,
                    "Email": email.strip(),
                    "Status Mahasiswa": status,
                    "Foto Profil": photo_path,
                }
                core.save_profile(updated)
                st.session_state["profile_editing"] = False
                st.success("Profil berhasil disimpan.")
                st.rerun()
    else:
        left, right = st.columns([1, 2])
        with left:
            photo_path = profile["Foto Profil"]
            if photo_path and Path(photo_path).is_file():
                st.image(photo_path, width="stretch")
            else:
                st.markdown(
                    """
                    <div class="profile-card" style="text-align:center; padding:48px 12px;">
                        <div style="font-size:2.5rem;">◉</div>
                        <div class="profile-value">PRESENZA</div>
                        <div class="profile-label">Student profile</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        with right:
            fields = [
                ("Nama Lengkap", profile["Nama Lengkap"]),
                ("NIM", profile["NIM"]),
                ("Asal", profile["Asal"]),
                ("Program Studi", profile["Program Studi"]),
                ("Angkatan", profile["Angkatan"]),
                ("Email", profile["Email"] or "Belum diisi"),
                ("Status Mahasiswa", profile["Status Mahasiswa"]),
            ]
            rendered = "".join(
                f'<div class="profile-label">{html.escape(label)}</div>'
                f'<div class="profile-value">{html.escape(value)}</div>'
                for label, value in fields
            )
            st.markdown(
                f'<div class="profile-card">{rendered}<div class="gold-rule"></div></div>',
                unsafe_allow_html=True,
            )
        if st.button("Edit Profil", width="content"):
            st.session_state["profile_editing"] = True
            st.rerun()


render_profile()
