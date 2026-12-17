import streamlit as st

# ==========================================
# KONFIGURASI HALAMAN UTAMA
# ==========================================
st.set_page_config(
    page_title="Dasbor Pusat Audit PBJ", page_icon="📊", layout="wide"
)

# ==========================================
# IMPORT MODUL MENU (SAFE IMPORT)
# ==========================================
try:
  from laporan import tampilkan_menu_laporan
except ImportError:
  tampilkan_menu_laporan = None

try:
  from perbandingan import tampilkan_menu_perbandingan
except ImportError:
  tampilkan_menu_perbandingan = None

try:
  from rekonsiliasi import tampilkan_menu_rekonsiliasi
except ImportError:
  tampilkan_menu_rekonsiliasi = None

# ==========================================
# DAFTAR MENU NAVIGASI (SIDEBAR)
# ==========================================
st.sidebar.title("🧭 Menu Navigasi")

MENU_MAPPING = {
    "📑 Ekstrak Laporan RUP": tampilkan_menu_laporan,
    "⚖️ Perbandingan OPD": tampilkan_menu_perbandingan,
    "🔄 Rekonsiliasi SIRUP & Realisasi": tampilkan_menu_rekonsiliasi,
}

menu_terpilih = st.sidebar.radio(
    "Pilih Fitur Analisis:", list(MENU_MAPPING.keys())
)
st.sidebar.markdown("---")

# ==========================================
# ROUTING HALAMAN
# ==========================================
fungsi_menu = MENU_MAPPING.get(menu_terpilih)

if fungsi_menu is not None:
  fungsi_menu()
else:
  st.error(
      f"❌ Modul untuk menu **{menu_terpilih}** belum ditemukan atau gagal"
      " dimuat. Pastikan file `.py` terkait sudah ada di repositori GitHub dan"
      " memiliki fungsi utamanya."
  )
