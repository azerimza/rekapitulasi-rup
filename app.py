import streamlit as st
from laporan import tampilkan_menu_laporan
from perbandingan import tampilkan_menu_perbandingan
from rekonsiliasi import tampilkan_menu_rekonsiliasi
from teguran import tampilkan_menu_teguran

# ==============================================================================
# KONFIGURASI HALAMAN UTAMA
# ==============================================================================
st.set_page_config(
    page_title="Audit Center PBJ - Provinsi Lampung",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==============================================================================
# PEMETAAN MENU (ROUTER)
# ==============================================================================
MENU_MAPPING = {
    "📋 Ekstrak & Laporan RUP": tampilkan_menu_laporan,
    "⚖️ Perbandingan OPD": tampilkan_menu_perbandingan,
    "🔄 Rekonsiliasi RUP & Realisasi": tampilkan_menu_rekonsiliasi,
    "🚨 Pemeriksaan PBJ OPD": tampilkan_menu_teguran,
}

# ==============================================================================
# NAVIGASI SIDEBAR
# ==============================================================================
with st.sidebar:
    st.title("🏛️ Audit Center PBJ")
    st.caption("Biro Pengadaan Barang dan Jasa\nSetda Provinsi Lampung")
    st.divider()

    pilihan_menu = st.radio(
        "Pilih Menu:",
        options=list(MENU_MAPPING.keys()),
        index=0
    )
    st.divider()
    st.caption("✨ Dikembangkan oleh **Reza Saputra Azmi**")

# ==============================================================================
# EKSEKUSI MENU TERPILIH
# ==============================================================================
halaman_aktif = MENU_MAPPING[pilihan_menu]
halaman_aktif()
