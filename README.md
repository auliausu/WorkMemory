# WorkMemory AI — V0.1

Fondasi lokal untuk mengingat aktivitas kerja di Windows. Agent mencatat nama proses dan judul jendela depan beserta waktu serta durasinya ke SQLite; dashboard menampilkan timeline, statistik, pencarian, jeda tracking, daftar pengecualian aplikasi, dan ekspor CSV.

Dashboard membuat prompt kesimpulan harian dari aktivitas, judul jendela, konteks browser, dan petikan OCR yang tersedia. Pengguna dapat meninjau dan mengedit prompt, lalu menyalinnya untuk ditempel secara manual ke AI web pilihannya. WorkMemory tidak mengirim prompt itu ke layanan AI.

## Privasi

- Database berada di `data/workmemory.db` (atau lokasi dari environment variable `WORKMEMORY_DB`).
- Server hanya bind ke `127.0.0.1:8765`.
- Tidak ada keylogging, pembacaan clipboard, penyimpanan screenshot, atau pengiriman cloud.
- Konteks tab browser (judul halaman dan URL lengkap) opsional, mati secara default, dan hanya disimpan lokal setelah diaktifkan serta ekstensi lokal dipasang. URL dapat berisi ID dokumen/percakapan sensitif.
- OCR jendela aktif juga opsional dan mati secara default. Saat aktif, teks dikenali di memori tiap 60 detik dan hanya petikan singkat yang disaring disimpan; gambar layar tidak disimpan.
- Tracking aktif saat aplikasi dijalankan. Tekan **Jeda** di dashboard untuk menghentikannya; tombol **Bersihkan** menghapus semua riwayat secara permanen.
- Judul jendela aktif mungkin mengandung nama dokumen atau informasi sensitif. Tambahkan proses sensitif ke pengaturan pengecualian.

## Mulai di Windows

1. Pasang Python 3.11 atau lebih baru (64-bit) dan pastikan opsi Python Launcher/PATH tersedia.
2. Ekstrak paket WorkMemory ke folder permanen yang Anda pilih. `install.bat` memerlukan internet untuk mengunduh dependensi Python.
3. Jalankan `install.bat`. Installer membuat virtual environment lokal, memasang dependensi, dan mencoba membuat ikon Desktop.
4. Klik ikon **WorkMemory AI** atau jalankan `start.bat`, kemudian buka <http://127.0.0.1:8765> jika browser tidak terbuka otomatis.
5. Data baru tersimpan di subfolder `data` pada folder paket tersebut. Folder distribusi tidak menyertakan database dari laptop pembuat.

### Memperbarui dari GitHub

Jika aplikasi dipasang dengan `git clone`, tutup WorkMemory lalu jalankan `update.bat` di folder proyek. Skrip mengambil commit terbaru dengan `git pull --ff-only` dan memperbarui dependensi Python; folder `data` tetap lokal dan tidak ikut ditimpa. Setelah selesai, jalankan kembali `start.bat` atau ikon desktop. `update.bat` memerlukan Git for Windows dan koneksi internet.

### Ikon desktop

Installer mencoba membuat shortcut **WorkMemory AI** di Desktop. Klik ikon itu untuk menjalankan server lokal bila belum aktif, kemudian membuka dashboard di browser. Jika shortcut perlu dibuat ulang, jalankan `create-desktop-shortcut.ps1` dari folder paket.

### Otomatis berjalan saat login Windows

- Jalankan `install-autostart.bat` untuk mendaftarkan WorkMemory pada Task Scheduler untuk akun Windows Anda.
- Setelah itu aplikasi berjalan saat Anda masuk ke Windows. Dashboard lokal ada di <http://127.0.0.1:8765>.
- Jalankan `uninstall-autostart.bat` untuk menonaktifkan auto-start. Ini tidak menghapus data.

Dashboard dapat digunakan di OS lain, namun pengumpulan jendela aktif memerlukan Windows API dan `pywin32`.

## Kontrol data

- Ubah interval polling (1–30 detik) di dashboard.
- Masukkan nama executable dipisah koma untuk mengecualikan aplikasi, misalnya `1Password.exe, KeePass.exe`.
- Untuk konteks tab: di dashboard centang **Catat judul dan URL tab browser**, simpan, lalu pasang ekstensi Chrome lokal: buka `chrome://extensions`, aktifkan **Developer mode**, pilih **Load unpacked**, lalu pilih folder `browser-extension` di proyek ini. Ekstensi mengambil metadata tab aktif berkala (setiap 15 detik) hanya saat tracking aktif dan opsi di dashboard menyala.
- Untuk konteks dari aplikasi apa pun: centang **Catat topik dari teks layar**. OCR lokal memeriksa jendela depan setiap 60 detik ketika komputer sedang digunakan, menyimpan petikan teks singkat (bukan screenshot), dan menghormati jeda serta daftar aplikasi pengecualian. Tambahkan aplikasi sensitif seperti password manager atau perbankan ke pengecualian sebelum mengaktifkan OCR.
- Pada **Prompt kesimpulan hari ini**, tinjau atau edit prompt, lalu klik **Salin prompt**. Tempel sendiri ke ChatGPT, Claude, atau AI web pilihan Anda. Prompt meminta daftar kegiatan dengan format **Tanggal**, **Nama Kegiatan**, dan **Deskripsi Kegiatan**, berdasarkan bukti yang terekam dan tanpa mengarang hasil kerja. Jika dependensi OCR baru ditambahkan setelah instalasi awal, jalankan `install.bat` lagi.
- OCR memerlukan paket bahasa Windows yang cocok dengan salah satu bahasa profil OCR. Jika paket tidak tersedia, agent mencatat kegagalan di log dan tidak ada petikan layar yang disimpan.
- Ekspor catatan tanggal terpilih sebagai CSV.
- `DELETE /api/activities` menghapus semua data; dapat diberi query `start=YYYY-MM-DD&end=YYYY-MM-DD` untuk rentang tanggal.
- API tersedia di `/api/docs`. Endpoint delete tidak meminta konfirmasi tambahan; jangan membuka layanan ini ke jaringan.

## API utama

- `GET /api/health`
- `GET /api/activities?day=2026-11-30&q=Excel`
- `GET /api/stats?day=2026-11-30`
- `GET /api/settings`, `PATCH /api/settings`
- `GET /api/export.csv?day=2026-11-30`
- `DELETE /api/activities`

Versi ini memiliki pencatatan aplikasi/jendela, konteks tab browser opsional, OCR lokal opsional, prompt kesimpulan yang bisa disalin, dan ekspor CSV. Auto-start Windows opsional dapat dipasang lewat skrip di atas.
