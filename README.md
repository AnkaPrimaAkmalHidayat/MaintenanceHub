# MaintenanceHub

Aplikasi web gratis untuk melaporkan masalah fasilitas di kos, sekolah, kantor, atau ruang bersama. Satu QR mewakili satu lokasi. Pengelola membuat lokasi dan memperbarui status. Pelapor dapat mengirim laporan tanpa membuat akun.

## Jalankan di Windows

1. Buka **Mulai.cmd** dan biarkan jendelanya terbuka.
2. Buka [MaintenanceHub lokal](http://127.0.0.1:8765) jika browser belum terbuka.
3. Pilih **Buat akun gratis** dan simpan kata sandi. Pemulihan akun belum tersedia.
4. Tambahkan tempat dan ruang. Pilih **Halaman pelapor** untuk mengisi laporan. Gunakan **Kelola** untuk menindaklanjuti laporan.
5. Tekan Ctrl+C di jendela server untuk berhenti. Data tersimpan saat aplikasi ditutup.

Di komputer baru, gunakan Python 3.11–3.13. Dari folder ini jalankan `python -m pip install -r requirements.txt` jika dependensi belum ada. Untuk sistem lain, jalankan `python app.py`.

## Menggunakan QR dari ponsel

Alamat 127.0.0.1 hanya berlaku di komputer itu sendiri. Untuk menguji dari perangkat lain, hentikan Mulai.cmd lalu buka **Jaringan.cmd**. Ketik alamat IPv4 Wi-Fi komputer sesuai keluaran `ipconfig`. Buka alamat yang tampil pada komputer dan ponsel yang terhubung ke jaringan yang sama. Masuk kembali dan cetak QR dari alamat jaringan tersebut. Apabila alamat IP berubah, cetak ulang QR. Akses bergantung pada izin jaringan lokal dan firewall. Gunakan hanya pada jaringan tepercaya karena mode ini menggunakan HTTP.

## Cara kerja

- Flask merender HTML di server. SQLite menyimpan akun, lokasi, laporan, riwayat, dan foto. OpenCV membuat QR lokal. Pillow mengubah foto menjadi JPEG.
- Laporan mengikuti urutan Baru → Ditangani → Selesai. Pengelola atau pelapor yang sama dapat membuka kembali laporan yang belum selesai.
- Pelapor lain bisa memilih **Saya juga mengalami**. Sistem menghitung satu dukungan per sesi browser untuk tiap laporan. Simpan tautan status untuk memantau perkembangan. Muat ulang untuk melihat perubahan.
- Pemegang kode lokasi dapat melihat kategori masalah aktif dan perkembangannya. Foto dan catatan hanya tersedia bagi pengelola lokasi. Laporan kategori Masalah lain tidak ditampilkan di daftar publik pengguna lain.
- Formulir laporan lisan atau WhatsApp diisi manual oleh pengelola. Aplikasi tidak mengirim pesan otomatis.

## Penyimpanan dan publikasi

Data awal kosong. Simpan cadangan folder `data` saat server berhenti. Jangan unggah folder itu ke repositori atau membagikannya bersama kode sumber. Basis data dapat berisi catatan pribadi dan foto.

Server bawaan untuk penggunaan lokal. Untuk penerapan publik gunakan server WSGI dengan aplikasi `app:app`, HTTPS, URL publik stabil pada variabel `MH_URL`, serta direktori persisten pada `MH_DATA`. Sediakan pembatasan permintaan, kebijakan retensi dan penghapusan data, cadangan, serta pemulihan akun sebelum menerima laporan publik. Biaya hosting bergantung pada layanan yang dipilih.

## Pengujian

Jalankan python test_flow.py dari folder aplikasi. Pengujian memakai basis data sementara yang terpisah.
