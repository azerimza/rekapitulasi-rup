import streamlit as st
from laporan import tampilkan_menu_laporan
from perbandingan import tampilkan_menu_perbandingan
from rekonsiliasi import tampilkan_menu_rekonsiliasi
from teguran import tampilkan_menu_teguran
from metode import tampilkan_menu_metode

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
# WATERMARK / CREDIT BAWAH TENGAH
# ==============================================================================
st.markdown(
    """
    <style>
    .credit-pojok {
        position: fixed;
        bottom: 1rem;
        left: 50%;
        transform: translateX(-50%);
        z-index: 9999;
        font-size: 13px;
        color: #555;
        background-color: rgba(240, 242, 246, 0.9);
        padding: 4px 14px;
        border-radius: 20px;
        border: 1px solid #d0d7de;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
        white-space: nowrap;
    }
    </style>
    <div class="credit-pojok">
        ✨ Dikembangkan oleh <b>Reza Saputra Azmi</b>
    </div>
    """,
    unsafe_allow_html=True
)

# ==============================================================================
# PEMETAAN MENU (ROUTER)
# ==============================================================================
MENU_MAPPING = {
    "📋 Ekstrak & Laporan RUP": tampilkan_menu_laporan,
    "⚖️ Perbandingan OPD": tampilkan_menu_perbandingan,
    "🔄 Rekonsiliasi RUP & Realisasi": tampilkan_menu_rekonsiliasi,
    "🚨 Pemeriksaan PBJ OPD": tampilkan_menu_teguran,
    "📊 Kertas Kerja PIC (RUP & Realisasi)": tampilkan_menu_metode,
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

# ==============================================================================
# EKSEKUSI MENU TERPILIH
# ==============================================================================
halaman_aktif = MENU_MAPPING[pilihan_menu]
halaman_aktif()
