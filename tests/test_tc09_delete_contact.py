"""TC-09 - Menghapus kontak melalui dialog konfirmasi."""

import pytest


@pytest.mark.tc09
def test_delete_contact_with_confirmation(app, contact_factory):
    # Prasyarat: siapkan satu kontak milik test ini sendiri
    target = contact_factory()
    assert app.find_contact(target["token"]) is not None

    # Langkah 1-4: klik tombol delete lalu setujui dialog konfirmasi
    alert_text = app.delete_contact_via_ui(target["token"], confirm=True)

    # Langkah 5: dialog konfirmasi harus muncul dengan pesan yang benar
    assert "Are you sure?" in alert_text, (
        f"Pesan konfirmasi tidak sesuai, yang muncul: {alert_text!r}"
    )

    # Langkah 6: aplikasi kembali ke dashboard
    assert app.driver.current_url.endswith("index.php")

    # Langkah 7: kontak sudah hilang dari daftar
    assert app.find_contact(target["token"]) is None, (
        f"Kontak '{target['name']}' seharusnya sudah terhapus dari dashboard"
    )
