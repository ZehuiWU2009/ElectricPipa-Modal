# Created by Zehui Wu (吴泽荟) on 2026/12/18.

"""Portable driver for the unchanged 2.0.0 fitting scripts. Writes only the chosen output."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent


def reflected_analysis(h, x, expected, floor):
    """Reconstruction for S4 pins 21/24 only. Mirror edges during demodulation."""
    frequencies = h.peaks(x, expected)
    t = np.arange(len(x))/h.SR
    residual = x.copy()
    amplitudes, phases = [], []
    for f in frequencies:
        if f >= h.SR/2-500:
            amplitudes.append(np.zeros_like(h.TIMES))
            phases.append(0.)
            continue
        carrier = np.exp(2j*np.pi*f*t)
        demod = 2*ndimage.gaussian_filter1d(x*carrier.conj(), .003*h.SR, mode='reflect')
        phase = np.angle(np.mean(demod[int(.005*h.SR):int(.035*h.SR)]))
        levels = np.maximum(np.interp(h.TIMES, t, abs(demod)) - 3*floor, 0)
        levels[h.TIMES >= t[-1]] = np.nan
        amplitudes.append(levels)
        phases.append(phase)
        residual[:4800] -= np.real(carrier[:4800]*demod[:4800])
    noise = [[float(np.sqrt(np.mean(b[i:i+480]**2))) for i in range(0, 3840, 480)]
             for b in (h.filtered(residual[:4800], band) for band in h.BANDS)]
    return frequencies, np.array(amplitudes), np.array(phases), noise


def fit_high(h, current_only):
    """The parameter-only part of fit_s4_high_positions.main, without historical A/B tests."""
    h.OUT.mkdir(parents=True)
    room = h.wav(h.SOURCE / 'ZOOM0044/split/pipa01_room.wav').mean(axis=1)
    floor = h.rms(ndimage.gaussian_filter1d(
        room * np.cos(2*np.pi*500*np.arange(len(room))/h.SR), .003*h.SR))
    for pin, batch in [(18, 44), (21, 45), (24, 46)]:
        folder = h.SOURCE / f'ZOOM00{batch}/split'
        rows = {r['take']: r for r in json.loads((folder/'manifest.json').read_text())['files']
                if r['string'] == 's4' and r['pin'] == f'pin{pin}'}
        n = rows[1]['pin_n']
        analyze = h.analyze if (pin == 18 or current_only) else lambda x,f,b: reflected_analysis(h,x,f,b)
        takes = [analyze(h.load(folder, rows[i]), 110*2**(n/12), floor) for i in (1, 3)]
        levels = np.stack([a[1] for a in takes])
        amp = np.nansum(levels, axis=0) / np.maximum(np.isfinite(levels).sum(axis=0), 1)
        model = dict(times=h.TIMES.tolist(), pin=pin, semitones=n,
                     frequency_hz=np.median([a[0] for a in takes], axis=0).tolist(),
                     amplitudes=amp.tolist(),
                     phase=np.angle(np.mean(np.exp(1j*np.array([a[2] for a in takes])), axis=0)).tolist(),
                     noise_rms=np.median([a[3] for a in takes], axis=0).tolist())
        (h.OUT/f'pin{pin}-model.json').write_text(json.dumps(model, indent=2, allow_nan=False))
    import s4_beating
    import s4_dynamic_pairs
    for name, data in [('pairs', s4_beating.fit()), ('dynamic', s4_dynamic_pairs.parameters())]:
        (h.OUT/f'pin18-{name}.json').write_text(json.dumps(data, indent=2, allow_nan=False))


def export_function(path):
    # The historical file performs file I/O on import. Only load its imports and
    # unmodified function definitions, skipping the unrelated WAV-to-f32 copy.
    tree = ast.parse(path.read_text(), filename=str(path))
    tree.body = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef))]
    ns = {'__file__': str(path), '__name__': 'export_functions'}
    exec(compile(tree, str(path), 'exec'), ns)
    return ns['export']


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source', type=Path, help='Stage 3 folder containing ZOOM0041..0046. Omit for archive replay.')
    cli.add_argument('--out', type=Path, default=Path('output'), help='New output directory')
    cli.add_argument('--current-only', action='store_true',
                     help='Diagnostic: use current oaconvolve for S4 pins 21/24, expecting a release mismatch.')
    args = cli.parse_args()
    if args.current_only and not args.source:
        cli.error('--current-only requires --source')
    source = (args.source if args.source else HERE/'manifests').resolve(strict=True)
    for batch in range(41, 47):
        if not (source/f'ZOOM00{batch}/split/manifest.json').is_file():
            cli.error(f'Missing manifest for ZOOM00{batch} in {source}')
    if args.out.exists():
        cli.error(f'{args.out} exists. Choose a new --out directory.')
    with tempfile.TemporaryDirectory(prefix='pipa-fit-') as work:
        temp = Path(work)
        root = temp/'project'/'kit'
        scripts = root/'Scripts/fit'
        shutil.copytree(HERE/'Scripts/fit', scripts, ignore=shutil.ignore_patterns('__pycache__'))
        sys.path.insert(0, str(scripts))
        (temp/'Pipa-sample').mkdir()
        (temp/'Pipa-sample/20261216').symlink_to(source, target_is_directory=True)
        if args.source:
            import fit_s4_high_positions as high
            fit_high(high, args.current_only)
        else:
            shutil.copytree(HERE/'Recordings', root/'Recordings')
        import all_positions as ap
        if args.source:
            ap.train()
        export = export_function(scripts/'export_clean_kit.py')
        bank = []
        for s, hz in ap.OPEN.items():
            anchors = {int(k):v for k,v in json.loads((ap.DEST/f's{s}/anchors.json').read_text()).items()}
            if len(anchors) != 11:
                raise ValueError(f'Expected 11 anchors on string {s}')
            for n in range(32):
                bank.append(export(s, n, ap.interpolate(anchors, n, hz*2**(n/12))))
            print(f'Exported string {s}, {len(bank)}/128', flush=True)
        payload = json.dumps(bank, separators=(',', ':'), allow_nan=False).encode()
        actual = hashlib.sha256(payload).hexdigest()
        expected = (HERE/'clean.json.sha256').read_text().split()[0]
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out/'clean.json').write_bytes(payload)
        if args.source:
            shutil.copytree(root/'Recordings', args.out/'Recordings')
        print(f'{args.out}/clean.json SHA-256 {actual}')
        if actual != expected:
            sys.exit(f'Byte mismatch with 2.0.0 ({expected}). Output retained for numerical comparison.')
        print('Byte-for-byte match with the 2.0.0 release.')


if __name__ == '__main__':
    main()
