# SysAide

**EN** | [ID](#bahasa-indonesia)

A local, terminal-based helper that scans your Windows laptop, tells you what it is mostly used for, and suggests apps you probably do not need. Every capability is gated behind an explicit, session-only permission. **Version 0.1 is read-only: it cannot uninstall or change anything.**

## Safety principles
- Local-only: no network calls by default.
- Deny-by-default permissions, session-only, all logged to `~/.sysaide/audit.log`.
- Core components (drivers, runtimes, system processes) are **hardcoded as protected**. AI will never be able to override this.
- Planned: dry-run, per-item confirmation, restore point, and undo before any uninstall feature ships.

## Install
```bash
pip install -e .
sysaide --lang en apps
```

## Start here
```bash
sysaide
```
Opens a menu (arrow keys + Enter): **New Scan**, **Resume**, **Load Report**, **Status & Processes**, **Gaming Mode** (soon), **Settings**.
Each scan is saved to `~/.sysaide/reports/` so you can reopen it later. Nothing is ever removed in this version.

**Temperature:** Windows has no reliable built-in CPU temperature. For accurate readings, run LibreHardwareMonitor (as Administrator) while using SysAide. Without it, SysAide falls back to Windows thermal zones and labels them as approximate.

## Commands (for scripts and power users)
| Command | Needs permission | What it does |
|---|---|---|
| `sysaide apps [--sort size\|name] [--limit N]` | read_apps (on by default) | List installed apps |
| `sysaide profile` | read_apps | Guess what the laptop is used for |
| `sysaide suggest` | read_apps | Removal candidates (suggestions only) |
| `sysaide processes [--top N]` | read_system (asks you) | Top processes by CPU/RAM |
| `sysaide status` | read_system (asks you) | CPU, RAM, disk, battery |
| `sysaide permissions` | none | Show current permissions |

Language: `sysaide --lang id ...` or env `SYSAIDE_LANG=id`.

## Roadmap
1. [x] CLI + i18n + read-only scan
1. [x] Interactive menu + saved reports
2. [ ] Last-used data, better categorisation
3. [ ] Local AI chat via Ollama (explains, never decides)
4. [ ] Uninstall with dry-run, confirmation, restore point, undo
5. [ ] Gaming / cooling mode (power plan, process priority, temps)

## Disclaimer
Provided "as is". Review every suggestion yourself.

---

## Bahasa Indonesia

Helper berbasis terminal yang berjalan lokal: memindai laptop Windows kamu, menebak laptop ini dipakai buat apa, dan menyarankan app yang mungkin tidak perlu. Semua kemampuan dikunci oleh izin eksplisit yang hanya berlaku per sesi. **Versi 0.1 hanya membaca: belum bisa menghapus atau mengubah apa pun.**

### Prinsip keamanan
- Lokal saja: tanpa koneksi jaringan secara default.
- Izin default mati, berlaku per sesi, dan semua dicatat di `~/.sysaide/audit.log`.
- Komponen inti (driver, runtime, proses sistem) **di-hardcode sebagai terlindungi**. AI tidak akan bisa menimpanya.
- Rencana: dry-run, konfirmasi per item, restore point, dan undo sebelum fitur uninstall dirilis.

### Mulai
```bash
sysaide
```
Membuka menu (panah + Enter): **Pindai Baru**, **Lanjutkan**, **Muat Laporan**, **Status & Proses**, **Mode Gaming** (segera), **Pengaturan**. Setiap hasil pindai disimpan di `~/.sysaide/reports/`.

**Suhu:** Windows tidak punya pembacaan suhu CPU yang andal. Untuk hasil akurat, jalankan LibreHardwareMonitor (sebagai Administrator) selama memakai SysAide. Tanpa itu, SysAide memakai zona termal Windows dan menandainya sebagai perkiraan.

### Perintah langsung
```bash
pip install -e .
sysaide --lang id apps
sysaide --lang id profile
sysaide --lang id suggest
```
