import io
import pandas as pd
import streamlit as st


def buat_excel_lampiran_surat(nama_opd, nomor_surat, tanggal_surat, baris_indikator):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='xlsxwriter') as writer:
        wb = writer.book
        ws = wb.add_worksheet('Lampiran_Surat')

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
        fmt_meta_line = wb.add_format({**font_base, 'align': 'left', 'bottom': 6})

        # --- KOP KANAN ATAS ---
        ws.write('D1', 'Nomor   :', fmt_meta)
        ws.write('E1', nomor_surat, fmt_meta)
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
        ws.merge_range('A7:F7', nama_opd, fmt_opd)

        # --- ISI BARIS INDIKATOR ---
        row = 7
        for item in baris_indikator:
            rup_pkt = int(item.get('rup_pkt') or 0)
            rup_val = float(item.get('rup_val') or 0)
            real_pkt = int(item.get('real_pkt') or 0)
            real_val = float(item.get('real_val') or 0)
            persen = (real_val / rup_val) if rup_val > 0 else 0

            # Merah jika realisasi kosong atau 0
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

            # Baris pemisah kosong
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

    return out.getvalue()


def tampilkan_menu_teguran():
    st.title("🚨 Menu Teguran OPD (Lampiran Surat)")
    st.write("Buat dan unduh lampiran tabel evaluasi/teguran Perangkat Daerah dalam format Excel resmi. Baris dengan realisasi kosong (0) otomatis berwarna merah.")

    col1, col2, col3 = st.columns(3)
    with col1:
        nama_opd = st.text_input("Nama Perangkat Daerah", value="Dinas Koperasi, Usaha Kecil dan Menengah")
    with col2:
        nomor_surat = st.text_input("Nomor Surat", value="000.3.6/132/05/2026")
    with col3:
        tanggal_surat = st.text_input("Tanggal Surat", value="19 Oktober 2026")

    st.markdown("### 📝 Input / Edit Data Indikator")
    default_data = pd.DataFrame([
        {"Indikator": "Realisasi melalui Penyedia", "RUP Paket": 51, "RUP Nilai": 1071251589, "Realisasi Paket": 26, "Realisasi Nilai": 273507998},
        {"Indikator": "Realisasi Pengadaan Barang", "RUP Paket": 41, "RUP Nilai": 583982989, "Realisasi Paket": 16, "Realisasi Nilai": 25062601},
        {"Indikator": "Realisasi Jasa Lainnya", "RUP Paket": 10, "RUP Nilai": 487268600, "Realisasi Paket": 10, "Realisasi Nilai": 248445397},
        {"Indikator": "Realisasi Pengadaan Langsung", "RUP Paket": 1, "RUP Nilai": 27737100, "Realisasi Paket": 0, "Realisasi Nilai": 0},
        {"Indikator": "Realisasi Pengadaan Dikecualikan", "RUP Paket": 3, "RUP Nilai": 422573500, "Realisasi Paket": 0, "Realisasi Nilai": 0},
        {"Indikator": "Pencatatan Swakelola", "RUP Paket": 15, "RUP Nilai": 863819620, "Realisasi Paket": 0, "Realisasi Nilai": 0},
        {"Indikator": "E-Purchasing", "RUP Paket": 47, "RUP Nilai": 620940989, "Realisasi Paket": 26, "Realisasi Nilai": 273507998},
    ])

    df_edit = st.data_editor(
        default_data,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key="editor_teguran_opd"
    )

    baris_indikator = []
    for _, r in df_edit.iterrows():
        label = str(r.get("Indikator", "")).strip()
        if not label:
            continue
        baris_indikator.append({
            "label": label,
            "rup_pkt": int(r.get("RUP Paket") or 0),
            "rup_val": float(r.get("RUP Nilai") or 0),
            "real_pkt": int(r.get("Realisasi Paket") or 0),
            "real_val": float(r.get("Realisasi Nilai") or 0),
            "italic": ("e-purchasing" in label.lower())
        })

    if baris_indikator:
        excel_bytes = buat_excel_lampiran_surat(nama_opd, nomor_surat, tanggal_surat, baris_indikator)
        st.download_button(
            label="📥 Unduh Lampiran Teguran OPD (Excel)",
            data=excel_bytes,
            file_name=f"Lampiran_Teguran_{nama_opd.replace(' ', '_').replace(',', '')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary"
        )
