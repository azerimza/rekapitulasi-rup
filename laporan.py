import io
import pandas as pd
import streamlit as st


def _rapikan_kolom_rup(df):
    rename_dict = {}
    sudah_dipakai = set()
    for col in df.columns:
        col_clean = str(col).strip().lower().replace('_', ' ').replace('.', '')
        target = None
        if col_clean in ['total nilai', 'total nilai (rp)', 'pagu', 'nilai', 'pagu anggaran']:
            target = 'Total Nilai (Rp)'
        elif col_clean in ['kode rup', 'rup', 'id rup']:
            target = 'Kode RUP'
        elif col_clean in ['nama satuan kerja', 'satuan kerja', 'satker', 'nama satker', 'opd', 'nama opd']:
            target = 'Nama Satuan Kerja'
        elif col_clean in ['metode pengadaan', 'metode', 'metode pemilihan']:
            target = 'Metode Pengadaan'
        elif col_clean in ['cara pengadaan', 'cara', 'kategori']:
            target = 'Cara Pengadaan'
        elif col_clean in ['jenis pengadaan', 'jenis']:
            target = 'Jenis Pengadaan'
        elif col_clean in ['nama paket', 'paket', 'kegiatan']:
            target = 'Nama Paket'

        if target and target not in sudah_dipakai:
            rename_dict[col] = target
            sudah_dipakai.add(target)

    df = df.rename(columns=rename_dict)
    df = df.loc[:, ~df.columns.duplicated()].copy()

    if 'Total Nilai (Rp)' in df.columns:
        if df['Total Nilai (Rp)'].dtype == object:
            df['Total Nilai (Rp)'] = (
                df['Total Nilai (Rp)'].astype(str)
                .str.replace('Rp', '', case=False, regex=False)
                .str.replace('.', '', regex=False)
                .str.replace(',', '.', regex=False)
                .str.strip()
            )
        df['Total Nilai (Rp)'] = pd.to_numeric(df['Total Nilai (Rp)'], errors='coerce').fillna(0)
    else:
        df['Total Nilai (Rp)'] = 0.0

    for col in ['Kode RUP', 'Nama Satuan Kerja', 'Cara Pengadaan', 'Jenis Pengadaan', 'Metode Pengadaan', 'Nama Paket']:
        if col in df.columns:
            df[col] = df[col].fillna('').astype(str).str.strip()
        else:
            df[col] = ''

    return df


def _klasifikasi_cara(df):
    is_penyedia = df['Cara Pengadaan'].str.contains('penyedia', na=False, case=False)
    is_swakelola = df['Cara Pengadaan'].str.contains('swakelola', na=False, case=False) & ~is_penyedia
    df_penyedia = df[is_penyedia].copy()
    df_swakelola = df[is_swakelola].copy()
    return df_penyedia, df_swakelola


def _render_tabel_scroll(df_source, max_baris=200):
    st.caption(
        f"Geser bilah di bawah tabel (atau gunakan tombol panah keyboard) untuk melihat semua kolom. "
        f"Pratinjau menampilkan maksimal {max_baris} baris pertama agar ringan."
    )
    df_tampil = df_source.head(max_baris).copy()
    html_tabel = df_tampil.to_html(index=False, classes="tabel-scroll")
    st.markdown(
        f"""
        <style>
        .wadah-scroll {{
            width: 100%;
            max-height: 450px;
            overflow-x: auto;
            overflow-y: auto;
            border: 1px solid #ddd;
        }}
        .tabel-scroll {{
            border-collapse: collapse;
            white-space: nowrap;
            font-size: 13px;
            width: max-content;
        }}
        .tabel-scroll th, .tabel-scroll td {{
            border: 1px solid #ddd;
            padding: 6px 10px;
            text-align: left;
        }}
        .tabel-scroll th {{
            position: sticky;
            top: 0;
            background-color: #f0f2f6;
            z-index: 1;
        }}
        </style>
        <div class="wadah-scroll">
            {html_tabel}
        </div>
        """,
        unsafe_allow_html=True,
    )


def tampilkan_menu_laporan():
    st.title("📋 Ekstrak & Laporan RUP")
    st.write("Unggah berkas **Data Perencanaan (RUP)** untuk memisahkan otomatis paket **Penyedia** dan **Swakelola**, melihat ringkasan per Perangkat Daerah (OPD), dan mengunduh rekap Excel.")

    with st.sidebar:
        st.header("📂 Unggah Berkas RUP")
        file_rup = st.file_uploader(
            "Data Perencanaan (RUP)",
            type=['csv', 'xlsx', 'xls'],
            key="uploader_laporan_rup"
        )
        st.divider()

    if not file_rup:
        st.info("💡 Silakan unggah berkas **Data RUP** (.csv / .xlsx / .xls) di bilah samping kiri.")
        return

    try:
        if file_rup.name.lower().endswith('.csv'):
            df_raw = pd.read_csv(file_rup)
        else:
            df_raw = pd.read_excel(file_rup)

        df = _rapikan_kolom_rup(df_raw)
    except Exception as e:
        st.error(f"Gagal membaca berkas: {e}")
        return

    # Filter OPD di Sidebar
    list_opd = ["Semua Satuan Kerja"] + sorted(
        [s for s in df['Nama Satuan Kerja'].dropna().unique() if str(s).strip() != '']
    )
    opd_terpilih = st.sidebar.selectbox("Filter Unit Kerja / OPD:", list_opd, key="filter_laporan_opd")

    if opd_terpilih != "Semua Satuan Kerja":
        df_view = df[df['Nama Satuan Kerja'] == opd_terpilih].copy()
    else:
        df_view = df.copy()

    # Pisahkan Penyedia dan Swakelola
    df_penyedia, df_swakelola = _klasifikasi_cara(df_view)

    # Ringkasan Metrik (Terpisah Penyedia vs Swakelola)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Paket Penyedia", f"{len(df_penyedia):,}", f"Rp {df_penyedia['Total Nilai (Rp)'].sum():,.0f}")
    col2.metric("Paket Swakelola", f"{len(df_swakelola):,}", f"Rp {df_swakelola['Total Nilai (Rp)'].sum():,.0f}")
    col3.metric("Total Paket", f"{len(df_view):,}")
    col4.metric("Total Pagu (Rp)", f"Rp {df_view['Total Nilai (Rp)'].sum():,.0f}")

    # Rekap per OPD (Pisah Penyedia & Swakelola)
    rekap_all = (
        df_view.groupby('Nama Satuan Kerja', as_index=False)
        .agg(Total_Paket=('Kode RUP', 'count'), Total_Pagu=('Total Nilai (Rp)', 'sum'))
    )
    rekap_peny = (
        df_penyedia.groupby('Nama Satuan Kerja', as_index=False)
        .agg(Paket_Penyedia=('Kode RUP', 'count'), Pagu_Penyedia=('Total Nilai (Rp)', 'sum'))
    )
    rekap_swak = (
        df_swakelola.groupby('Nama Satuan Kerja', as_index=False)
        .agg(Paket_Swakelola=('Kode RUP', 'count'), Pagu_Swakelola=('Total Nilai (Rp)', 'sum'))
    )

    df_rekap = (
        rekap_all
        .merge(rekap_peny, on='Nama Satuan Kerja', how='left')
        .merge(rekap_swak, on='Nama Satuan Kerja', how='left')
        .fillna(0)
    )
    df_rekap = df_rekap[[
        'Nama Satuan Kerja',
        'Paket_Penyedia', 'Pagu_Penyedia',
        'Paket_Swakelola', 'Pagu_Swakelola',
        'Total_Paket', 'Total_Pagu'
    ]].rename(columns={
        'Nama Satuan Kerja': 'Nama OPD',
        'Paket_Penyedia': 'Paket Penyedia',
        'Pagu_Penyedia': 'Pagu Penyedia (Rp)',
        'Paket_Swakelola': 'Paket Swakelola',
        'Pagu_Swakelola': 'Pagu Swakelola (Rp)',
        'Total_Paket': 'Total Paket',
        'Total_Pagu': 'Total Pagu (Rp)'
    }).sort_values(by='Total Pagu (Rp)', ascending=False)

    tab1, tab2, tab3, tab4 = st.tabs([
        "🏢 Rekap per OPD",
        "🛒 Detail Penyedia",
        "🤝 Detail Swakelola",
        "📄 Semua Data RUP"
    ])

    with tab1:
        st.dataframe(
            df_rekap.style.format({
                'Paket Penyedia': '{:,.0f}',
                'Pagu Penyedia (Rp)': 'Rp {:,.0f}',
                'Paket Swakelola': '{:,.0f}',
                'Pagu Swakelola (Rp)': 'Rp {:,.0f}',
                'Total Paket': '{:,.0f}',
                'Total Pagu (Rp)': 'Rp {:,.0f}',
            }),
            use_container_width=True,
            hide_index=True,
            height=450
        )

    with tab2:
        _render_tabel_scroll(df_penyedia)

    with tab3:
        _render_tabel_scroll(df_swakelola)

    with tab4:
        _render_tabel_scroll(df_view)

    # Unduh Excel (Pisah Sheet)
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        df_rekap.to_excel(writer, sheet_name='Rekap_OPD', index=False)
        df_penyedia.to_excel(writer, sheet_name='Detail_Penyedia', index=False)
        df_swakelola.to_excel(writer, sheet_name='Detail_Swakelola', index=False)
        ws_rekap = writer.sheets['Rekap_OPD']
        ws_rekap.set_column(0, 0, 40)
        ws_rekap.set_column(1, 6, 18)

    st.download_button(
        label="📥 Unduh Laporan RUP (Excel - Pisah Penyedia & Swakelola)",
        data=out.getvalue(),
        file_name=f"Laporan_RUP_{opd_terpilih.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )
