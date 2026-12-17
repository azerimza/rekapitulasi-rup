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


def tampilkan_menu_laporan():
    st.title("📋 Ekstrak & Laporan RUP")
    st.write("Unggah berkas **Data Perencanaan (RUP)** untuk melihat ringkasan per Perangkat Daerah (OPD) dan mengunduh rekap dalam format Excel.")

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

    # Ringkasan Metrik
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Paket", f"{len(df_view):,}")
    col2.metric("Total Pagu (Rp)", f"Rp {df_view['Total Nilai (Rp)'].sum():,.0f}")
    col3.metric("Jumlah OPD", f"{df_view['Nama Satuan Kerja'].nunique():,}")

    tab1, tab2 = st.tabs(["🏢 Rekap per OPD", "📄 Data RUP Detail (Bisa Digeser)"])

    df_rekap = (
        df_view.groupby('Nama Satuan Kerja', as_index=False)
        .agg(
            Jumlah_Paket=('Kode RUP', 'count'),
            Total_Pagu=('Total Nilai (Rp)', 'sum')
        )
        .rename(columns={
            'Nama Satuan Kerja': 'Nama OPD',
            'Jumlah_Paket': 'Jumlah Paket',
            'Total_Pagu': 'Total Pagu (Rp)'
        })
        .sort_values(by='Total Pagu (Rp)', ascending=False)
    )

    with tab1:
        st.dataframe(
            df_rekap.style.format({
                'Jumlah Paket': '{:,.0f}',
                'Total Pagu (Rp)': 'Rp {:,.0f}'
            }),
            use_container_width=True,
            hide_index=True,
            height=450
        )

    with tab2:
        st.caption("Geser bilah di bawah tabel (atau gunakan tombol panah keyboard) untuk melihat semua kolom. Pratinjau menampilkan maksimal 200 baris pertama agar ringan.")
        df_tampil = df_view.head(200).copy()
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

    # Unduh Excel (berisi seluruh baris df_view)
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        df_rekap.to_excel(writer, sheet_name='Rekap_OPD', index=False)
        df_view.to_excel(writer, sheet_name='Data_RUP_Detail', index=False)
        ws_rekap = writer.sheets['Rekap_OPD']
        ws_rekap.set_column(0, 0, 40)
        ws_rekap.set_column(1, 1, 15)
        ws_rekap.set_column(2, 2, 20)

    st.download_button(
        label="📥 Unduh Laporan RUP (Excel)",
        data=out.getvalue(),
        file_name=f"Laporan_RUP_{opd_terpilih.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )
