# SaksiAI — Mediator Sengketa UMKM di GenLayer

Intelligent Contract yang menjadi mediator sengketa usaha kecil Indonesia:
penggugat mengajukan kasus dengan tautan bukti publik, validator GenLayer
mengambil halaman bukti, LLM menimbang klaim, dan konsensus Optimistic
Democracy menyimpan putusan yang bisa dicek siapa pun.

## Masalah
Sengketa UMKM (sudah bayar barang tak dikirim, jasa tak selesai, arisan
macet) biasanya selesai di grup chat — tanpa catatan netral. SaksiAI
memberi putusan publik anti-ubah tanpa menahan dana siapa pun.

## Cara kerja
1. `create_case(respondent, title, claim, evidence_url, amount_idr)` —
   simpan klaim + URL bukti publik (https wajib).
2. `resolve_case(case_id)` — leader fetch bukti (`gl.nondet.web.render`),
   LLM memutus (`gl.nondet.exec_prompt`); validator menjalankan ulang
   secara independen dan membandingkan field keputusan (verdict harus
   sama persis, confidence toleransi ±25) via `gl.vm.run_nondet_unsafe`
   partial field matching.
3. `get_case(case_id)` — putusan: `claimant` / `respondent` / `split` /
   `insufficient` + alasan bahasa sederhana + confidence 0–100.

## Deploy terbukti (GenLayer Studionet, chain 61999)
- Kontrak: `0xce04801a338A2a60e385A76482cBBAd7ecB821A5`
- Deploy tx: `0xb1622a57e88dbb0b75bdc55d6c0a2519af8caa8c245cabc253a79d81eeb2113a`
- Demo case #1: create `0x1841b6423de0600bfda0c32c6a240ea175419788d4950765894da4ab16216e53`,
  resolve `0xc94e288ccfebd890c1f4568bb24ecf60dbcc3a780b312b0475f1f7c5ed16731c`
  → verdict `insufficient`, confidence 80. Bukti demo sengaja
  example.com (tanpa isi sengketa), dan kontrak dengan benar menolak
  memihak tanpa bukti — bukti perilaku jujur, bukan putusan asal.

## Jalankan
```bash
npm install
WALLET_FILE=/path/wallet.json npm run deploy   # deploy ke Studionet
WALLET_FILE=/path/wallet.json npm run demo     # buat kasus + resolve + baca putusan
```
Frontend statis: `frontend/index.html`.

## Struktur
- `contracts/saksiai.py` — Intelligent Contract (Python, GenVM)
- `deploy/deploy.mjs`, `deploy/demo.mjs` — genlayer-js 2.2.0, fees eksplisit
- `frontend/index.html` — UI pengajuan kasus

Dibangun oleh Bayu Luqman Fadilah (buahrasa01-hub) untuk GenLayer Builder journey.
