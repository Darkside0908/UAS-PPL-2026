"""TC-11 - Pencarian kontak pada tabel dashboard (DataTables)."""

import pytest
from selenium.webdriver.common.by import By


@pytest.mark.tc11
def test_search_contact_filters_table(app, contact_factory):
    # Prasyarat: siapkan satu kontak dengan kata kunci unik
    target = contact_factory()

    # Langkah 1-3: buka dashboard lalu ketik kata kunci pada kolom Search
    app.open_dashboard()
    app.search(target["token"])

    # Langkah 4: hanya kontak yang cocok yang ditampilkan
    rows = app.rows()
    assert len(rows) == 1, f"Pencarian harus menyisakan 1 baris, ditemukan {len(rows)}"
    assert app.row_data(rows[0])["name"] == target["name"]

    # Langkah 5: kata kunci yang tidak ada harus menghasilkan tabel kosong
    app.search("KATAKUNCITIDAKADA12345")
    assert app.rows() == [], "Pencarian tanpa hasil seharusnya tidak menampilkan baris data"

    empty_row = app.driver.find_element(By.CSS_SELECTOR, "#employee tbody tr td")
    assert "No matching records found" in empty_row.text, (
        f"Pesan tabel kosong tidak sesuai: {empty_row.text!r}"
    )

    # Langkah 6: mengosongkan kata kunci mengembalikan seluruh data
    app.search("")
    assert len(app.rows()) > 0, "Menghapus kata kunci harus menampilkan kembali data kontak"
