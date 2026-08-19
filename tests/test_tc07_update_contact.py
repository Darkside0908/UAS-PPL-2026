"""TC-07 - Mengubah data kontak yang sudah ada."""

import pytest

from conftest import unique_contact


@pytest.mark.tc07
def test_update_existing_contact(app, contact_factory):
    # Prasyarat: siapkan satu kontak milik test ini sendiri
    original = contact_factory()
    changed = unique_contact(prefix="UAS EDIT")

    # Langkah 1-6: buka form update, ubah seluruh field, klik Update
    app.update_contact(
        original["id"],
        changed["name"],
        changed["email"],
        changed["phone"],
        changed["title"],
    )

    # Langkah 7: aplikasi kembali ke dashboard
    assert app.driver.current_url.endswith("index.php"), (
        f"Setelah Update seharusnya redirect ke index.php, "
        f"tetapi URL saat ini {app.driver.current_url}"
    )

    # Langkah 8: data pada baris tersebut sudah berubah, ID tetap sama
    row = app.find_contact(changed["token"])
    assert row is not None, "Kontak hasil perubahan tidak ditemukan di dashboard"
    assert row["id"] == original["id"], "Update tidak boleh membuat record baru"
    assert row["name"] == changed["name"]
    assert row["email"] == changed["email"]
    assert row["phone"] == changed["phone"]
    assert row["title"] == changed["title"]

    # Langkah 9: data lama sudah tidak ada lagi
    assert app.find_contact(original["token"]) is None, (
        "Data lama seharusnya sudah tertimpa oleh data baru"
    )

    # Sinkronkan token agar fixture tetap bisa membersihkan record ini
    original["token"] = changed["token"]
