import io
import pandas as pd
import streamlit as st


def tampilkan_menu_rekonsiliasi():
  # ==============================================================================
  # 1. TEMA VISUAL DASHBOARD
  # ==============================================================================
  st.markdown(
      """
    <style>
        .reportview-container .main .block-container { padding-top: 2rem; }
        .stat-card {
            background: linear-gradient(145deg, #ffffff, #f0f2f6);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 4px 4px 10px rgba(0,0,0,0.05);
            text-align: center;
            border-left: 5px solid #0c2461;
            margin-bottom: 1rem;
        }
        .stat-label { font-size: 15px; color: #555; text-transform: uppercase; letter-spacing: 1px; font-weight: 600;}
        .stat-value-pkt { font-size: 24px; color: #0c2461; font-weight: 800; margin-top: 10px; }
        .stat-value-rp { font-size: 18px; color: #27ae60; font-weight: 700; }
        h2, h3 { color: #0c2461; font-weight: 700; }
    </style>
    """,
      unsafe_allow_html=True,
  )

  if "data_proses" not in st.session_state:
    st.session_state.data_proses = None

  # ==============================================================================
  # 2. HEADER UTAMA & FILTER SIDEBAR
  # ==============================================================================
  col_logo, col_title = st.columns([1, 8])
  with col_logo:
    st.markdown("<h1>📊</h1>", unsafe_allow_html=True)
  with col_title:
    st.title("Sistem Rekonsiliasi SIRUP & Realisasi")
    st.markdown(
        "Analisis Komprehensif Data Perencanaan vs Realisasi Anggaran"
    )

  with st.sidebar:
    st.header("📂 Unggah Berkas")
    st.info(
        "Format berkas yang didukung: CSV atau Excel (.xlsx / .xls) resmi dari"
        " sistem."
    )

    file_ren = st.file_uploader(
        "1. Data Perencanaan (RUP)",
        type=["csv", "xlsx", "xls"],
        key="uploader_rekon_ren",
    )
    file_real = st.file_uploader(
        "2. Data Realisasi",
        type=["csv", "xlsx", "xls"],
        key="uploader_rekon_real",
    )

    tombol_proses = st.button(
        "🔄 Proses Data Rekonsiliasi", use_container_width=True, type="primary"
    )
    st.divider()

  # ==============================================================================
  # 3. ENGINE PEMROSESAN & STANDARDISASI DATA
  # ==============================================================================
  if file_ren and file_real and tombol_proses:
    with st.spinner("Menyelaraskan data RUP dan Realisasi..."):

      def baca_berkas(file_obj):
        if file_obj.name.lower().endswith(".csv"):
          return pd.read_csv(file_obj)
        else:
          return pd.read_excel(file_obj)

      df_ren = baca_berkas(file_ren)
      df_real = baca_berkas(file_real)

      # Kamus Pemetaan Kolom Pintar Otomatis
      for df in [df_ren, df_real]:
        rename_dict = {}
        for col in df.columns:
          col_clean = (
              str(col).strip().lower().replace("_", " ").replace(".", "")
          )
          if col_clean in [
              "total nilai",
              "total nilai (rp)",
              "pagu",
              "nilai",
              "pagu anggaran",
          ]:
            rename_dict[col] = "Total Nilai (Rp)"
          elif col_clean in ["kode rup", "rup", "id rup", "kode_rup"]:
            rename_dict[col] = "Kode RUP"
          elif col_clean in [
              "nama satuan kerja",
              "satuan kerja",
              "satker",
              "nama satker",
              "opd",
              "nama opd",
          ]:
            rename_dict[col] = "Nama Satuan Kerja"
          elif col_clean in ["metode pengadaan", "metode", "metode_pengadaan"]:
            rename_dict[col] = "Metode Pengadaan"
          elif col_clean in ["sumber transaksi", "sumber", "sumber_transaksi"]:
            rename_dict[col] = "Sumber Transaksi"
          elif col_clean in ["cara pengadaan", "cara", "cara_pengadaan"]:
            rename_dict[col] = "Cara Pengadaan"
          elif col_clean in [
              "nama penyedia",
              "penyedia",
              "rekanan",
              "nama rekanan",
              "nama_penyedia",
          ]:
            rename_dict[col] = "Nama Penyedia"
          elif col_clean in ["nama paket", "paket", "nama_paket", "kegiatan"]:
            rename_dict[col] = "Nama Paket"
        df.rename(columns=rename_dict, inplace=True)

      val_col = "Total Nilai (Rp)"
      rup_col = "Kode RUP"

      # Pembersihan Nominal Anggaran
      for df in [df_ren, df_real]:
        if val_col in df.columns:
          if df[val_col].dtype == object:
            df[val_col] = (
                df[val_col]
                .astype(str)
                .str.replace("Rp", "", case=False, regex=False)
                .str.replace(".", "", regex=False)
                .str.replace(",", ".", regex=False)
                .str.strip()
            )
          df[val_col] = pd.to_numeric(df[val_col], errors="coerce").fillna(0)

      # Standardisasi Kode RUP
      for df in [df_ren, df_real]:
        if rup_col in df.columns:
          df[rup_col] = (
              df[rup_col]
              .astype(str)
              .str.strip()
              .str.replace(r"\.0$", "", regex=True)
          )

      # Pembersihan Teks Kolom Utama
      for df in [df_ren, df_real]:
        for col in [
            "Metode Pengadaan",
            "Sumber Transaksi",
            "Cara Pengadaan",
            "Nama Satuan Kerja",
            "Nama Penyedia",
            "Nama Paket",
        ]:
          if col in df.columns:
            df[col] = df[col].fillna("").astype(str).str.strip()

      # Hilangkan duplikasi data pada Master Perencanaan (RUP) untuk basis pencarian
      df_ren_clean = df_ren[df_ren[rup_col].str.lower() != "nan"].drop_duplicates(
          subset=[rup_col]
      )

      st.session_state.data_proses = {
          "df_ren": df_ren_clean,
          "df_real": df_real,
          "val_col": val_col,
          "rup_col": rup_col,
      }
      st.success("Data berhasil diselaraskan!")

  # ==============================================================================
  # 4. RENDER VISUAL DASHBOARD & TABULAR PREVIEW
  # ==============================================================================
  if st.session_state.get("data_proses") is not None:
    dp = st.session_state["data_proses"]
    df_ren, df_real = dp["df_ren"], dp["df_real"]
    val_col, rup_col = dp["val_col"], dp["rup_col"]

    # Filter Satuan Kerja Global pada Sidebar
    list_satker = ["Semua Satuan Kerja"] + sorted(
        df_ren["Nama Satuan Kerja"].dropna().unique()
    )
    satker_terpilih = st.sidebar.selectbox(
        "Tampilkan Data Unit Kerja:", list_satker
    )

    if satker_terpilih != "Semua Satuan Kerja":
      df_ren = (
          df_ren[df_ren["Nama Satuan Kerja"] == satker_terpilih]
          if "Nama Satuan Kerja" in df_ren.columns
          else df_ren
      )
      df_real = (
          df_real[df_real["Nama Satuan Kerja"] == satker_terpilih]
          if "Nama Satuan Kerja" in df_real.columns
          else df_real
      )

    # Klasifikasi Penyedia vs Swakelola
    df_ren_penyedia = df_ren[
        ~df_ren["Metode Pengadaan"].str.contains(
            "swakelola", na=False, case=False
        )
    ]
    df_real_penyedia = df_real[
        ~df_real["Metode Pengadaan"].str.contains(
            "swakelola", na=False, case=False
        )
    ]

    df_ren_swa = df_ren[
        df_ren["Cara Pengadaan"].str.contains("swakelola", na=False, case=False)
    ]
    df_real_swa = df_real[
        df_real["Sumber Transaksi"].str.contains(
            "swakelola", na=False, case=False
        )
    ]

    # Agregasi untuk Metrik Ringkasan Atas
    agg_dict = {val_col: "sum"}
    if "Nama Penyedia" in df_real.columns:
      agg_dict["Nama Penyedia"] = lambda x: "; ".join(
          dict.fromkeys([
              str(s).strip()
              for s in x
              if str(s).strip().lower() not in ["", "nan", "none", "-"]
          ])
      )
    df_real_penyedia_sum = (
        df_real_penyedia.groupby(rup_col, as_index=False)
        .agg(agg_dict)
        .rename(columns={val_col: "Anggaran_Realisasi"})
    )

    df_ren_penyedia_clean = (
        df_ren_penyedia.drop(columns=["Nama Penyedia"])
        if "Nama Penyedia" in df_ren_penyedia.columns
        else df_ren_penyedia
    )
    df_sesuai = pd.merge(
        df_ren_penyedia_clean, df_real_penyedia_sum, on=rup_col, how="inner"
    )

    # Pembuatan Struktur Kolom Sanding
    df_sanding_raw = pd.merge(
        df_ren_penyedia,
        df_real_penyedia,
        on=rup_col,
        how="inner",
        suffixes=("_Rencana", "_Realisasi"),
    )
    df_sanding_raw["Selisih Transaksi (Rp)"] = (
        df_sanding_raw["Total Nilai (Rp)_Rencana"]
        - df_sanding_raw["Total Nilai (Rp)_Realisasi"]
    )

    kolom_sanding_urut = [
        rup_col,
        "Nama Satuan Kerja_Rencana",
        "Nama Paket_Rencana",
        "Total Nilai (Rp)_Rencana",
        "Nama Penyedia_Realisasi",
        "Total Nilai (Rp)_Realisasi",
        "Selisih Transaksi (Rp)",
        "Sumber Transaksi_Realisasi",
        "Metode Pengadaan_Rencana",
    ]

    kolom_final_sanding = [
        c for c in kolom_sanding_urut if c in df_sanding_raw.columns
    ]
    kolom_sisa_sanding = [
        c for c in df_sanding_raw.columns if c not in kolom_final_sanding
    ]
    df_sanding = (
        df_sanding_raw[kolom_final_sanding + kolom_sisa_sanding]
        .sort_values(by=[rup_col])
        .reset_index(drop=True)
    )

    mapping_nama_kolom = {
        "Nama Satuan Kerja_Rencana": "Nama OPD",
        "Nama Paket_Rencana": "Nama Paket Perencanaan (SIRUP)",
        "Total Nilai (Rp)_Rencana": "Pagu Rencana (SIRUP)",
        "Nama Penyedia_Realisasi": "Nama Penyedia (Realisasi)",
        "Total Nilai (Rp)_Realisasi": "Nilai Riil Realisasi",
        "Sumber Transaksi_Realisasi": "Platform Realisasi",
        "Metode Pengadaan_Rencana": "Metode Pemilihan",
    }
    df_sanding_view = df_sanding.rename(columns=mapping_nama_kolom)

    # Filter Kategori Sampingan
    df_real_only = df_real_penyedia[
        ~df_real_penyedia[rup_col].isin(df_ren_penyedia[rup_col])
    ]
    df_belum_teralisasi = df_ren_penyedia[
        ~df_ren_penyedia[rup_col].isin(df_real_penyedia[rup_col])
    ]
    df_swakelola_tercatat = pd.merge(
        df_ren_swa,
        df_real_swa.groupby(rup_col, as_index=False)[val_col]
        .sum()
        .rename(columns={val_col: "Anggaran_Realisasi"}),
        on=rup_col,
        how="inner",
    )
    df_ekatalog = df_real[
        df_real["Sumber Transaksi"].str.contains(
            "e-katalog|katalog", na=False, case=False
        )
    ]
    df_tokodaring = df_real[
        df_real["Sumber Transaksi"].str.contains(
            "tokodaring", na=False, case=False
        )
    ]

    def hitung(df, col):
      return len(df), df[col].sum() if col in df.columns else 0

    def add_index(df):
      df_idx = df.copy()
      df_idx.insert(0, "No", range(1, len(df) + 1))
      return df_idx

    # --- RINGKASAN METRIK UTAMA ---
    st.markdown("---")
    st.subheader("Ringkasan Status Rekonsiliasi Anggaran")
    cols = st.columns(4)
    kategori_cards = [
        ("Sesuai RUP (Agregat)", df_sesuai, "Anggaran_Realisasi"),
        ("Hanya Realisasi", df_real_only, val_col),
        ("Belum Terealisasi", df_belum_teralisasi, val_col),
        ("E-Katalog 6.0", df_ekatalog, val_col),
    ]
    for idx, (label, df_cat, col_val) in enumerate(kategori_cards):
      pkt, ang = hitung(df_cat, col_val)
      cols[idx].markdown(
          f"""
            <div class='stat-card'>
                <div class='stat-label'>{label}</div>
                <div class='stat-value-pkt'>{pkt} Paket</div>
                <div class='stat-value-rp'>Rp {ang:,.0f}</div>
            </div>
            """,
          unsafe_allow_html=True,
      )

    # --- TABEL EKSEKUTIF ---
    st.markdown("---")
    st.subheader("📋 Laporan Ringkasan Executive")
    pagu_penyedia = df_ren_penyedia[val_col].sum()
    real_penyedia = df_sesuai["Anggaran_Realisasi"].sum()
    pagu_swa = df_ren_swa[val_col].sum()
    real_swa = df_swakelola_tercatat["Anggaran_Realisasi"].sum()

    df_laporan = pd.DataFrame({
        "Jenis Pengadaan": ["Penyedia", "Swakelola", "TOTAL KESELURUHAN"],
        "Pagu Perencanaan (SIRUP)": [
            pagu_penyedia,
            pagu_swa,
            pagu_penyedia + pagu_
