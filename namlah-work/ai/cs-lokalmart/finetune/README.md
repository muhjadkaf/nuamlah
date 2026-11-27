# Fine-tune CS LokalMart (Level 3) — status & jalur

## 16 Nov 2026 — hasil percobaan via Kaggle API (sesi agent)
- Token KGAT `namlahpelayan` VALID (GPU quota 30h/minggu, 0 terpakai).
- Dataset `namlahpelayan/cs-lokalmart-dataset` (privat) UPLOADED.
- Kernel `namlahpelayan/cs-lokalmart-fine-tune` v1 ERROR: **tidak ada internet** (DNS pypi gagal) → pip install unsloth gagal.
- Probe 1 (`cs-lokalmart-probe`): torch 2.11.0+**cpu**, trl/bitsandbytes/unsloth MISSING, HF tidak bisa diakses.
- Probe 2 (`cs-lokalmart-probe2`): `torch.cuda.is_available() = False`, TF 0 GPU, jax CPU, 0 env CUDA → **sesi API tidak mendapat GPU** (kemungkinan butuh aktivasi GPU/verifikasi di UI Kaggle).
- Kesimpulan: fine-tune TIDAK bisa dari API headless di akun ini. Harus lewat UI (browser) atau Colab.

## Jalur yang tersisa (butuh klik manual Anda, ±15 menit)
**Opsi A — Kaggle (web, paling cocok bila GPU muncul):**
1. kaggle.com → Code → New Notebook → Settings (kanan): Accelerator → **GPU T4 x2** (bila tersedia; bila opsi GPU abu-abu, verifikasi telepon akun dulu) + **Internet: On**.
2. Add Input → pilih `namlahpelayan/cs-lokalmart-dataset`.
3. Jalankan `ai/cs-lokalmart/finetune/train_lora.py` (sesuaikan path dataset → /kaggle/input/cs-lokalmart-dataset/dataset_cs_lokalmart.jsonl).
4. Output: GGUF q4_k_m → `kaggle kernels output namlahpelayan/cs-lokalmart-fine-tune` (atau download dari web).
5. `ollama create cs-lokalmart-ft -f Modelfile.ft` → uji regresi (README.md) → Odoo Settings: Ollama Model = cs-lokalmart-ft.

**Opsi B — Google Colab (gratis, T4 saat tersedia):**
1. Buka colab.research.google.com → Runtime → Change runtime type → **T4 GPU**.
2. Upload `ai/cs-lokalmart/finetune/train_lora.py` & `dataset_cs_lokalmart.jsonl` → jalankan.
3. Download GGUF → `ollama create cs-lokalmart-ft -f Modelfile.ft` → langkah 5 di atas.

**Opsi C — tunda fine-tune; andalkan Level 1+2** (sudah aktif & diuji) sambil memperbanyak dataset dari log CS asli (target 200–500 contoh) — kualitas CS akan naik jauh bahkan tanpa fine-tune.

## Catatan
- Fine-tune 3B tetap butuh GPU; mesin lokal tidak layak.
- Token KGAT tercatat di percakapan → ROTATE setelah selesai.
- Semua file siap: Modelfile, cs-lokalmart (guard anti-halusinasi), FAQ 40 entri ter-import, cs_context ter-push, `finetune/train_lora.py` & dataset.
