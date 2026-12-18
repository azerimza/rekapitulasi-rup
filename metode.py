import io
import pandas as pd
import streamlit as st


DAFTAR_METODE = [
    "TENDER",
    "E-PURCHASING",
    "PENGADAAN LANGSUNG",
    "PENUNJUKAN LANGSUNG",
    "DIKECUALIKAN",
    "SELEKSI",
    "TENDER CEPAT",
    "PEMBAYARAN UNTUK KONTRAK TAHUN JAMAK",
    "SAYEMBARA",
    "KONTES",
    "DARURAT",
]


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

    for col in ['Kode RUP', 'Nama Satuan Kerja', 'Metode Pengadaan', 'Cara Pengadaan']:
        if col in df.columns:
            df[col] = df[col].fillna('').astype(str).str.strip()
        else:
            df[col] = ''

    return df


def _normalisasi_metode(teks):
    """Cocokkan teks metode pengadaan dari file RUP ke 11 kategori standar."""
    t = str(teks).upper().strip()
    if 'TENDER CEPAT' in t:
        return 'TENDER CEPAT'
    if 'E-PURCHASING' in t or 'EPURCHASING' in t or 'E PURCHASING' in t:
        return 'E-PURCHASING'
    if 'PENGADAAN LANGSUNG' in t:
        return 'PENGADAAN LANGSUNG'
    if 'PENUNJUKAN LANGSUNG' in t:
        return 'PENUNJUKAN LANGSUNG'
    if 'DIKECUALIKAN' in t:
        return 'DIKECUALIKAN'
    if 'SELEKSI' in t:
        return 'SELEKSI'
    if 'TENDER' in t:
        return 'TENDER'
    if 'TAHUN JAMAK' in t or 'KONTRAK TAHUN JAMAK' in t:
        return 'PEMBAYARAN UNTUK KONTRAK TAHUN JAMAK'
    if 'SAYEMBARA' in t:
        return 'SAYEMBARA'
    if 'KONTES' in t:
        return 'KONTES'
    if 'DARURAT' in t:
        return 'DARURAT'
    return 'LAINNYA'


def _buat_excel_metode(df_rekap, opd_terpilih):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        wb = writer.book
        ws = wb.add_worksheet('Rekap_Metode')

        font_base = {'font_name': 'Calibri', 'font_size': 11}
        fmt_judul = wb.add_format({**font_base, 'bold': True, 'font_size': 12, 'align': 'center'})
        fmt_header = wb.add_format({
            **font_base, 'bold': True, 'align': 'center', 'valign': 'vcenter',
            'text_wrap': True, 'border': 1, 'bg_color': '#F2F2F2'
        })
        fmt_no = wb.add_format({**font_base, 'align': 'center', 'valign': 'vcenter', 'border': 1})
        fmt_text = wb.add_format({**font_base, 'align': 'left', 'valign': 'vcenter', 'text_wrap': True, 'border': 1})
        fmt_num = wb.add_format({**font_base, 'num_format': '#,##0', 'align': 'right', 'valign': 'vcenter', 'border': 1})
        fmt_pct = wb.add_format({**font_base, 'num_format': '0.00%', 'align': 'right', 'valign': 'vcenter', 'border': 1})

        fmt_total_lbl = wb.add_format({**font_base, 'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#E8EEF5'})
        fmt_total_num = wb.add_format({**font_base, 'bold': True, 'num_format': '#,##0', 'align': 'right', 'valign': 'vcenter', 'border': 1, 'bg_color': '#E8EEF5'})
        fmt_total_pct = wb.add_format({**font_base, 'bold': True, 'num_format': '0.00%', 'align': 'right', 'valign': 'vcenter', 'border': 1, 'bg_color': '#E8EEF5'})

        ws.merge_range('A1:E1', f'REKAPITULASI METODE PENGADAAN — {opd_terpilih.upper()}', fmt_judul)

        headers = ['NO', 'METODE PENGADAAN', 'NILAI PAGU', 'PROSENTASE', 'JUMLAH PAKET']
        for col_idx, h in enumerate(headers):
            ws.write(2, col_idx, h, fmt_header)
        ws.set_row(2, 28)

        row_idx = 3
        for _, r in df_rekap.iterrows():
            ws.write(row_idx, 0, int(r['NO']), fmt_no)
            ws.write(row_idx, 1, r['METODE PENGADAAN'], fmt_text)
            ws.write(row_idx, 2, float(r['NILAI PAGU']), fmt_num)
            ws.write(row_idx, 3, float(r['PROSENTASE']), fmt_pct)
            ws.write(row_idx, 4, int(r['JUMLAH PAKET']), fmt_num)
            if len(str(r['METODE PENGADAAN'])) > 25:
                ws.set_row(row_idx, 30)
            row_idx += 1

        # Baris TOTAL
        ws.merge_range(row_idx, 0, row_idx, 1, 'TOTAL', fmt_total_lbl)
        ws.write(row_idx, 2, float(df_rekap['NILAI PAGU'].sum()), fmt_total_num)
        ws.write(row_idx, 3, float(df_rekap['PROSENTASE'].sum()), fmt_total_pct)
        ws.write(row_idx, 4, int(df_rekap['JUMLAH PAKET'].sum()), fmt_total_num)

        ws.set_column(0, 0, 6)
        ws.set_column(1, 1, 36)
        ws.set_column(2, 2, 20)
        ws.set_column(3, 3, 14)
        ws.set_column(4, 4, 15)

    return out.getvalue()


def tampilkan_menu_metode():
    st.title("📊 Rekap Metode Pengadaan")
    st.write(
        "Unggah berkas **Data Perencanaan (RUP)** untuk menghitung rekapitulasi "
        "**11 Metode Pengadaan** lengkap dengan **Nilai Pagu**, **Prosentase**, dan **Jumlah Paket**."
    )

    with st.sidebar:
        st.header("📂 Unggah Berkas RUP")
        file_rup = st.file_uploader(
            "Data Perencanaan (RUP)",
            type=['csv', 'xlsx', 'xls'],
            key="uploader_metode_rup"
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
    opd_terpilih = st.sidebar.selectbox("Filter Unit Kerja / OPD:", list_opd, key="filter_metode_opd")

    if opd_terpilih != "Semua Satuan Kerja":
        df_view = df[df['Nama Satuan Kerja'] == opd_terpilih].copy()
    else:
        df_view = df.copy()

    # Opsi filter hanya Penyedia (opsional, karena metode pengadaan biasanya melekat pada Penyedia)
    hanya_penyedia = st.checkbox("Hanya hitung paket Penyedia (abaikan Swakelola)", value=True)
    if hanya_penyedia and df_view['Cara Pengadaan'].str.contains('penyedia', na=False, case=False).any():
        df_hitung = df_view[df_view['Cara Pengadaan'].str.contains('penyedia', na=False, case=False)].copy()
    else:
        df_hitung = df_view.copy()

    df_hitung['Metode Standar'] = df_hitung['Metode Pengadaan'].apply(_normalisasi_metode)
    total_pagu = float(df_hitung['Total Nilai (Rp)'].sum())

    baris = []
    for idx, metode in enumerate(DAFTAR_METODE, start=1):
        sub = df_hitung[df_hitung['Metode Standar'] == metode]
        pagu = float(sub['Total Nilai (Rp)'].sum())
        persen = (pagu / total_pagu) if total_pagu > 0 else 0.0
        jml_paket = int(sub['Kode RUP'].nunique()) if 'Kode RUP' in sub.columns and sub['Kode RUP'].str.strip().ne('').any() else int(len(sub))
        baris.append({
            'NO': idx,
            'METODE PENGADAAN': metode,
            'NILAI PAGU': pagu,
            'PROSENTASE': persen,
            'JUMLAH PAKET': jml_paket,
        })

    df_rekap = pd.DataFrame(baris)

    # Ringkasan Metrik
    c1, c2 = st.columns(2)
    c1.metric("Total Nilai Pagu (11 Metode)", f"Rp {df_rekap['NILAI PAGU'].sum():,.0f}")
    c2.metric("Total Jumlah Paket", f"{df_rekap['JUMLAH PAKET'].sum():,}")

    # Pratinjau Tabel
    st.dataframe(
        df_rekap.style.format({
            'NILAI PAGU': '{:,.0f}',
            'PROSENTASE': '{:.2%}',
            'JUMLAH PAKET': '{:,.0f}',
        }),
        use_container_width=True,
        hide_index=True,
        height=440,
    )

    # Unduh Excel
    excel_bytes = _buat_excel_metode(df_rekap, opd_terpilih)
    st.download_button(
        label="📥 Unduh Rekap Metode Pengadaan (Excel)",
        data=excel_bytes,
        file_name=f"Rekap_Metode_{opd_terpilih.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )
