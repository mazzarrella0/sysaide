# Security Policy / Kebijakan Keamanan

SysAide is designed to be **local-only** and **permission-gated**.

- No network calls are made by default. / Tidak ada koneksi jaringan secara default.
- Every capability needs an explicit, session-only permission. / Setiap kemampuan butuh izin eksplisit yang hanya berlaku selama sesi.
- Protected system components are hardcoded and can never be removed, regardless of AI output. / Komponen sistem inti di-hardcode dan tidak pernah bisa dihapus, apa pun output AI.
- All actions are written to `~/.sysaide/audit.log`. / Semua aksi dicatat di `~/.sysaide/audit.log`.

Report vulnerabilities via a private GitHub Security Advisory. / Laporkan celah lewat GitHub Security Advisory (privat).
