# ElectricPipaKit 2.0.0 B-Version Fitting Scripts

> This document is in English first, then Chinese.
> 本文档英文在前、中文在后。

---

# ElectricPipaKit 2.0.0 B-Version Fitting Scripts

[Three additions and derivations for the README](Fitting-Methods.md) · [Reproduction entry point](reproduce.py) · [Release parameter checksum](clean.json.sha256)

## Which scripts do what

The 14 Python files under `Scripts/fit/` are byte-for-byte copies from my local `GitHub-ElectricPipa/Scripts/fit/`. Three of them share names with the fitting report:

| File | Purpose |
|---|---|
| [all_positions.py](Scripts/fit/all_positions.py) | Training-take selection, 44-anchor fitting, whole-fretboard generation by semitone |
| [clean_attack.py](Scripts/fit/clean_attack.py) | B-version attack, removal of added contact and noise, audition comparisons |
| [export_clean_kit.py](Scripts/fit/export_clean_kit.py) | Expand special modes, sample envelopes, compute gain and export 128 notes |

Shared dependencies include [partial extraction](Scripts/fit/fit_s4_high_positions.py), [dynamic envelopes](Scripts/fit/s4_complete.py), [beating selection](Scripts/fit/s4_beating.py) and [dual-mode optimisation](Scripts/fit/s4_dynamic_pairs.py). Older modules such as `fit_fretted_modal.py` are kept because functions reference them; the old model's loss function is not used for the 2.0.0 whole-instrument fit.

## Reproducing the release parameters

Run from this directory after unzipping. I used Python 3.13.3 on macOS with [the dependencies recorded here](requirements.txt). If you already have the same environment, run the last line directly.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python reproduce.py --out replay
```

By default it re-exports from the archived parameters inside `Recordings/` and needs no WAV. `manifests/` holds the original split manifests, for checking group assignments and for historical modules that read a manifest on import. The package contains no raw recordings, reference audio or finished `clean.json`.

To recompute all parameters from the recordings, point to the Stage 3 directory containing `ZOOM0041` through `ZOOM0046`. Each batch needs `split/manifest.json` and the training WAVs listed in it, plus `ZOOM0044/split/pipa01_room.wav`. The [input checklist](Stage3-inputs.sha256) covers six manifests, 87 training notes and one room tone, with paths relative to the recording root. The example below uses the path on my machine.

```sh
python reproduce.py --source "/Users/wushihong/Desktop/Xcode/Pipa-sample/20261216" --out refit
```

Choose a fresh output directory each time. Both routes write `clean.json` and compare it against the SHA-256 of the same resource in the release ZIP. Refitting also saves the intermediate parameters it computes. If the script finds a byte difference it keeps the result and exits non-zero. Cross-platform runs or a different numerical library can change the hash through last-digit floating-point differences.

## Original files versus the reproduction entry point

- `reproduce.py` is the standalone entry point I added. The original files assume the historical project layout, and `export_clean_kit.py` writes files on import. Run through the reproduction entry point to avoid overwriting another project's release directory.
- The entry point runs inside a temporary directory, loading the original export script's import statements and function definitions while skipping the top-level verification-WAV dump and fixed-path writes. It generates parameters in the original order; it does not run the historical audition comparisons or Swift tests.
- When recomputing from recordings, the entry point first rebuilds the three high-position models for string 4, then calls `all_positions.train()`. The dedicated models for frets 21 and 24 use the `reflected_analysis` rebuilt here; other positions keep the existing source. See [boundary handling and verification](Fitting-Methods.md#复现核验).
- For difference debugging only, add `--current-only` to the `--source` command with another output directory, so both high positions use the existing `oaconvolve`. This route is expected to differ from the release.

The [file list](SHA256SUMS) can be checked from the package root with `shasum -a 256 -c SHA256SUMS`.

---

# ElectricPipaKit 2.0.0 B 版拟合脚本

[README 三项补充及推导](Fitting-Methods.md) · [复现入口](reproduce.py) · [发布参数校验值](clean.json.sha256)

## 脚本对应关系

`Scripts/fit/` 中的 14 个 Python 文件逐字节复制自本地 `GitHub-ElectricPipa/Scripts/fit/`。其中下列三份与拟合报告同名。

| 文件 | 用途 |
|---|---|
| [all_positions.py](Scripts/fit/all_positions.py) | 训练遍选择、44 个锚点拟合、按半音生成全指板 |
| [clean_attack.py](Scripts/fit/clean_attack.py) | B 版起音、移除附加触弦和噪声、生成试听对照 |
| [export_clean_kit.py](Scripts/fit/export_clean_kit.py) | 展开特殊模态、采样包络、计算增益并导出 128 个音 |

共同依赖包括 [分音提取](Scripts/fit/fit_s4_high_positions.py)、[动态包络](Scripts/fit/s4_complete.py)、[拍频筛选](Scripts/fit/s4_beating.py) 和 [双模态优化](Scripts/fit/s4_dynamic_pairs.py)。`fit_fretted_modal.py` 等旧模块因函数引用一并保留，旧模型的损失函数不用于 2.0.0 全琴拟合。

## 复现发布参数

建议在解压后的本目录运行。使用 Python 3.13.3、macOS 和 [本次实测依赖](requirements.txt)。已有相同环境可直接执行最后一行。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python reproduce.py --out replay
```

默认从 `Recordings/` 内的归档参数重新导出，不需要 WAV。`manifests/` 包含原始切分清单，供核对分组及满足历史模块导入时对清单的读取。包内没有原始录音、参考音频或成品 `clean.json`。

若要从录音重新计算全部参数，指定包含 `ZOOM0041` 至 `ZOOM0046` 的 Stage 3 目录。每批应有 `split/manifest.json` 及清单内的训练 WAV，另需 `ZOOM0044/split/pipa01_room.wav`。[输入校验清单](Stage3-inputs.sha256) 包含六份清单、87 条训练音和一条环境声，路径均相对于录音目录。下例使用这台机器上的路径。

```sh
python reproduce.py --source "/Users/wushihong/Desktop/Xcode/Pipa-sample/20261216" --out refit
```

每次请选择新的输出目录。两种方式都会生成 `clean.json` 并对照发布 ZIP 内同名资源的 SHA-256。重拟合还会保存本次计算的中间参数。脚本发现字节差异会保留结果并以非零状态退出。跨平台或更换数值库时，浮点计算的末位差异也会改变哈希值。

## 原件与复现入口的区别

- `reproduce.py` 是本次新增的独立入口。原件保留了历史工程目录假设，`export_clean_kit.py` 在导入时即会写文件。请通过复现入口运行，避免覆盖其他工程的发布目录。
- 入口在临时目录内运行，加载原导出脚本的导入语句和函数定义，跳过顶层验证 WAV 转存和固定路径写入。它按原顺序生成参数，不运行历史试听对照或 Swift 测试。
- 从录音重算时，入口先重建第四弦三个高品模型，再调用 `all_positions.train()`。品21、品24的专门模型使用本次重建的 `reflected_analysis`，其他位置沿用现存源码。详见[边界处理与核验结果](Fitting-Methods.md#复现核验)。
- 仅作差异排查时，可在 `--source` 命令中追加 `--current-only` 并换用另一输出目录，令两个高品也使用现存的 `oaconvolve`。此路径预期与发布版有差异。

[文件清单](SHA256SUMS) 可在包根目录运行 `shasum -a 256 -c SHA256SUMS` 核对。
