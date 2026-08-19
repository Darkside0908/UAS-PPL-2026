"""
Konfigurasi & fixture bersama untuk automated functional testing DamnCRUD.

Dijalankan paralel dengan pytest-xdist, sehingga setiap test HARUS memakai
data uniknya sendiri (lihat helper `unique_contact`) dan membersihkan data
yang dibuatnya (fixture `contact_factory`).
"""

import os
import time
import uuid
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.common.exceptions import NoAlertPresentException, TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8080").rstrip("/")
APP_USER = os.getenv("APP_USER", "admin")
APP_PASS = os.getenv("APP_PASS", "nimda666!")
TIMEOUT = int(os.getenv("SELENIUM_TIMEOUT", "30"))

ARTIFACT_DIR = Path(os.getenv("ARTIFACT_DIR", "artifacts"))


def unique_contact(prefix="UAS"):
    """Data kontak unik supaya test aman dijalankan paralel."""
    token = uuid.uuid4().hex[:8].upper()
    return {
        "token": token,
        "name": f"{prefix} {token}",
        "email": f"{token.lower()}@uas-test.local",
        "phone": "08" + token[:8].replace("A", "1").replace("B", "2")
        .replace("C", "3").replace("D", "4").replace("E", "5").replace("F", "6"),
        "title": "QA Engineer",
    }


# --------------------------------------------------------------------------
# Page object sederhana
# --------------------------------------------------------------------------
class DamnCrud:
    """Page object tipis untuk aplikasi DamnCRUD."""

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, TIMEOUT)

    # ---------- navigasi dasar ----------
    def open(self, path=""):
        self.driver.get(f"{BASE_URL}/{path.lstrip('/')}")
        return self

    def wait_redirect_to_dashboard(self, action):
        """Tunggu redirect ke index.php setelah submit form.

        PHP mengirim header Location lalu browser memuat index.php. Pada runner
        CI yang sibuk proses ini bisa tertinggal di belakang click(), sehingga
        pemeriksaan current_url harus menunggu secara eksplisit. Pesan galat
        dibuat informatif agar kegagalan mudah ditelusuri.
        """
        try:
            self.wait.until(EC.url_contains("index.php"))
        except TimeoutException:
            raise AssertionError(
                f"Setelah {action}, aplikasi tidak kembali ke index.php dalam "
                f"{TIMEOUT} detik. URL terakhir: {self.driver.current_url}"
            ) from None
        return self

    def login(self, username=APP_USER, password=APP_PASS):
        self.open("login.php")
        self.wait.until(EC.visibility_of_element_located((By.ID, "inputUsername"))).clear()
        self.driver.find_element(By.ID, "inputUsername").send_keys(username)
        self.driver.find_element(By.ID, "inputPassword").clear()
        self.driver.find_element(By.ID, "inputPassword").send_keys(password)
        self.driver.find_element(By.CSS_SELECTOR, "form.form-signin button[type='submit']").click()
        self.wait_redirect_to_dashboard("login")
        return self

    def open_dashboard(self):
        self.open("index.php")
        self.wait.until(EC.presence_of_element_located((By.ID, "employee")))
        # tunggu DataTables selesai inisialisasi (search box baru muncul setelahnya)
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#employee_filter input")))
        return self

    # ---------- tabel kontak ----------
    def search(self, keyword):
        box = self.wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#employee_filter input"))
        )
        # DataTables menyaring tabel berdasarkan event keyup. Metode clear()
        # tidak memicu event tersebut, sehingga isi kolom dikosongkan dengan
        # kombinasi Ctrl+A lalu Backspace agar filter ikut diperbarui.
        box.send_keys(Keys.CONTROL, "a")
        box.send_keys(Keys.BACK_SPACE)
        if keyword:
            box.send_keys(keyword)
        # DataTables memfilter di sisi klien; beri jeda singkat agar DOM stabil
        time.sleep(0.4)
        return self

    def rows(self):
        """Baris data yang sedang tampil (baris 'no matching records' diabaikan)."""
        result = []
        for tr in self.driver.find_elements(By.CSS_SELECTOR, "#employee tbody tr"):
            cells = tr.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 6:
                result.append(tr)
        return result

    def row_data(self, tr):
        cells = tr.find_elements(By.TAG_NAME, "td")
        return {
            "id": cells[0].text.strip(),
            "name": cells[1].text.strip(),
            "email": cells[2].text.strip(),
            "phone": cells[3].text.strip(),
            "title": cells[4].text.strip(),
            "created": cells[5].text.strip(),
            "element": tr,
        }

    def find_contact(self, keyword):
        """Cari 1 kontak lewat kolom pencarian dashboard. None bila tidak ada."""
        self.open_dashboard()
        self.search(keyword)
        rows = self.rows()
        return self.row_data(rows[0]) if rows else None

    # ---------- aksi CRUD ----------
    def add_contact(self, name, email, phone, title, submit=True, expect_redirect=True):
        """Isi form tambah kontak.

        `expect_redirect=False` dipakai oleh skenario negatif (field wajib
        dikosongkan), karena validasi HTML5 memang menahan form sehingga
        aplikasi tidak boleh berpindah ke index.php.
        """
        self.open("create.php")
        self.wait.until(EC.visibility_of_element_located((By.ID, "name")))
        for field, value in (("name", name), ("email", email), ("phone", phone), ("title", title)):
            element = self.driver.find_element(By.ID, field)
            element.clear()
            if value:
                element.send_keys(value)
        if submit:
            self.driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()
            if expect_redirect:
                self.wait_redirect_to_dashboard("menyimpan kontak baru")
        return self

    def update_contact(self, contact_id, name, email, phone, title):
        self.open(f"update.php?id={contact_id}")
        self.wait.until(EC.visibility_of_element_located((By.ID, "name")))
        for field, value in (("name", name), ("email", email), ("phone", phone), ("title", title)):
            element = self.driver.find_element(By.ID, field)
            element.clear()
            element.send_keys(value)
        self.driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Update']").click()
        self.wait_redirect_to_dashboard("menyimpan perubahan kontak")
        return self

    def delete_contact_via_ui(self, keyword, confirm=True):
        """Klik tombol delete pada baris hasil pencarian lalu tangani JS confirm."""
        self.open_dashboard()
        self.search(keyword)
        rows = self.rows()
        assert rows, f"Kontak '{keyword}' tidak ditemukan sebelum dihapus"
        # Catatan: index.php menulis atribut class dua kali pada tautan aksi
        # (class="btn ..." dan class="trash"), sehingga browser hanya memakai
        # atribut pertama dan selector .trash tidak pernah cocok. Tautan dipilih
        # berdasarkan href yang lebih stabil.
        rows[0].find_element(By.CSS_SELECTOR, "a[href^='delete.php']").click()
        alert = self.wait.until(EC.alert_is_present())
        alert_text = alert.text
        alert.accept() if confirm else alert.dismiss()
        return alert_text

    def delete_contact_by_id(self, contact_id):
        self.open(f"delete.php?id={contact_id}")
        return self

    # ---------- util ----------
    def alert_text_if_any(self):
        try:
            return self.driver.switch_to.alert.text
        except NoAlertPresentException:
            return None


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------
def _chrome_options():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--lang=en-US")
    options.set_capability("unhandledPromptBehavior", "ignore")
    # Halaman memuat jQuery, Bootstrap, dan DataTables dari CDN. Strategi
    # "eager" membuat driver.get() selesai saat DOM siap, tanpa menunggu
    # seluruh sumber daya eksternal; kesiapan DataTables tetap dipastikan
    # melalui explicit wait pada elemen #employee_filter.
    options.page_load_strategy = "eager"
    return options


def _new_browser():
    """Chrome lokal, atau Selenium Grid bila variabel SELENIUM_REMOTE_URL diisi."""
    options = _chrome_options()
    remote_url = os.getenv("SELENIUM_REMOTE_URL")
    if remote_url:
        return webdriver.Remote(command_executor=remote_url, options=options)
    return webdriver.Chrome(options=options)


@pytest.fixture
def driver(request):
    browser = _new_browser()
    browser.set_page_load_timeout(TIMEOUT + 30)
    yield browser

    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = request.node.name.replace("/", "_").replace("::", "_")
        try:
            browser.save_screenshot(str(ARTIFACT_DIR / f"FAIL_{safe_name}.png"))
        except Exception:  # noqa: BLE001 - screenshot bersifat best effort
            pass
    browser.quit()


@pytest.fixture
def app(driver):
    """Instance DamnCRUD yang sudah login sebagai admin."""
    crud = DamnCrud(driver)
    crud.login()
    WebDriverWait(driver, TIMEOUT).until(EC.presence_of_element_located((By.ID, "employee")))
    return crud


@pytest.fixture
def contact_factory(app):
    """Membuat kontak lewat UI dan menghapusnya kembali setelah test selesai."""
    created = []

    def _create(**overrides):
        data = unique_contact()
        data.update(overrides)
        app.add_contact(data["name"], data["email"], data["phone"], data["title"])
        row = app.find_contact(data["token"])
        assert row is not None, f"Gagal membuat data uji {data['name']}"
        data["id"] = row["id"]
        created.append(data)
        return data

    yield _create

    for data in created:
        try:
            app.delete_contact_by_id(data["id"])
        except Exception:  # noqa: BLE001 - cleanup bersifat best effort
            pass


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Menyimpan hasil tiap fase agar fixture `driver` tahu test-nya gagal."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
