from datetime import datetime
import io
import re
import pandas as pd
import streamlit as st


def _tanggal_hari_ini_id():
    bulan_id = {
        1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April',
        5: 'Mei', 6: 'Juni', 7: 'Juli', 8: 'Agustus',
        9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember',
    }
    sekarang = datetime.now()
    return f'{sekarang.day} {bulan_id[sekarang.month]} {sekarang.year}'


def _bersihkan_nama_opd(nama_raw):
    """Hapus kode satker di belakang tanda ' - ' seperti '- 2.13.3.32.0.00.16.0000'."""
    teks = str(nama_raw).strip()
    teks = re.sub(r'\s*-\s*[\d\.]+$', '', teks)
    return teks.strip()


def _nama_sheet_aman(nama, dipakai):
    """Excel membatasi nama sheet maks 31 karakter & tanpa karakter khusus."""
    bersih = re.sub(r'[\\/*?:\[\]]', '', _bersihkan_nama_opd(nama)).strip()
    kandidat = bersih[:31] if bersih else 'OPD'
    idx = 1
    while kandidat in dipakai:
        suffix = f"_{idx}"
        kandidat = f"{bersih[:31 - len(suffix)]}{suffix}"
        idx += 1
    dipakai.add(kandidat)
    return kandidat


def _tulis_sheet_lampiran(wb, nama_sheet, nama_opd_tampil, tanggal_surat, baris_indikator):
    ws = wb.add_worksheet(nama_sheet)

    font_base = {'font_name': 'Arial', 'font_size': 10}
    fmt_header_tbl = wb.add_format({**font_base, 'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1})
    fmt_opd = wb.add_format({**font_base, 'bold': True, 'align': 'left', 'valign': 'vcenter', 'border': 1})

    # Format Normal (Hitam)
    fmt_lbl = wb.add_format({**font_base, 'align': 'left', 'valign': 'vcenter', 'text_wrap': True, 'border': 1})
    fmt_lbl_it = wb.add_format({**font_base, 'italic': True, 'align': 'left', 'valign': 'vcenter', 'text_wrap': True, 'border': 1})
    fmt_int = wb.add_format({**font_base, 'num_format': '#,##0', 'align': 'right', 'valign': 'vcenter', 'border': 1})
    fmt_pct = wb.add_format({**font_base, 'num_format': '0.00%', 'align': 'right', 'valign': 'vcenter', 'border': 1})

    # Format Merah (Otomatis jika Realisasi kosong / 0)
    fmt_lbl_red = wb.add_format({**font_base, 'font_color': 'red', 'align': 'left', 'valign': 'vcenter', 'text_wrap': True, 'border': 1})
    fmt_int_red = wb.add_format({**font_base, 'font_color': 'red', 'num_format': '#,##0', 'align': 'right', 'valign': 'vcenter', 'border': 1})
    fmt_pct_red = wb.add_format({**font_base, 'font_color': 'red', 'num_format': '0.00%', 'align': 'right', 'valign': 'vcenter', 'border': 1})

    fmt_spacer = wb.add_format({'border': 1})
    fmt_meta = wb.add_format({**font_base, 'align': 'left'})
    fmt_meta_opd = wb.add_format({**font_base, 'bold': True, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
    fmt_meta_line = wb.add_format({**font_base, 'align': 'left', 'bottom': 6})

    # --- KOP ATAS (NAMA DINAS HURUF BESAR DI A1:F1 + TANGGAL DI D2:F2) ---
    ws.merge_range('A1:F1', nama_opd_tampil.upper(), fmt_meta_opd)
    ws.set_row(0, 24)
    ws.write('D2', 'Tanggal :', fmt_meta_line)
    ws.write('E2', tanggal_surat, fmt_meta_line)
    ws.write('F2', '', fmt_meta_line)

    ws.write('A4', 'Data Paket Pengadaan melalui :', fmt_meta)

    # --- HEADER TABEL BERTINGKAT ---
    ws.merge_range('A5:A6', 'Perangkat Daerah', fmt_header_tbl)
    ws.merge_range('B5:C5', 'RUP', fmt_header_tbl)
    ws.write('B6', 'Paket', fmt_header_tbl)
    ws.write('C6', 'Nilai (Rp.)', fmt_header_tbl)
    ws.merge_range('D5:E5', 'Realisasi', fmt_header_tbl)
    ws.write('D6', 'Paket', fmt_header_tbl)
    ws.write('E6', 'Nilai (Rp.)', fmt_header_tbl)
    ws.merge_range('F5:F6', 'Persentase\nNilai', fmt_header_tbl)

    # --- BARIS NAMA OPD ---
    ws.merge_range('A7:F7', nama_opd_tampil, fmt_opd)

    # --- ISI BARIS INDIKATOR ---
    row = 7
    if not baris_indikator:
        ws.merge_range(row, 0, row, 5, 'Tidak ada data RUP (> 0) untuk indikator teguran pada OPD ini.', fmt_lbl)
        ws.set_row(row, 24)
    else:
        for item in baris_indikator:
            rup_pkt = int(item.get('rup_pkt') or 0)
            rup_val = float(item.get('rup_val') or 0)
            real_pkt = int(item.get('real_pkt') or 0)
            real_val = float(item.get('real_val') or 0)
            persen = (real_val / rup_val) if rup_val > 0 else 0

            is_zero = (real_pkt == 0 and real_val == 0)
            f_lbl = fmt_lbl_red if is_zero else (fmt_lbl_it if item.get('italic') else fmt_lbl)
            f_int = fmt_int_red if is_zero else fmt_int
            f_pct = fmt_pct_red if is_zero else fmt_pct

            ws.write(row, 0, item['label'], f_lbl)
            ws.write(row, 1, rup_pkt, f_int)
            ws.write(row, 2, rup_val, f_int)
            ws.write(row, 3, real_pkt, f_int)
            ws.write(row, 4, real_val, f_int)
            ws.write(row, 5, persen, f_pct)
            ws.set_row(row, 30)

            row += 1
            for col in range(6):
                ws.write(row, col, '', fmt_spacer)
            ws.set_row(row, 8)
            row += 1

    ws.set_column(0, 0, 28)
    ws.set_column(1, 1, 8)
    ws.set_column(2, 2, 16)
    ws.set_column(3, 3, 8)
    ws.set_column(4, 4, 16)
    ws.set_column(5, 5, 13)


def buat_excel_lampiran_surat(nama_opd, tanggal_surat, baris_indikator):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        wb = writer.book
        _tulis_sheet_lampiran(wb, 'Lampiran_Surat', _bersihkan_nama_opd(nama_opd), tanggal_surat, baris_indikator)
    return out.getvalue()


def buat_excel_semua_opd(df_ren_all, df_real_all, list_opd, tanggal_surat):
    out = io.BytesIO()
    dipakai = set()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        wb = writer.book
        for opd in list_opd:
            df_ren = df_ren_all[df_ren_all['Nama Satuan Kerja'] == opd].copy()
            df_real = df_real_all[df_real_all['Nama Satuan Kerja'] == opd].copy()
            baris_indikator = _hitung_semua_indikator(df_ren, df_real)
            nama_sheet = _nama_sheet_aman(opd, dipakai)
            _tulis_sheet_lampiran(wb, nama_sheet, _bersihkan_nama_opd(opd), tanggal_surat, baris_indikator)
    return out.getvalue()


def _rapikan_dataframe(df):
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
        elif col_clean in ['sumber transaksi', 'sumber', 'platform']:
            target = 'Sumber Transaksi'
        elif col_clean in ['cara pengadaan', 'cara', 'kategori']:
            target = 'Cara Pengadaan'
        elif col_clean in ['jenis pengadaan', 'jenis']:
            target = 'Jenis Pengadaan'

        if target and target not in sudah_dipakai:
            rename_dict[col] = target
            sudah_dipakai.add(target)

    df = df.rename(columns=rename_dict)
    df = df.loc[:, ~df.columns.duplicated()].copy()

    val_col = 'Total Nilai (Rp)'
    rup_col = 'Kode RUP'

    if val_col in df.columns:
        if df[val_col].dtype == object:
            df[val_col] = (
                df[val_col].astype(str)
                .str.replace('Rp', '', case=False, regex=False)
                .str.replace('.', '', regex=False)
                .str.replace(',', '.', regex=False)
                .str.strip()
            )
        df[val_col] = pd.to_numeric(df[val_col], errors='coerce').fillna(0)
    else:
        df[val_col] = 0.0

    if rup_col in df.columns:
        df[rup_col] = df[rup_col].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    else:
        df[rup_col] = ''

    for col in ['Nama Satuan Kerja', 'Cara Pengadaan', 'Jenis Pengadaan', 'Metode Pengadaan', 'Sumber Transaksi']:
        if col in df.columns:
            df[col] = df[col].fillna('').astype(str).str.strip()
        else:
            df[col] = ''

    return df


def _hitung_pasangan(df_ren_sub, df_real_pool, rup_col='Kode RUP', val_col='Total Nilai (Rp)'):
    rup_pkt = int(df_ren_sub[rup_col].nunique()) if len(df_ren_sub) > 0 else 0
    rup_val = float(df_ren_sub[val_col].sum()) if len(df_ren_sub) > 0 else 0.0

    real_match = df_real_pool[df_real_pool[rup_col].isin(df_ren_sub[rup_col])]
    real_pkt = int(real_match[rup_col].nunique()) if len(real_match) > 0 else 0
    real_val = float(real_match[val_col].sum()) if len(real_match) > 0 else 0.0

    return rup_pkt, rup_val, real_pkt, real_val


def _hitung_semua_indikator(df_ren, df_real):
    is_penyedia = df_ren['Cara Pengadaan'].str.contains('penyedia', na=False, case=False)
    is_swakelola = df_ren['Cara Pengadaan'].str.contains('swakelola', na=False, case=False) & ~is_penyedia

    ren_penyedia = df_ren[is_penyedia]
    ren_swakelola = df_ren[is_swakelola]

    # Urutan & daftar 9 indikator sesuai lampiran surat lengkap
    indikator_def = [
        ('Realisasi melalui Penyedia', ren_penyedia, False),
        ('Realisasi Pengadaan Konstruksi', ren_penyedia[ren_penyedia['Jenis Pengadaan'].str.contains('konstruksi', na=False, case=False)], False),
        ('Realisasi Pengadaan Konsultansi', ren_penyedia[ren_penyedia['Jenis Pengadaan'].str.contains('konsultansi', na=False, case=False)], False),
        ('Realisasi Pengadaan Barang', ren_penyedia[ren_penyedia['Jenis Pengadaan'].str.contains('barang', na=False, case=False)], False),
        ('Realisasi Jasa Lainnya', ren_penyedia[ren_penyedia['Jenis Pengadaan'].str.contains('jasa lainnya', na=False, case=False)], False),
        ('Tender', ren_penyedia[ren_penyedia['Metode Pengadaan'].str.contains('tender', na=False, case=False) & ~ren_penyedia['Metode Pengadaan'].str.contains('seleksi', na=False, case=False)], False),
        ('Realisasi Pengadaan Langsung', ren_penyedia[ren_penyedia['Metode Pengadaan'].str.contains('pengadaan langsung', na=False, case=False)], False),
        ('E-Purchasing', ren_penyedia[ren_penyedia['Metode Pengadaan'].str.contains('e-purchasing|epurchasing|e purchasing', na=False, case=False)], True),
        ('Pencatatan Swakelola', ren_swakelola, False),
    ]

    baris = []
    for label, sub_ren, is_italic in indikator_def:
        rup_pkt, rup_val, real_pkt, real_val = _hitung_pasangan(sub_ren, df_real)
        # Sembunyikan baris jika RUP memang 0 (tidak ada paket maupun nilai)
        if rup_pkt == 0 and rup_val == 0:
            continue
        baris.append({
            'label': label,
            'rup_pkt': rup_pkt,
            'rup_val': rup_val,
            'real_pkt': real_pkt,
            'real_val': real_val,
            'italic': is_italic,
        })
    return baris


def tampilkan_menu_teguran():
    st.title('🚨 Menu Teguran OPD (Lampiran Surat)')
    st.write(
        'Unggah berkas **Data RUP** dan **Data Realisasi** di bilah samping kiri untuk membuat lampiran surat teguran secara otomatis. '
        'Indikator dengan RUP `0` disembunyikan otomatis, dan baris dengan realisasi kosong (`0`) otomatis berwarna merah.'
    )

    if 'data_teguran' not in st.session_state:
        st.session_state.data_teguran = None

    with st.sidebar:
        st.header('📂 Unggah Berkas Teguran')
        file_ren = st.file_uploader('1. Data Perencanaan (RUP)', type=['csv', 'xlsx', 'xls'], key='uploader_teguran_ren')
        file_real = st.file_uploader('2. Data Realisasi', type=['csv', 'xlsx', 'xls'], key='uploader_teguran_real')
        tombol_proses = st.button('🔄 Proses Data Teguran', use_container_width=True, type='primary', key='btn_proses_teguran')
        st.divider()

    if file_ren and file_real and tombol_proses:
        with st.spinner('Membaca dan menghitung indikator dari kedua berkas...'):
            try:
                def baca_berkas(file_obj):
                    if file_obj.name.lower().endswith('.csv'):
                        return pd.read_csv(file_obj)
                    return pd.read_excel(file_obj)

                df_ren = _rapikan_dataframe(baca_berkas(file_ren))
                df_real = _rapikan_dataframe(baca_berkas(file_real))
                df_ren = df_ren[df_ren['Kode RUP'].str.lower() != 'nan'].drop_duplicates(subset=['Kode RUP'])

                st.session_state.data_teguran = {'df_ren': df_ren, 'df_real': df_real}
                st.success('Berkas RUP dan Realisasi berhasil diproses!')
            except Exception as e:
                st.error(f'Gagal memproses berkas: {e}')

    if st.session_state.get('data_teguran') is None:
        st.info('💡 Silakan unggah **Data RUP** dan **Data Realisasi**, lalu klik **Proses Data Teguran**.')
        return

    df_ren_all = st.session_state.data_teguran['df_ren']
    df_real_all = st.session_state.data_teguran['df_real']

    list_opd = sorted([s for s in df_ren_all['Nama Satuan Kerja'].dropna().unique() if str(s).strip() != ''])
    if not list_opd:
        st.warning('Kolom **Nama Satuan Kerja / OPD** tidak ditemukan atau kosong di berkas RUP.')
        return

    col1, col2 = st.columns([2, 1])
    with col1:
        opd_terpilih = st.selectbox('Pilih Perangkat Daerah (OPD):', list_opd)
    with col2:
        tanggal_surat = st.text_input('Tanggal Surat', value=_tanggal_hari_ini_id())

    df_ren = df_ren_all[df_ren_all['Nama Satuan Kerja'] == opd_terpilih].copy()
    df_real = df_real_all[df_real_all['Nama Satuan Kerja'] == opd_terpilih].copy()
    baris_indikator = _hitung_semua_indikator(df_ren, df_real)

    nama_opd_bersih = _bersihkan_nama_opd(opd_terpilih)
    st.markdown(f'### 📋 Pratinjau Lampiran — **{nama_opd_bersih}**')

    if not baris_indikator:
        st.info('Semua indikator pada OPD ini memiliki RUP `0`, sehingga tidak ada baris yang ditampilkan.')
    else:
        df_preview = pd.DataFrame([
            {
                'Indikator': b['label'],
                'RUP Paket': b['rup_pkt'],
                'RUP Nilai (Rp.)': b['rup_val'],
                'Realisasi Paket': b['real_pkt'],
                'Realisasi Nilai (Rp.)': b['real_val'],
                'Persentase Nilai': (b['real_val'] / b['rup_val']) if b['rup_val'] > 0 else 0.0,
            }
            for b in baris_indikator
        ])

        def highlight_zero(row):
            if row['Realisasi Paket'] == 0 and row['Realisasi Nilai (Rp.)'] == 0:
                return ['color: red; font-weight: 600'] * len(row)
            return [''] * len(row)

        st.dataframe(
            df_preview.style.apply(highlight_zero, axis=1).format({
                'RUP Paket': '{:,.0f}',
                'RUP Nilai (Rp.)': '{:,.0f}',
                'Realisasi Paket': '{:,.0f}',
                'Realisasi Nilai (Rp.)': '{:,.0f}',
                'Persentase Nilai': '{:.2%}',
            }),
            use_container_width=True,
            hide_index=True,
        )

    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        excel_bytes = buat_excel_lampiran_surat(opd_terpilih, tanggal_surat, baris_indikator)
        st.download_button(
            label='📥 Unduh OPD Ini (Excel)',
            data=excel_bytes,
            file_name=f"Lampiran_Teguran_{nama_opd_bersih.replace(' ', '_').replace(',', '')}.xlsx",
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            type='primary',
            use_container_width=True,
        )
    with col_dl2:
        excel_all_bytes = buat_excel_semua_opd(df_ren_all, df_real_all, list_opd, tanggal_surat)
        st.download_button(
            label=f'📚 Unduh Semua {len(list_opd)} OPD (1 File Excel)',
            data=excel_all_bytes,
            file_name='Lampiran_Teguran_Semua_OPD.xlsx',
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            use_container_width=True,
        )
