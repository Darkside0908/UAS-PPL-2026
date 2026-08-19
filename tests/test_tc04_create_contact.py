"""TC-04 - Menambah kontak baru dengan data yang valid."""

import pytest
from conftest import unique_contact


@pytest.mark.tc04
def test_add_new_contact_with_valid_data(app):
    data = unique_contact()

    # Langkah 1-6: buka create.php, isi seluruh field, klik Save
    app.add_contact(data["name"], data["email"], data["phone"], data["title"])

    # Langkah 7: aplikasi harus kembali ke dashboard
    assert app.driver.current_url.endswith("index.php"), (
        f"Setelah Save seharusnya redirect ke index.php, "
        f"tetapi URL saat ini {app.driver.current_url}"
    )

    # Langkah 8: kontak baru harus muncul di tabel dengan nilai yang sama
    row = app.find_contact(data["token"])
    assert row is not None, f"Kontak '{data['name']}' tidak ditemukan di dashboard"
    assert row["name"] == data["name"]
    assert row["email"] == data["email"]
    assert row["phone"] == data["phone"]
    assert row["title"] == data["title"]
    assert row["id"].isdigit(), "ID kontak baru harus berupa angka hasil AUTO_INCREMENT"

    # Bersihkan data uji
    app.delete_contact_by_id(row["id"])
