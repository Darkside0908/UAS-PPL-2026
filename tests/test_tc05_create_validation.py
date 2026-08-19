"""TC-05 - Form tambah kontak menolak submit ketika field wajib dikosongkan."""

import pytest
from selenium.webdriver.common.by import By

from conftest import unique_contact


@pytest.mark.tc05
def test_add_contact_rejects_empty_required_field(app):
    data = unique_contact()

    # Langkah 1-5: isi semua field KECUALI Name, lalu klik Save.
    # expect_redirect=False karena form justru TIDAK boleh terkirim.
    app.add_contact("", data["email"], data["phone"], data["title"],
                    expect_redirect=False)

    # Langkah 6: form tidak boleh terkirim - tetap berada di halaman create.php
    assert "create.php" in app.driver.current_url, (
        "Form dengan field wajib kosong seharusnya tidak dikirim ke server"
    )

    # Langkah 7: validasi HTML5 menandai field name sebagai invalid
    name_field = app.driver.find_element(By.ID, "name")
    is_valid = app.driver.execute_script(
        "return arguments[0].checkValidity();", name_field
    )
    assert is_valid is False, "Field 'name' bertanda required, seharusnya invalid saat kosong"

    validation_message = app.driver.execute_script(
        "return arguments[0].validationMessage;", name_field
    )
    assert validation_message, "Browser harus menampilkan pesan validasi pada field 'name'"

    # Langkah 8: pastikan tidak ada data baru yang tersimpan di database
    assert app.find_contact(data["token"]) is None, (
        "Tidak boleh ada kontak baru yang tersimpan saat validasi gagal"
    )
