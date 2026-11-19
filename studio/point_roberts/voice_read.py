#!/usr/bin/env python3
"""Optional recipe for the eight approved takes. The normal build uses the checked-in FLACs.

  python voice_read.py prepare /tmp/oso-models
  python voice_read.py read /tmp/oso-models /tmp/oso-takes [--take 01_excuse]

Uses only the pinned Michigan synthetic V1 source and this episode's fixed lines. No preset,
conditioning tensor, upstream runtime or model weights are distributed with the episode.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / 'videos/01-michigan-wisconsin-roof/voiceover_raw.mp3'
REFERENCE_SHA256 = '51b38f88688f1fbc1edfa712eb326a2cb262642a9de91e8ae0fc434e259c4308'
REPO = 'pkalogiros/pocket-tts-raven'
# git blobs at 983c9095b5ef6dbcb7cd5c57301ffee78633c4df; see assets/CREDITS.md.
BLOBS = {
    'verify_model_equivalence.py': 'c06cefaf80357de8c3be65f296ca283802f9b947',
    'tokenizer.mjs': 'ed5ffd9992e8a2fb49f5fb1cf134f12a754cf6f5',
    'models/onnx-manifest.json': 'dc2cdab1b29899d82d96fdaa976146d0e0f52894',
    'models/bos_before_voice.npy': 'eeb770d61363cef165a2bfc0c722bcc1645ecf05',
    'models/spm_vocab.json': '0fbcc12cdd409806cbd42d80d1607887187a6346',
    'models/flow_lm_main_delta_flow_int8.onnx.br': '226cd9aa31fe769f6c18b926fad79f44e3de03db',
    'models/mimi_decoder_delta_int8.onnx.br': '8908fce5391ce73c848bc887e0e76ab941ed961e',
    'models/mimi_encoder.onnx.br': '82b6609e4dc7e8a3d60d209f398a8c4b4484da1b',
    'models/text_conditioner.onnx.br': '11fe616b9b3a73ba77c6998699eb2c0e0ff12560',
}
TAKES = {
    '01_excuse': (1146, ["My bus got stuck in Canada. I mean, as an excuse for being late to algebra, that's a bold choice."]),
    '02_here': (1151, ["But look at Point Roberts, Washington. The high school's over here in Blaine. That's Washington too."]),
    '03_duck': (1186, ["Draw a straight line across the bay and you've got a great bus route. If you're a duck."]),
    '04_ruler': (1846, ["In eighteen forty-six, Britain and America drew the border along the forty-ninth parallel.", "See that little bit of the peninsula below it? That's the American bit."]),
    '05_ride': (149, ["So the bus heads north into Canada, around the bay, and back into Washington. Two border crossings, and it's not even first period yet."]),
    '06_bell': (2407, ["Then the bell rings and they do it backwards. Four crossings in a school day."]),
    '07_work': (401, ["Now the teacher wants him to show his work. Sure. How much desk have you got?"]),
    '08_shortversion': (991, ["Or, the short version."]),
}
SR = 24000
FF = os.environ.get('FFMPEG', 'ffmpeg')
os.environ['OPENBLAS_NUM_THREADS'] = os.environ['OMP_NUM_THREADS'] = '1'


def check_blob(path, sha):
    if not path.is_file(): return False
    digest = hashlib.sha1(f'blob {path.stat().st_size}\0'.encode())
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''): digest.update(chunk)
    return digest.hexdigest() == sha


def sha256(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def inputs(cache, fetch):
    manifest = None
    for name, blob in BLOBS.items():
        path = cache / name
        if name.endswith('.br'):
            manifest = manifest or json.loads((cache / 'models/onnx-manifest.json').read_text())
            unpacked = path.with_suffix('')
            expected = manifest[unpacked.name]['sha256']
            if unpacked.is_file() and sha256(unpacked) == expected: continue
        if not check_blob(path, blob):
            if not fetch: raise SystemExit(f'Source mismatch or missing {path.name}; run prepare first.')
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                partial = Path(f.name)
                try:
                    sp.run(['gh','api','-H','Accept: application/vnd.github.raw+json',f'repos/{REPO}/git/blobs/{blob}'], stdout=f, check=True)
                    f.flush()
                    if not check_blob(partial, blob): raise ValueError(f'Git blob mismatch: {name}')
                    partial.replace(path)
                finally: partial.unlink(missing_ok=True)
        if name.endswith('.br'):
            import brotli
            data = brotli.decompress(path.read_bytes())
            if hashlib.sha256(data).hexdigest() != expected: raise ValueError(f'ONNX mismatch: {name}')
            unpacked.write_bytes(data); del data
    print('Pinned voice inputs verified.', flush=True)


def read(cache, output, take):
    import numpy as np
    import onnxruntime as ort
    if sha256(REFERENCE) != REFERENCE_SHA256: raise SystemExit('Expected the Michigan V1 dry reference, not a V2 beat or a different voice.')
    spec = importlib.util.spec_from_file_location('raven_states', cache / 'verify_model_equivalence.py')
    state = importlib.util.module_from_spec(spec); spec.loader.exec_module(state)
    opt = ort.SessionOptions(); opt.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    opt.inter_op_num_threads = opt.intra_op_num_threads = 1
    opt.enable_cpu_mem_arena = False; opt.log_severity_level = 3
    models = cache / 'models'
    def model(name): return ort.InferenceSession(str(models / (name+'.onnx')), opt, providers=['CPUExecutionProvider'])
    pcm = sp.check_output([FF,'-nostdin','-v','error','-threads','1','-i',str(REFERENCE),'-t','16.20','-ar',str(SR),'-ac','1','-f','f32le','-'])
    encoder = model('mimi_encoder'); raw = np.frombuffer(pcm, '<f4').copy()[None,None]
    ref = encoder.run(None, {encoder.get_inputs()[0].name:raw})[0].reshape(1,-1,1024)
    ref = np.concatenate([np.load(models / 'bos_before_voice.npy').reshape(1,1,1024), ref], axis=1).astype('float32')
    del encoder  # Conditioning stays in memory only.
    text = model('text_conditioner'); main = model('flow_lm_main_delta_flow_int8'); decoder = model('mimi_decoder_delta_int8')
    tokenize = "import fs from 'node:fs';import {Tokenizer} from './tokenizer.mjs';const t=new Tokenizer(JSON.parse(fs.readFileSync('models/spm_vocab.json')));console.log(JSON.stringify(t.encode(process.argv[1])));"
    def utter(line, seed):
        rng = np.random.default_rng(seed)
        ids = json.loads(sp.check_output(['node','--input-type=module','-e',tokenize,line], cwd=cache))
        te = text.run(None,{text.get_inputs()[0].name:np.array([ids],np.int64)})[0].reshape(1,-1,1024)
        m, d = state.StateRunner(main), state.StateRunner(decoder)
        for ctx in [ref, te]:
            m.run({'sequence':np.zeros((1,0,32),np.float32), 'text_embeddings':ctx, 'flow_x':np.zeros((1,32),np.float32)})
        last = np.full((1,1,32),np.nan,np.float32); empty = np.zeros((1,0,1024),np.float32); latent = []; eos = 0
        for _ in range(min(650, 70+len(line)*3)):
            noise = (rng.standard_normal((1,32))*np.sqrt(.58)).astype('float32')
            o = m.run({'sequence':last,'text_embeddings':empty,'flow_x':noise})
            last = o['latent'].reshape(1,1,32); latent.append(last)
            if eos or o['eos_logit'].item() > -4: eos += 1
            if eos > 3: break
        if not eos: raise ValueError('No end-of-sentence signal')
        seq = np.concatenate(latent, axis=1); parts = []
        for i in range(0,seq.shape[1],8):
            parts.append(next(iter(d.run({'latent':seq[:,i:i+8]}).values())).reshape(-1))
        x = np.concatenate(parts); w = 240
        if not np.all(np.isfinite(x)): raise ValueError('Invalid PCM')
        rms = np.sqrt((np.pad(x,(0,-len(x)%w)).reshape(-1,w)**2).mean(1)); active = np.flatnonzero(rms>.009)
        x = x[max(0,active[0]-4)*w:min(len(x),(active[-1]+7)*w)].copy()
        x[:96] *= np.linspace(0,1,96); x[-144:] *= np.linspace(1,0,144)
        return x
    output.mkdir(parents=True,exist_ok=True)
    for name,(seed,parts) in TAKES.items():
        if take and name != take: continue
        audio = []
        for i,line in enumerate(parts):
            if i: audio.append(np.zeros(round(.16*SR),np.float32))
            audio.append(utter(line,seed+5*i))
        # The approved two-sentence pickup was split at 6.17 s: keep its join on take 1.
        if name=='01_excuse': audio.append(np.zeros(round(.16*SR),np.float32))
        buf = (np.clip(np.concatenate(audio),-.999,.999)*32767).astype('<i2').tobytes()
        sp.run([FF,'-nostdin','-n','-v','error','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-c:a','flac','-threads','1',str(output/(name+'.flac'))], input=buf, check=True)
        print(f'{name}: {len(buf)/2/SR:.2f}s; PCM SHA-256 {hashlib.sha256(buf).hexdigest()}',flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawTextHelpFormatter)
    cmds = cli.add_subparsers(dest='command',required=True)
    stage = cmds.add_parser('prepare'); stage.add_argument('cache',type=Path)
    gen = cmds.add_parser('read'); gen.add_argument('cache',type=Path); gen.add_argument('output',type=Path); gen.add_argument('--take',choices=TAKES)
    args = cli.parse_args(); cache = args.cache.resolve()
    if cache.is_relative_to(ROOT) or (args.command=='read' and args.output.resolve().is_relative_to(ROOT)):
        cli.error('Keep the model cache and optional new reads outside the repository.')
    inputs(cache,args.command=='prepare')
    if args.command == 'read': read(cache,args.output.resolve(),args.take)
