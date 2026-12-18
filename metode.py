from datetime import datetime
import io
import pandas as pd
import streamlit as st


BATAS_PENCATATAN = 50_000_000

DAFTAR_CARA = [
    "PENYEDIA",
    "SWAKELOLA",
]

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

DAFTAR_JENIS = [
    "BARANG",
    "JASA KONSULTANSI",
    "PEKERJAAN KONSTRUKSI",
    "TERINTEGRASI",
    "JASA LAINNYA",
]


def _tanggal_hari_ini_id():
    bulan_id = {
        1: 'Januari', 2: 'Februari', 3: 'Maret', 4: 'April',
        5: 'Mei', 6: 'Juni', 7: 'Juli', 8: 'Agustus',
        9: 'September', 10: 'Oktober', 11: 'November', 12: 'Desember',
    }
    sekarang = datetime.now()
    return f'{sekarang.day} {bulan_id[sekarang.month]} {sekarang.year}'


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
        elif (
            any(k in col_clean for k in [
                'nama satuan kerja', 'nama satker', 'nama perangkat daerah',
                'nama opd', 'nama skpd', 'satuan kerja', 'perangkat daerah',
                'unit kerja', 'skpd', 'opd'
            ])
            and not any(x in col_clean for x in ['kode', 'id ', 'no ', 'instansi', 'klpd', 'k/l/pd'])
        ):
            target = 'Nama Satuan Kerja'
        elif col_clean in ['metode pengadaan', 'metode', 'metode pemilihan']:
            target = 'Metode Pengadaan'
        elif col_clean in ['cara pengadaan', 'cara', 'kategori']:
            target = 'Cara Pengadaan'
        elif col_clean in ['jenis pengadaan', 'jenis']:
            target = 'Jenis Pengadaan'
        elif col_clean in ['sumber transaksi', 'sumber', 'platform']:
            target = 'Sumber Transaksi'
        elif col_clean in ['nama paket', 'paket', 'kegiatan', 'nama pekerjaan']:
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

    if 'Kode RUP' in df.columns:
        df['Kode RUP'] = df['Kode RUP'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    else:
        df['Kode RUP'] = ''

    for col in ['Nama Satuan Kerja', 'Nama Paket', 'Metode Pengadaan', 'Cara Pengadaan', 'Jenis Pengadaan', 'Sumber Transaksi']:
        if col in df.columns:
            df[col] = df[col].fillna('').astype(str).str.strip()
        else:
            df[col] = ''

    return df


def _normalisasi_cara(teks):
    t = str(teks).upper().strip()
    if 'PENYEDIA' in t:
        return 'PENYEDIA'
    if 'SWAKELOLA' in t:
        return 'SWAKELOLA'
    return 'LAINNYA'


def _normalisasi_metode(teks):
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


def _normalisasi_jenis(teks):
    t = str(teks).upper().strip()
    if 'BARANG' in t:
        return 'BARANG'
    if 'KONSULTANSI' in t:
        return 'JASA KONSULTANSI'
    if 'KONSTRUKSI' in t:
        return 'PEKERJAAN KONSTRUKSI'
    if 'TERINTEGRASI' in t:
        return 'TERINTEGRASI'
    if 'LAINNYA' in t:
        return 'JASA LAINNYA'
    return 'LAINNYA'


def _pisah_nt_dan_pencatatan(df_sub):
    """Pisahkan paket menjadi (Non Tender / Transaksional, Pencatatan / Manual).
    Aturan: < Rp 50.000.000 atau mengandung 'pencatatan'/'manual' -> Pencatatan Non Tender.
    """
    if df_sub is None or len(df_sub) == 0:
        kosong = pd.DataFrame(columns=df_sub.columns) if df_sub is not None else pd.DataFrame()
        return kosong, kosong

    is_sumber_cat = df_sub['Sumber Transaksi'].str.contains('pencatatan|manual', na=False, case=False)
    is_dibawah_50jt = df_sub['Total Nilai (Rp)'] < BATAS_PENCATATAN
    is_pencatatan = is_sumber_cat | is_dibawah_50jt

    return df_sub[~is_pencatatan].copy(), df_sub[is_pencatatan].copy()


def _hitung_tabel_s1(df_src, kolom_std, daftar_kategori, nama_kolom_label):
    total_pagu = float(df_src['Total Nilai (Rp)'].sum())
    baris = []
    for idx, kat in enumerate(daftar_kategori, start=1):
        sub = df_src[df_src[kolom_std] == kat]
        pagu = float(sub['Total Nilai (Rp)'].sum())
        persen = (pagu / total_pagu) if total_pagu > 0 else 0.0
        jml_paket = (
            int(sub['Kode RUP'].nunique())
            if sub['Kode RUP'].str.strip().ne('').any()
            else int(len(sub))
        )
        baris.append({
            'NO': idx,
            nama_kolom_label: kat,
            'NILAI PAGU': pagu,
            'PROSENTASE': persen,
            'JUMLAH PAKET': jml_paket,
        })
    return pd.DataFrame(baris)


def _agregat_pasangan(df_ren_sub, df_real_sub):
    ren_pagu = float(df_ren_sub['Total Nilai (Rp)'].sum()) if len(df_ren_sub) > 0 else 0.0
    ren_pkt = int(df_ren_sub['Kode RUP'].nunique()) if len(df_ren_sub) > 0 else 0

    if df_real_sub is None or len(df_real_sub) == 0:
        real_pagu, real_pkt = 0.0, 0
    else:
        real_pagu = float(df_real_sub['Total Nilai (Rp)'].sum())
        real_pkt = int(df_real_sub['Kode RUP'].nunique())

    persen = (real_pagu / ren_pagu) if ren_pagu > 0 else 0.0
    return ren_pagu, ren_pkt, real_pagu, real_pkt, persen


def _hitung_realisasi_sumber(df_ren, df_real):
    def _filter_real(ren_sub, keyword_sumber=None):
        if df_real is None or len(df_real) == 0 or len(ren_sub) == 0:
            return pd.DataFrame(columns=df_real.columns) if df_real is not None else pd.DataFrame()
        m = df_real[df_real['Kode RUP'].isin(ren_sub['Kode RUP'])]
        if keyword_sumber:
            m = m[m['Sumber Transaksi'].str.contains(keyword_sumber, na=False, case=False)]
        return m

    ren_ep = df_ren[df_ren['Metode Standar'] == 'E-PURCHASING']
    ren_pl = df_ren[df_ren['Metode Standar'] == 'PENGADAAN LANGSUNG']
    ren_pnl = df_ren[df_ren['Metode Standar'] == 'PENUNJUKAN LANGSUNG']
    ren_dik = df_ren[df_ren['Metode Standar'] == 'DIKECUALIKAN']
    ren_swak = df_ren[df_ren['Cara Standar'] == 'SWAKELOLA']
    ren_tender = df_ren[df_ren['Metode Standar'] == 'TENDER']
    ren_seleksi = df_ren[df_ren['Metode Standar'] == 'SELEKSI']
    ren_tc = df_ren[df_ren['Metode Standar'] == 'TENDER CEPAT']

    ren_pl_nt, ren_pl_cat = _pisah_nt_dan_pencatatan(ren_pl)
    ren_pnl_nt, ren_pnl_cat = _pisah_nt_dan_pencatatan(ren_pnl)

    r_katalog = _filter_real(ren_ep, 'katalog|e-katalog|ekatalog')
    r_toko = _filter_real(ren_ep, 'toko daring|belapengadaan')
    if len(r_katalog) == 0 and len(r_toko) == 0 and df_real is not None and len(df_real) > 0:
        r_katalog = _filter_real(ren_ep)

    r_pl_nt, r_pl_cat = _pisah_nt_dan_pencatatan(_filter_real(ren_pl))
    r_pnl_nt, r_pnl_cat = _pisah_nt_dan_pencatatan(_filter_real(ren_pnl))

    r_dik = _filter_real(ren_dik)
    r_swak = _filter_real(ren_swak)
    r_tender = _filter_real(ren_tender)
    r_seleksi = _filter_real(ren_seleksi)
    r_tc = _filter_real(ren_tc)

    def _gabung(dfs):
        valid = [d for d in dfs if d is not None and len(d) > 0]
        return pd.concat(valid, ignore_index=True) if valid else pd.DataFrame(columns=df_ren.columns)

    rows = [
        ('1', 'E-PURCHASING', *_agregat_pasangan(ren_ep, _filter_real(ren_ep))),
        ('', '  - KATALOG ELEKTRONIK', *_agregat_pasangan(ren_ep, r_katalog)),
        ('', '  - TOKO DARING', *_agregat_pasangan(pd.DataFrame(columns=df_ren.columns), r_toko)),
        ('2', 'NON TENDER', *_agregat_pasangan(_gabung([ren_pl_nt, ren_pnl_nt]), _gabung([r_pl_nt, r_pnl_nt]))),
        ('', '  - PENGADAAN LANGSUNG', *_agregat_pasangan(ren_pl_nt, r_pl_nt)),
        ('', '  - PENUNJUKAN LANGSUNG', *_agregat_pasangan(ren_pnl_nt, r_pnl_nt)),
        ('3', 'PENCATATAN NON TENDER', *_agregat_pasangan(_gabung([ren_pl_cat, ren_pnl_cat, ren_dik]), _gabung([r_pl_cat, r_pnl_cat, r_dik]))),
        ('', '  - PENGADAAN LANGSUNG', *_agregat_pasangan(ren_pl_cat, r_pl_cat)),
        ('', '  - PENUNJUKAN LANGSUNG', *_agregat_pasangan(ren_pnl_cat, r_pnl_cat)),
        ('', '  - DIKECUALIKAN', *_agregat_pasangan(ren_dik, r_dik)),
        ('4', 'PENCATATAN SWAKELOLA', *_agregat_pasangan(ren_swak, r_swak)),
        ('5', 'TENDER', *_agregat_pasangan(ren_tender, r_tender)),
        ('6', 'SELEKSI', *_agregat_pasangan(ren_seleksi, r_seleksi)),
        ('7', 'TENDER CEPAT', *_agregat_pasangan(ren_tc, r_tc)),
    ]

    return pd.DataFrame(rows, columns=[
        'NO', 'SUMBER TRANSAKSI', 'PAGU PERENCANAAN', 'JUMLAH PAKET RUP',
        'REALISASI', 'JUMLAH PAKET REALISASI', 'PROSENTASE'
    ])


def _hitung_realisasi_metode(df_ren, df_real):
    def _filter_real(ren_sub):
        if df_real is None or len(df_real) == 0 or len(ren_sub) == 0:
            return pd.DataFrame(columns=df_real.columns) if df_real is not None else pd.DataFrame()
        return df_real[df_real['Kode RUP'].isin(ren_sub['Kode RUP'])]

    ren_pl = df_ren[df_ren['Metode Standar'] == 'PENGADAAN LANGSUNG']
    ren_pnl = df_ren[df_ren['Metode Standar'] == 'PENUNJUKAN LANGSUNG']

    ren_pl_trx, ren_pl_man = _pisah_nt_dan_pencatatan(ren_pl)
    ren_pnl_trx, ren_pnl_man = _pisah_nt_dan_pencatatan(ren_pnl)

    r_pl_trx, r_pl_man = _pisah_nt_dan_pencatatan(_filter_real(ren_pl))
    r_pnl_trx, r_pnl_man = _pisah_nt_dan_pencatatan(_filter_real(ren_pnl))

    daftar = [
        ('1', 'TENDER', df_ren[df_ren['Metode Standar'] == 'TENDER'], None),
        ('2', 'E-PURCHASING', df_ren[df_ren['Metode Standar'] == 'E-PURCHASING'], None),
        ('3', 'PENGADAAN LANGSUNG TRANSAKSIONAL', ren_pl_trx, r_pl_trx),
        ('', 'PENGADAAN LANGSUNG MANUAL', ren_pl_man, r_pl_man),
        ('4', 'PENUNJUKAN LANGSUNG TRANSAKSIONAL', ren_pnl_trx, r_pnl_trx),
        ('', 'PENUNJUKAN LANGSUNG MANUAL', ren_pnl_man, r_pnl_man),
        ('5', 'DIKECUALIKAN', df_ren[df_ren['Metode Standar'] == 'DIKECUALIKAN'], None),
        ('6', 'SELEKSI', df_ren[df_ren['Metode Standar'] == 'SELEKSI'], None),
        ('7', 'TENDER CEPAT', df_ren[df_ren['Metode Standar'] == 'TENDER CEPAT'], None),
        ('8', 'SAYEMBARA', df_ren[df_ren['Metode Standar'] == 'SAYEMBARA'], None),
        ('9', 'KONTES', df_ren[df_ren['Metode Standar'] == 'KONTES'], None),
        ('10', 'DARURAT', df_ren[df_ren['Metode Standar'] == 'DARURAT'], None),
        ('11', 'SWAKELOLA', df_ren[df_ren['Cara Standar'] == 'SWAKELOLA'], None),
    ]

    rows = []
    for no, lbl, ren_sub, real_override in daftar:
        r_sub = real_override if real_override is not None else _filter_real(ren_sub)
        rows.append((no, lbl, *_agregat_pasangan(ren_sub, r_sub)))

    return pd.DataFrame(rows, columns=[
        'NO', 'METODE PENGADAAN', 'PAGU PERENCANAAN', 'JUMLAH PAKET RUP',
        'REALISASI', 'JUMLAH PAKET REALISASI', 'PROSENTASE'
    ])


def _buat_detail_paket(df_ren, df_real):
    """Gabungkan data RUP per paket dengan total realisasinya berdasarkan Kode RUP."""
    df_out = df_ren.copy()

    def _label_sumber_transaksi(row):
        m = row['Metode Standar']
        c = row['Cara Standar']
        if c == 'SWAKELOLA':
            return 'PENCATATAN SWAKELOLA'
        if m == 'E-PURCHASING':
            return 'E-PURCHASING'
        if m in ['PENGADAAN LANGSUNG', 'PENUNJUKAN LANGSUNG']:
            is_cat = (
                'pencatatan' in str(row['Sumber Transaksi']).lower()
                or 'manual' in str(row['Sumber Transaksi']).lower()
                or row['Total Nilai (Rp)'] < BATAS_PENCATATAN
            )
            return 'PENCATATAN NON TENDER' if is_cat else 'NON TENDER'
        if m == 'DIKECUALIKAN':
            return 'PENCATATAN NON TENDER'
        if m in ['TENDER', 'SELEKSI', 'TENDER CEPAT']:
            return m
        return 'LAINNYA'

    df_out['SUMBER TRANSAKSI REKAP'] = df_out.apply(_label_sumber_transaksi, axis=1)

    if df_real is not None and len(df_real) > 0:
        real_grp = (
            df_real.groupby('Kode RUP', as_index=False)['Total Nilai (Rp)']
            .sum()
            .rename(columns={'Total Nilai (Rp)': 'NILAI REALISASI'})
        )
        df_out = df_out.merge(real_grp, on='Kode RUP', how='left')
        df_out['NILAI REALISASI'] = df_out['NILAI REALISASI'].fillna(0.0)
    else:
        df_out['NILAI REALISASI'] = 0.0

    df_out['STATUS'] = df_out['NILAI REALISASI'].apply(
        lambda x: 'Sudah Realisasi' if x > 0 else 'Belum Realisasi'
    )

    kolom_pilih = [
        'Kode RUP', 'Nama Paket', 'Cara Standar', 'SUMBER TRANSAKSI REKAP',
        'Metode Standar', 'Jenis Standar', 'Total Nilai (Rp)',
        'NILAI REALISASI', 'STATUS'
    ]
    return df_out[kolom_pilih].rename(columns={
        'Kode RUP': 'KODE RUP',
        'Nama Paket': 'NAMA PAKET',
        'Cara Standar': 'CARA PENGADAAN',
        'SUMBER TRANSAKSI REKAP': 'SUMBER TRANSAKSI',
        'Metode Standar': 'METODE PENGADAAN',
        'Jenis Standar': 'JENIS PENGADAAN',
        'Total Nilai (Rp)': 'PAGU RUP (Rp)',
        'NILAI REALISASI': 'REALISASI (Rp)',
    })


def _tulis_blok_s1(ws, row_start, judul_blok, df_tabel, nama_kolom_label, formats):
    ws.write(row_start, 0, judul_blok, formats['judul_blok'])
    row_hdr = row_start + 1

    headers = ['NO', nama_kolom_label, 'NILAI PAGU', 'PROSENTASE', 'JUMLAH PAKET']
    for col_idx, h in enumerate(headers):
        ws.write(row_hdr, col_idx, h, formats['header'])
    ws.set_row(row_hdr, 28)

    row_idx = row_hdr + 1
    for _, r in df_tabel.iterrows():
        ws.write(row_idx, 0, int(r['NO']), formats['no'])
        ws.write(row_idx, 1, r[nama_kolom_label], formats['text'])
        ws.write(row_idx, 2, float(r['NILAI PAGU']), formats['num'])
        ws.write(row_idx, 3, float(r['PROSENTASE']), formats['pct'])
        ws.write(row_idx, 4, int(r['JUMLAH PAKET']), formats['num'])
        if len(str(r[nama_kolom_label])) > 26:
            ws.set_row(row_idx, 30)
        row_idx += 1

    ws.merge_range(row_idx, 0, row_idx, 1, 'TOTAL', formats['total_lbl'])
    ws.write(row_idx, 2, float(df_tabel['NILAI PAGU'].sum()), formats['total_num'])
    ws.write(row_idx, 3, float(df_tabel['PROSENTASE'].sum()), formats['total_pct'])
    ws.write(row_idx, 4, int(df_tabel['JUMLAH PAKET'].sum()), formats['total_num'])
    return row_idx + 2


def _tulis_blok_s2(ws, row_start, judul_blok, df_tabel, nama_kolom_label, formats, sum_hanya_bernomor=False):
    ws.write(row_start, 0, judul_blok, formats['judul_blok'])
    row_hdr = row_start + 1

    headers = ['NO', nama_kolom_label, 'PAGU PERENCANAAN', 'JUMLAH PAKET', 'REALISASI', 'JUMLAH PAKET', 'PROSENTASE']
    for col_idx, h in enumerate(headers):
        ws.write(row_hdr, col_idx, h, formats['header'])
    ws.set_row(row_hdr, 30)

    row_idx = row_hdr + 1
    tot_pagu, tot_pkt_ren, tot_real, tot_pkt_real = 0.0, 0, 0.0, 0
    for _, r in df_tabel.iterrows():
        is_utama = str(r['NO']).strip() != ''
        fmt_txt = formats['text_bold'] if is_utama and sum_hanya_bernomor else formats['text']
        ws.write(row_idx, 0, r['NO'], formats['no'])
        ws.write(row_idx, 1, r[nama_kolom_label], fmt_txt)
        ws.write(row_idx, 2, float(r['PAGU PERENCANAAN']), formats['num'])
        ws.write(row_idx, 3, int(r['JUMLAH PAKET RUP']), formats['num'])
        ws.write(row_idx, 4, float(r['REALISASI']), formats['num'])
        ws.write(row_idx, 5, int(r['JUMLAH PAKET REALISASI']), formats['num'])
        ws.write(row_idx, 6, float(r['PROSENTASE']), formats['pct'])
        if not sum_hanya_bernomor or is_utama:
            tot_pagu += float(r['PAGU PERENCANAAN'])
            tot_pkt_ren += int(r['JUMLAH PAKET RUP'])
            tot_real += float(r['REALISASI'])
            tot_pkt_real += int(r['JUMLAH PAKET REALISASI'])
        row_idx += 1

    tot_pct = (tot_real / tot_pagu) if tot_pagu > 0 else 0.0
    ws.merge_range(row_idx, 0, row_idx, 1, 'TOTAL', formats['total_lbl'])
    ws.write(row_idx, 2, tot_pagu, formats['total_num'])
    ws.write(row_idx, 3, tot_pkt_ren, formats['total_num'])
    ws.write(row_idx, 4, tot_real, formats['total_num'])
    ws.write(row_idx, 5, tot_pkt_real, formats['total_num'])
    ws.write(row_idx, 6, tot_pct, formats['total_pct'])
    return row_idx + 2


def _buat_excel_lengkap(
    df_cara, df_metode, df_jenis,
    df_real_sumber, df_real_metode,
    opd_terpilih, tahun_rup, total_belanja, tanggal_pantau
):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        wb = writer.book
        font_base = {'font_name': 'Calibri', 'font_size': 10}
        formats = {
            'judul_utama': wb.add_format({**font_base, 'bold': True, 'font_size': 14, 'align': 'center'}),
            'subjudul': wb.add_format({**font_base, 'bold': True, 'font_size': 11, 'align': 'left'}),
            'meta_lbl': wb.add_format({**font_base, 'bold': True, 'align': 'left'}),
            'meta_val': wb.add_format({**font_base, 'bold': True, 'align': 'left'}),
            'meta_num': wb.add_format({**font_base, 'bold': True, 'num_format': '#,##0', 'align': 'left'}),
            'judul_blok': wb.add_format({**font_base, 'bold': True, 'font_size': 11, 'align': 'left'}),
            'header': wb.add_format({
                **font_base, 'bold': True, 'align': 'center', 'valign': 'vcenter',
                'text_wrap': True, 'border': 1, 'bg_color': '#F2F2F2'
            }),
            'no': wb.add_format({**font_base, 'align': 'center', 'valign': 'vcenter', 'border': 1}),
            'text': wb.add_format({**font_base, 'align': 'left', 'valign': 'vcenter', 'text_wrap': True, 'border': 1}),
            'text_bold': wb.add_format({**font_base, 'bold': True, 'align': 'left', 'valign': 'vcenter', 'text_wrap': True, 'border': 1}),
            'num': wb.add_format({**font_base, 'num_format': '#,##0', 'align': 'right', 'valign': 'vcenter', 'border': 1}),
            'pct': wb.add_format({**font_base, 'num_format': '0.00%', 'align': 'right', 'valign': 'vcenter', 'border': 1}),
            'total_lbl': wb.add_format({**font_base, 'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#E8EEF5'}),
            'total_num': wb.add_format({**font_base, 'bold': True, 'num_format': '#,##0', 'align': 'right', 'valign': 'vcenter', 'border': 1, 'bg_color': '#E8EEF5'}),
            'total_pct': wb.add_format({**font_base, 'bold': True, 'num_format': '0.00%', 'align': 'right', 'valign': 'vcenter', 'border': 1, 'bg_color': '#E8EEF5'}),
        }

        # --- SHEET 1: RUP ---
        ws1 = wb.add_worksheet('RUP_PIC')
        ws1.merge_range('A1:E1', 'KERTAS KERJA PERSON IN CHARGE (PIC)', formats['judul_utama'])
        ws1.set_row(0, 22)
        ws1.merge_range('A2:E2', f'RENCANA UMUM PENGADAAN (RUP) TAHUN {tahun_rup}', formats['subjudul'])
        ws1.merge_range('A4:B4', 'NAMA PERANGKAT DAERAH', formats['meta_lbl'])
        ws1.merge_range('C4:E4', opd_terpilih.upper(), formats['meta_val'])
        ws1.merge_range('A5:B5', 'NILAI BELANJA PENGADAAN', formats['meta_lbl'])
        ws1.merge_range('C5:E5', float(total_belanja), formats['meta_num'])

        r1 = 6
        r1 = _tulis_blok_s1(ws1, r1, 'RUP BERDASAR CARA PENGADAAN', df_cara, 'CARA PENGADAAN', formats)
        r1 = _tulis_blok_s1(ws1, r1, 'RUP BERDASARKAN METODE PEMILIHAN', df_metode, 'METODE PENGADAAN', formats)
        _tulis_blok_s1(ws1, r1, 'RUP BERDASARKAN JENIS PENGADAAN', df_jenis, 'JENIS PENGADAAN', formats)
        ws1.set_column(0, 0, 6)
        ws1.set_column(1, 1, 36)
        ws1.set_column(2, 2, 20)
        ws1.set_column(3, 3, 14)
        ws1.set_column(4, 4, 15)

        # --- SHEET 2: REALISASI ---
        ws2 = wb.add_worksheet('Realisasi_PIC')
        ws2.merge_range('A1:G1', 'KERTAS KERJA PERSON IN CHARGE (PIC)', formats['judul_utama'])
        ws2.set_row(0, 22)
        ws2.merge_range('A2:G2', 'REALISASI PENGADAAN BARANG DAN JASA', formats['subjudul'])
        ws2.merge_range('A3:B3', 'TANGGAL PEMANTAUAN', formats['meta_lbl'])
        ws2.merge_range('C3:G3', tanggal_pantau, formats['meta_val'])
        ws2.merge_range('A4:B4', 'NAMA PERANGKAT DAERAH :', formats['meta_lbl'])
        ws2.merge_range('C4:G4', opd_terpilih.upper(), formats['meta_val'])

        r2 = 5
        r2 = _tulis_blok_s2(ws2, r2, 'REALISASI BERDASAR SUMBER TRANSAKSI', df_real_sumber, 'SUMBER TRANSAKSI', formats, sum_hanya_bernomor=True)
        _tulis_blok_s2(ws2, r2, 'REALISASI BERDASARKAN METODE PEMILIHAN', df_real_metode, 'METODE PENGADAAN', formats, sum_hanya_bernomor=False)
        ws2.set_column(0, 0, 6)
        ws2.set_column(1, 1, 36)
        ws2.set_column(2, 2, 18)
        ws2.set_column(3, 3, 12)
        ws2.set_column(4, 4, 18)
        ws2.set_column(5, 5, 12)
        ws2.set_column(6, 6, 13)

    return out.getvalue()


def _buat_excel_paket_pisah(df_sudah, df_belum):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        df_sudah.to_excel(writer, sheet_name='Sudah_Realisasi', index=False)
        df_belum.to_excel(writer, sheet_name='Belum_Realisasi', index=False)
        for nm in ['Sudah_Realisasi', 'Belum_Realisasi']:
            ws = writer.sheets[nm]
            ws.set_column(0, 0, 15)
            ws.set_column(1, 1, 45)
            ws.set_column(2, 5, 22)
            ws.set_column(6, 7, 18)
            ws.set_column(8, 8, 18)
    return out.getvalue()


def tampilkan_menu_metode():
    st.title("📊 Kertas Kerja PIC (RUP, Realisasi & Detail Paket)")
    st.write(
        "Unggah berkas **Data Perencanaan (RUP)** dan **Data Realisasi** untuk menghasilkan "
        "**Kertas Kerja Person In Charge (PIC)**. "
        "Paket Pengadaan Langsung / Penunjukan Langsung **< Rp 50.000.000** otomatis masuk ke **Pencatatan Non Tender / Manual**."
    )

    with st.sidebar:
        st.header("📂 Unggah Berkas Kertas Kerja")
        file_rup = st.file_uploader("1. Data Perencanaan (RUP)", type=['csv', 'xlsx', 'xls'], key="uploader_metode_rup")
        file_real = st.file_uploader("2. Data Realisasi (Opsional)", type=['csv', 'xlsx', 'xls'], key="uploader_metode_real")
        tahun_rup = st.text_input("Tahun RUP", value="2026", key="input_tahun_rup")
        tanggal_pantau = st.text_input("Tanggal Pemantauan", value=_tanggal_hari_ini_id(), key="input_tgl_pantau")
        st.divider()

    if not file_rup:
        st.info("💡 Silakan unggah minimal berkas **Data RUP** (.csv / .xlsx / .xls) di bilah samping kiri.")
        return

    try:
        def baca(f):
            return pd.read_csv(f) if f.name.lower().endswith('.csv') else pd.read_excel(f)

        df_rup = _rapikan_dataframe(baca(file_rup))
        df_real = _rapikan_dataframe(baca(file_real)) if file_real else None
    except Exception as e:
        st.error(f"Gagal membaca berkas: {e}")
        return

    # Jika kolom Nama Satuan Kerja kosong/belum terdeteksi, beri pilihan kolom manual
    list_opd_unik = sorted(
        [s for s in df_rup['Nama Satuan Kerja'].dropna().unique() if str(s).strip() != '']
    )
    if len(list_opd_unik) == 0:
        st.warning("⚠️ Kolom Nama OPD/Satker belum terdeteksi otomatis dari file RUP.")
        kolom_kandidat = [c for c in df_rup.columns if c not in ['Total Nilai (Rp)', 'Kode RUP', 'Nama Satuan Kerja']]
        if kolom_kandidat:
            kolom_opd_manual = st.selectbox(
                "Pilih kolom yang berisi **Nama Perangkat Daerah / OPD**:",
                options=kolom_kandidat,
                key="pilih_kolom_opd_manual",
            )
            df_rup['Nama Satuan Kerja'] = df_rup[kolom_opd_manual].fillna('').astype(str).str.strip()
            if df_real is not None and kolom_opd_manual in df_real.columns:
                df_real['Nama Satuan Kerja'] = df_real[kolom_opd_manual].fillna('').astype(str).str.strip()
            list_opd_unik = sorted(
                [s for s in df_rup['Nama Satuan Kerja'].dropna().unique() if str(s).strip() != '']
            )

    list_opd = ["Semua Satuan Kerja"] + list_opd_unik

    col_opd, col_tgl = st.columns([2, 1])
    with col_opd:
        opd_terpilih = st.selectbox(
            "🏢 Pilih Perangkat Daerah (OPD):",
            options=list_opd,
            index=0,
            key="filter_metode_opd",
        )
    with col_tgl:
        st.caption(f"Tahun RUP: **{tahun_rup}** | Pemantauan: **{tanggal_pantau}**")

    if opd_terpilih != "Semua Satuan Kerja":
        kunci_opd = opd_terpilih.strip().upper()
        df_rup_v = df_rup[df_rup['Nama Satuan Kerja'].str.strip().str.upper() == kunci_opd].copy()
        df_real_v = (
            df_real[df_real['Nama Satuan Kerja'].str.strip().str.upper() == kunci_opd].copy()
            if df_real is not None else None
        )
    else:
        df_rup_v = df_rup.copy()
        df_real_v = df_real.copy() if df_real is not None else None

    df_rup_v['Cara Standar'] = df_rup_v['Cara Pengadaan'].apply(_normalisasi_cara)
    df_rup_v['Metode Standar'] = df_rup_v['Metode Pengadaan'].apply(_normalisasi_metode)
    df_rup_v['Jenis Standar'] = df_rup_v['Jenis Pengadaan'].apply(_normalisasi_jenis)

    total_belanja = float(df_rup_v['Total Nilai (Rp)'].sum())

    # Hitung Sheet 1
    df_cara = _hitung_tabel_s1(df_rup_v, 'Cara Standar', DAFTAR_CARA, 'CARA PENGADAAN')
    df_peny = df_rup_v[df_rup_v['Cara Standar'] == 'PENYEDIA'].copy()
    if len(df_peny) == 0:
        df_peny = df_rup_v.copy()
    df_metode = _hitung_tabel_s1(df_peny, 'Metode Standar', DAFTAR_METODE, 'METODE PENGADAAN')
    df_jenis = _hitung_tabel_s1(df_peny, 'Jenis Standar', DAFTAR_JENIS, 'JENIS PENGADAAN')

    # Hitung Sheet 2
    df_real_sumber = _hitung_realisasi_sumber(df_rup_v, df_real_v)
    df_real_metode = _hitung_realisasi_metode(df_rup_v, df_real_v)

    # Hitung Sheet 3 (Detail Paket - tampil di layar saja)
    df_detail_paket = _buat_detail_paket(df_rup_v, df_real_v)

    tab1, tab2, tab3 = st.tabs([
        "📄 Sheet 1: RUP PIC",
        "📈 Sheet 2: Realisasi PIC",
        "📦 Sheet 3: Detail Paket"
    ])

    with tab1:
        st.markdown("### KERTAS KERJA PERSON IN CHARGE (PIC)")
        st.caption(f"RENCANA UMUM PENGADAAN (RUP) TAHUN {tahun_rup}")
        c1, c2 = st.columns([2, 1])
        c1.metric("Nama Perangkat Daerah", opd_terpilih.upper())
        c2.metric("Nilai Belanja Pengadaan", f"Rp {total_belanja:,.0f}")

        st.subheader("1️⃣ RUP Berdasar Cara Pengadaan")
        st.dataframe(df_cara.style.format({'NILAI PAGU': '{:,.0f}', 'PROSENTASE': '{:.2%}', 'JUMLAH PAKET': '{:,.0f}'}), use_container_width=True, hide_index=True)

        st.subheader("2️⃣ RUP Berdasarkan Metode Pemilihan")
        st.dataframe(df_metode.style.format({'NILAI PAGU': '{:,.0f}', 'PROSENTASE': '{:.2%}', 'JUMLAH PAKET': '{:,.0f}'}), use_container_width=True, hide_index=True)

        st.subheader("3️⃣ RUP Berdasarkan Jenis Pengadaan")
        st.dataframe(df_jenis.style.format({'NILAI PAGU': '{:,.0f}', 'PROSENTASE': '{:.2%}', 'JUMLAH PAKET': '{:,.0f}'}), use_container_width=True, hide_index=True)

    with tab2:
        st.markdown("### KERTAS KERJA PERSON IN CHARGE (PIC)")
        st.caption(f"REALISASI PENGADAAN BARANG DAN JASA — Pemantauan: {tanggal_pantau}")
        if df_real is None:
            st.warning("Unggah **2. Data Realisasi** di bilah samping kiri untuk mengisi angka Realisasi pada sheet ini.")

        st.subheader("1️⃣ Realisasi Berdasar Sumber Transaksi")
        st.dataframe(
            df_real_sumber.style.format({
                'PAGU PERENCANAAN': '{:,.0f}', 'JUMLAH PAKET RUP': '{:,.0f}',
                'REALISASI': '{:,.0f}', 'JUMLAH PAKET REALISASI': '{:,.0f}', 'PROSENTASE': '{:.2%}'
            }),
            use_container_width=True, hide_index=True, height=490
        )

        st.subheader("2️⃣ Realisasi Berdasarkan Metode Pemilihan")
        st.dataframe(
            df_real_metode.style.format({
                'PAGU PERENCANAAN': '{:,.0f}', 'JUMLAH PAKET RUP': '{:,.0f}',
                'REALISASI': '{:,.0f}', 'JUMLAH PAKET REALISASI': '{:,.0f}', 'PROSENTASE': '{:.2%}'
            }),
            use_container_width=True, hide_index=True, height=460
        )

    with tab3:
        st.markdown("### 📦 Daftar Paket: Sudah Realisasi vs Belum Realisasi")

        mode_filter = st.radio(
            "Filter berdasarkan:",
            options=["Metode Pengadaan", "Sumber Transaksi"],
            horizontal=True,
            key="mode_filter_detail_paket"
        )

        df_pkt_view = df_detail_paket.copy()
        if mode_filter == "Sumber Transaksi":
            opsi = ["Semua Sumber Transaksi"] + sorted(
                [x for x in df_detail_paket['SUMBER TRANSAKSI'].unique() if str(x).strip() != '']
            )
            pilihan_utama = st.selectbox("Pilih Sumber Transaksi:", opsi, key="pilih_sumber_trx")
            if pilihan_utama != "Semua Sumber Transaksi":
                df_pkt_view = df_pkt_view[df_pkt_view['SUMBER TRANSAKSI'] == pilihan_utama]
        else:
            opsi = ["Semua Metode Pengadaan"] + sorted(
                [x for x in df_detail_paket['METODE PENGADAAN'].unique() if str(x).strip() != '']
            )
            default_idx = opsi.index("PENGADAAN LANGSUNG") if "PENGADAAN LANGSUNG" in opsi else 0
            pilihan_utama = st.selectbox("Pilih Metode Pengadaan:", opsi, index=default_idx, key="pilih_metode_pgd")
            if pilihan_utama != "Semua Metode Pengadaan":
                df_pkt_view = df_pkt_view[df_pkt_view['METODE PENGADAAN'] == pilihan_utama]

        df_sudah = df_pkt_view[df_pkt_view['STATUS'] == 'Sudah Realisasi'].copy()
        df_belum = df_pkt_view[df_pkt_view['STATUS'] == 'Belum Realisasi'].copy()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Paket", f"{len(df_pkt_view):,}")
        m2.metric("✅ Sudah Realisasi", f"{len(df_sudah):,} Paket")
        m3.metric("⏳ Belum Realisasi", f"{len(df_belum):,} Paket")
        m4.metric("Total Realisasi", f"Rp {df_sudah['REALISASI (Rp)'].sum():,.0f}")

        st.divider()
        st.subheader(f"✅ Paket Sudah Realisasi ({len(df_sudah)} Paket)")
        if len(df_sudah) > 0:
            st.dataframe(
                df_sudah.style.format({'PAGU RUP (Rp)': '{:,.0f}', 'REALISASI (Rp)': '{:,.0f}'}),
                use_container_width=True, hide_index=True
            )
        else:
            st.info(f"Belum ada paket **{pilihan_utama}** yang terealisasi.")

        st.subheader(f"⏳ Paket Belum Realisasi ({len(df_belum)} Paket)")
        if len(df_belum) > 0:
            st.dataframe(
                df_belum.style.format({'PAGU RUP (Rp)': '{:,.0f}', 'REALISASI (Rp)': '{:,.0f}'}),
                use_container_width=True, hide_index=True
            )
        else:
            st.success(f"Semua paket **{pilihan_utama}** sudah terealisasi.")

        excel_pkt_bytes = _buat_excel_paket_pisah(df_sudah, df_belum)
        nama_file_filter = pilihan_utama.replace(' ', '_')
        st.download_button(
            label=f"📥 Unduh Paket {pilihan_utama} (Excel - 2 Sheet: Sudah & Belum)",
            data=excel_pkt_bytes,
            file_name=f"Detail_Paket_{nama_file_filter}_{opd_terpilih.replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    st.divider()
    excel_bytes = _buat_excel_lengkap(
        df_cara, df_metode, df_jenis,
        df_real_sumber, df_real_metode,
        opd_terpilih, tahun_rup, total_belanja, tanggal_pantau
    )
    st.download_button(
        label="📥 Unduh Kertas Kerja PIC Lengkap (Excel - 2 Sheet)",
        data=excel_bytes,
        file_name=f"Kertas_Kerja_PIC_{opd_terpilih.replace(' ', '_')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )
